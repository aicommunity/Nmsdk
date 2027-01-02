"""Exercise exit vetoes by the hidden Designer and the hidden Structural Training editor."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
from xml.etree import ElementTree

from desktop_integration import DesktopTemp, fig5, launch
from dispatch_integration import require, sha
from live_designer import step
from save_designer import snapshot


def iris(path):
    names = ("input_data.txt", "Interface.xml", "Model_00.xml", "Parameters_00.xml", "project.ini", "README.md")
    docs = {name: (path / name).read_bytes() for name in names}
    data = b"\0".join(v.replace(b"\r\n", b"\n") for v in docs.values())
    require(hashlib.sha256(data).hexdigest() ==
            "a31cdd026679f297deb594cadb10557544fca56b6063154b4b7d7efcb44814ab", "Unknown Iris2022 template")
    return docs


def unchanged(before, *projects):
    after = snapshot(*projects)
    delta = sorted(p.name for p in before.keys() | after.keys() if before.get(p) != after.get(p))
    require(not delta, f"Unexpected changes to project files {delta}")


def exercise(driver, source, template, case):
    with DesktopTemp(prefix="nm-train-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        home, instances = base / "desktop-01", base / "instances"
        project, steps, other = home / "Iris2022", home / "steps", home / "Fig5"
        project.mkdir(parents=True)
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        for name, data in template.items():
            (project / name).write_bytes(data)
        settings = project / "training-settings.json"
        patterns = project / "patterns.json"
        settings.write_bytes(b'{"schema":"pulse.training-settings/2","FixedLTZThreshold":"0.014"}\n')
        patterns.write_bytes(b'{"schema":"pulse.patterns/1","units":"s","dataset":[{"id":"01","class":"A",'
                             b'"role":0,"split":0,"pattern":[0.01,0.02,0.03,0.04,0.2]}]}\n')
        row, = json.loads(patterns.read_bytes())["dataset"]
        known = {}
        key = launch(stack, driver, instances, source, known, live=True)
        proc, _ = known[key]
        (steps / "StructuralTraining").mkdir()
        (steps / "training.flag").touch(exist_ok=False)
        detached = case in ("detached", "reopened")
        if detached:
            (steps / f"{case}.flag").touch(exist_ok=False)
            step(steps, proc, "01-input", "01-ready")
        else:
            # Iris is open, but the Designer is still visible. Check both projects
            # while the cancelled model edit is still live, and again on return.
            step(steps, proc, "01-input", "01-iris")
            before_switch = snapshot(project, other)
            step(steps, proc, "01-switch", "01-preserved")
            unchanged(before_switch, project, other)
            step(steps, proc, "01-restore", "01-ready")
            unchanged(before_switch, project, other)

        # Compare against both directories after any requested change of opening.
        original = snapshot(project, other)
        step(steps, proc, "02-cancel", "02-declined")
        unchanged(original, project, other)
        if not detached:
            path = patterns if case == "patterns" else settings
            data, stat = path.read_bytes(), path.stat()
            changed = data.replace(b"0.01,", b"0.05,") if path == patterns else data.replace(b"0.014", b"0.016")
            require(changed != data and len(changed) == len(data), "No external edit")
            path.write_bytes(changed)
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            require(path.read_bytes() == changed and path.stat().st_mtime_ns == stat.st_mtime_ns,
                    "External change must preserve timestamp and length")

        frozen = snapshot(project, other)
        step(steps, proc, "03-conflict", "03-retained")
        unchanged(frozen, project, other)
        if not detached:
            path.write_bytes(data)
        (steps / "04-retry").touch(exist_ok=False)
        code = proc.wait(timeout=30)
        log = (steps / "live.txt").read_text(encoding="utf-8").splitlines()
        require(code == 0 and log[-1:] == ["OK PASS"] and all(line.startswith("OK ") for line in log),
                f"Expected confirmed application exit, got {code} at {log[-5:]}")
        if detached:
            unchanged(frozen, project, other)
        else:
            unchanged({p: entry for p, entry in frozen.items() if p.is_relative_to(other)}, other)
            actual, = json.loads(patterns.read_bytes())["dataset"]
            require(json.loads(settings.read_bytes())["FixedLTZThreshold"] == "0.015" and
                    all(actual[k] == v for k, v in row.items()) and
                    ElementTree.parse(project / "History.xml").getroot().get("Size") == "1" and
                    ElementTree.parse(project / "Interface.xml").find("./StructuralTraining") is not None,
                    "Retry did not save one version with the preserved draft and a readable interface")
        return {"case": case, "qt_checks": len(log), "exit": "discard" if detached else "save"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("driver", "project", "iris"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    files, inputs = fig5(args.project), iris(args.iris)
    cases = []
    for case in ("settings", "patterns", "detached", "reopened"):
        try:
            cases.append(exercise(args.driver.resolve(strict=True), files, inputs, case))
        except Exception as error:
            raise RuntimeError(f"Hidden training exit failed during {case}") from error
    require(files == fig5(args.project) and inputs == iris(args.iris), "Template changed")
    print(json.dumps(dict(status="passed", cases=cases, driver_sha256=sha(args.driver)), indent=2))


if __name__ == "__main__":
    main()
