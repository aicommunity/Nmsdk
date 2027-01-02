"""Check native Designer steps in a private Qt process without a dispatcher or console."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import tempfile
import zlib

from desktop_integration import fig5, launch
from dispatch_integration import require, until


def verify(trace, reference, amplitude):
    require(len(trace) == len(reference) == 3200*72, "Expected 3200 rows of nine doubles")
    errors = [0.] * 9
    responses = sha256()
    previous = 0.
    for i, (row, archived) in enumerate(zip(struct.iter_unpack("<9d", trace),
                                            struct.iter_unpack("<9d", reference), strict=True)):
        pulse = amplitude if 800 <= i < 808 or 2400 <= i < 2408 else 0
        require(all(math.isfinite(x) for x in row) and row[0] == previous and
                abs(row[1] - (i+1)/8000) <= 1e-12 and row[8] == pulse, f"Invalid native row at {i}")
        previous = row[1]
        responses.update(struct.pack("<6d", *row[2:8]))
        for j in range(9):
            errors[j] = max(errors[j], abs(row[j] - archived[j]))
    if amplitude == 1:
        require(all(e <= (0 if j in (3, 6, 8) else 1e-12) for j, e in enumerate(errors)),
                f"Unexpected deviation from reference data {errors}")
    else:
        require(amplitude == 0.5 and all(x > 1e-12 for x in errors[2:8]) and responses.hexdigest() ==
                "bf274e41f31163cf9c2dae42a43330c70ad7c168dd2456a53758c53c76d3feaf",
                "Changed amplitude did not give the independently verified neuron response")
    return {"ticks": 3200, "sha256": sha256(trace).hexdigest(), "responses_sha256": responses.hexdigest(),
            "amplitude": amplitude, "max_abs_errors": errors}


def interactive(trace, fixed):
    require(len(trace) == len(fixed) == 3200*72, "Expected 3,200 interactive samples")
    difference = None
    signals = sha256()
    for tick, (sample, original) in enumerate(zip(struct.iter_unpack("<9d", trace),
                                                   struct.iter_unpack("<9d", fixed), strict=True)):
        expected = .75 if 800 <= tick < 808 else .5 if 2400 <= tick < 2408 else 0
        require(sample[8] == expected and sample[:2] == original[:2] and all(map(math.isfinite, sample)),
                f"Changed clocks or pulse at tick {tick}")
        signals.update(struct.pack("<6d", *sample[2:8]))
        if difference is None:
            for column, (a, b) in enumerate(zip(sample, original, strict=True)):
                if a != b:
                    difference = dict(tick=tick, column=column, expected=b, observed=a)
                    break
    require(difference and (difference["tick"], difference["column"]) == (800, 2),
            f"Unexpected first difference {difference}")
    fingerprint = sha256(trace).hexdigest()
    require(fingerprint == "04c0bfcf0896812bb9bdff202a3e3924a16002f82a951c036e586b4f14bd714f",
            "Designer sample data differs from background worker")
    return dict(ticks=3200, sha256=fingerprint, responses_sha256=signals.hexdigest(),
                first_difference_from_fixed=difference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("driver", "project", "archive"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    files = fig5(args.project.resolve(strict=True))
    reference = zlib.decompress(args.archive.read_bytes()[4:])
    require(sha256(reference).hexdigest() == "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e",
            "Wrong Fig5 archive")
    with tempfile.TemporaryDirectory(prefix="nm-steps-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        known = {}
        key = launch(stack, args.driver.resolve(strict=True), instances, files, known, live=True)
        process, _ = known[key]
        home = base / "desktop-01"
        steps, project = home / "steps", home / "Fig5"
        logs = project / "StatisticLog"
        logs.mkdir(exist_ok=True)
        for name in ("CSNM", "IaF", "PGenerator"):
            (logs / f"{name}.Output.txt").write_bytes(f"{name}-old\n".encode("ascii"))

        def contents():
            paths, events = {}, {}
            for p in project.rglob("*"):
                if not p.is_file():
                    continue
                key = p.relative_to(project).as_posix()
                if key.startswith("EventsLog/"):
                    events[key] = p.read_bytes()
                elif key not in (".cache/component_cache.bin", ".cache/component_cache.json"):
                    paths[key] = (p.read_bytes(), p.stat().st_mtime_ns)
            return paths, events

        before, log_start = contents()
        (steps / "experiment.flag").touch(exist_ok=False)
        (steps / "01-input").touch(exist_ok=False)

        def finished():
            log = steps / "live.txt"
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
            require(process.poll() is None and not any(line.startswith("FAIL") for line in lines),
                    f"Driver exit {process.returncode}, last steps {lines[-6:]}")
            return lines if (steps / "steps-complete").exists() and lines[-1:] == ["OK PASS"] else None

        lines = until(finished, 175)
        after, log_end = contents()
        # The native ResetChannel records a diagnostic line. It may append
        # information, but must not overwrite previously logged events.
        require(all(name in log_end and log_end[name].startswith(data) for name, data in log_start.items()),
                "Existing event log was truncated or rewritten")
        changed = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
        require(not changed and all(before[name][0] == data for name, data in files.items()),
                f"Calculation changed the open project or its files {changed}, before {sorted(before)}")
        report = {"checks": len(lines), "pid": process.pid, "unchanged_files": sorted(before),
                  "event_files": len(log_end), "prior_events_intact": True}
        for name, amplitude in (("original", 1.), ("edited", 0.5)):
            trace = (steps / f"{name}.bin").read_bytes()
            report[name] = verify(trace, reference, amplitude)
        report["interactive"] = interactive((steps / "interactive.bin").read_bytes(),
                                            (steps / "original.bin").read_bytes())
        if args.out:
            args.out.mkdir(parents=True, exist_ok=False)
            for name in ("original.bin", "edited.bin", "interactive.bin", "live.txt"):
                (args.out / name).write_bytes((steps / name).read_bytes())
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
