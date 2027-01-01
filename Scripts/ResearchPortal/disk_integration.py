"""Verify RDK write conflicts with real, independent processes and private Fig5 projects."""
import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from xml.sax.saxutils import escape

from desktop_integration import environment, fig5
from dispatch_integration import require, sha, stop, until
from smoke import COLUMNS, TICKS


def snapshot(folder):
    result = {}
    for path in folder.rglob("*"):
        relative = path.relative_to(folder)
        if "EventsLog" in relative.parts:
            continue  # RDK diagnostics can be appended when a core closes.
        require(not path.is_symlink() and not path.name.startswith(".rdk-save"),
                f"Unexpected project entry {relative}")
        info = path.stat()
        result[relative] = (sha(path), info.st_mtime_ns, info.st_ino) if path.is_file() else None
    return result


def unchanged(folder, before, *, calculated=False):
    after = snapshot(folder)
    if calculated:
        # Only the independent reopen runs the Fig5 recorder. Validate its
        # three new traces without exempting any pre-existing file or directory.
        logs = Path("StatisticLog")
        require(logs not in before and (folder / logs).is_dir(), "Expected a new recorder directory")
        del after[logs]
        for name, columns in COLUMNS.items():
            path = logs / f"{name}.Output.txt"
            require(path in after and after.pop(path) is not None, f"Missing Fig5 trace {name}")
            lines = (folder / path).read_text(encoding="utf-8-sig").splitlines()
            require(len(lines) == TICKS, f"{name}: expected {TICKS} ticks, got {len(lines)}")
            for tick, line in enumerate(lines):
                row = [float(field.replace(",", ".")) for field in line.split()]
                require(len(row) == len(columns) + 2 and all(map(math.isfinite, row))
                        and row[0] == tick and abs(row[1] - tick / 8000) < 1e-12,
                        f"{name}: invalid record at tick {tick}")
                if name == "PGenerator":
                    pulse = 800 <= tick < 808 or 2400 <= tick < 2408
                    require(row[2] == (0.75 if pulse else 0), f"Unexpected amplitude at tick {tick}")
    diff = before.keys() ^ after.keys()
    diff.update(key for key in before.keys() & after.keys() if before[key] != after[key])
    require(not diff, f"Unexpected project writes: {sorted(map(str, diff))}")


def prepare(root, files, external, legacy, relative):
    projects = root / "projects"
    source = projects / "Fig5"
    if external:
        shared = projects / "shared" / "Parameters_00.xml"
        shared.parent.mkdir(parents=True)
        shared.write_bytes(files["Parameters_00.xml"])
    for target in ([source, projects / "other" / "Fig5"] if external else [source]):
        target.mkdir(parents=True)
        for name, data in files.items():
            if external and name == "Parameters_00.xml":
                continue  # A local duplicate would mask a wrong external reference.
            if external and name == "project.ini":
                require(data.count(b"Parameters_00.xml") == 1, "Unexpected Fig5 channel layout")
                ref_name = shared
                if relative or legacy:
                    ref_name = Path(os.path.relpath(shared, root if legacy else target))
                data = data.replace(b"Parameters_00.xml", escape(ref_name.as_posix()).encode())
            (target / name).write_bytes(data)
    return source


def change(source, case):
    parameters = source / "Parameters_00.xml"
    if case == "same-size-and-time":
        original = parameters.read_bytes()
        info = parameters.stat()
        changed, count = re.subn(rb"(<Amplitude\b[^>]*>)1</Amplitude>", rb"\g<1>2</Amplitude>",
                                 original, count=1)
        require(count == 1 and changed != original, "Did not find Fig5 amplitude")
        parameters.write_bytes(changed)
        os.utime(parameters, ns=(info.st_atime_ns, info.st_mtime_ns))
        after = parameters.stat()
        require(after.st_size == info.st_size and after.st_mtime_ns == info.st_mtime_ns
                and parameters.read_bytes() == changed, "Could not preserve file length and timestamp")
    elif case == "removed":
        parameters.unlink()
    elif case == "readme":
        (source / "README.md").write_bytes(b"Description from another editor\n")
    elif case == "new-history":
        with (source / "History.xml").open("xb") as stream:
            stream.write(b"<History/>")
    elif case == "empty-settings":
        (source / "settings.qt").touch(exist_ok=False)
    else:
        raise ValueError(f"Unknown test {case}")


PAIRED = ["same-project", "shared-parameters", "shared-relative", "shared-legacy"]


def exercise(worker, root, case, files):
    paired = case in PAIRED
    legacy = case in ("shared-legacy", "removed-legacy", "ambiguous-legacy")
    relative = case == "shared-relative"
    external = legacy or relative or case == "shared-parameters"
    source = prepare(root, files, external, legacy, relative)
    if legacy or relative:
        (root / ("legacy" if legacy else "relative")).touch()
    projects = source.parent
    (root / "fixture.flag").touch()
    (root / "ipc").mkdir(mode=0o700)
    if paired:
        (root / "paired").touch()

    def launch(role):
        home = root / role
        env = environment(home, root / "instances")
        env["NMSDK_DISK_TEST_ROOT"] = root.as_posix()
        with (home / "worker.log").open("xb") as log:
            process = subprocess.Popen([worker, root.as_posix(), role], cwd=home, env=env,
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        stack.callback(stop, process)
        return process

    def finish(process, role):
        log = root / role / "worker.log"
        code = process.wait(timeout=55)
        require(code == 0, f"{case} {role} exited {code}: {log.read_bytes()[-2000:]!r}")

    with ExitStack() as stack:
        reader = launch("DiskReader")
        until(lambda: (root / "ready").exists() or reader.poll() is not None, 25)
        if reader.poll() is not None:
            finish(reader, "DiskReader")
            raise RuntimeError("Reader exited before modification")
        if paired:
            if external:
                private = snapshot(source)
            writer = launch("DiskWriter")
            require(writer.pid != reader.pid, "Reader and writer must be different processes")
            until(lambda: writer.poll() is not None or reader.poll() is not None, 55)
            if reader.poll() is not None:
                finish(reader, "DiskReader")
                raise RuntimeError("Reader exited before the writer finished")
            finish(writer, "DiskWriter")
            require((root / "busy").exists(), "Reader did not test the held lock")
            saved = projects / "other" / "Fig5" if external else source
            require((saved / "README.md").read_bytes() == b"Fig5 writer A\n"
                    and b"Revision=33" in (saved / "settings.qt").read_bytes()
                    and (saved / "History.xml").stat().st_size,
                    "Writer did not retain its last description, settings and history")
            if external:
                unchanged(source, private)
        elif case == "removed-legacy":
            (projects / "shared" / "Parameters_00.xml").unlink()
        elif case == "ambiguous-legacy":
            rival = source / "projects" / "shared" / "Parameters_00.xml"
            rival.parent.mkdir(parents=True)
            rival.write_bytes(files["Parameters_00.xml"])
        else:
            change(source, case)
        # A is gone. B must refuse on the saved bytes, not on a lingering lock.
        require(reader.poll() is None, "Reader did not survive the intervening modification")
        published = snapshot(projects)
        (root / "changed").touch(exist_ok=False)
        finish(reader, "DiskReader")
        unchanged(projects, published)
        if paired:
            # Take both originals and the external channel completely out of reach.
            detached = projects.rename(root / "detached")
            copy = root / "independent"
            copied = snapshot(copy)
            finish(launch("DiskReopen"), "DiskReopen")
            unchanged(detached, published)
            unchanged(copy, copied, calculated=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=Path, required=True, help="Path to ProjectCopyTest")
    parser.add_argument("--project", type=Path, required=True, help="Original Article2022 Fig5 directory")
    args = parser.parse_args()
    worker = args.worker.resolve(strict=True)
    project = args.project.resolve(strict=True)
    files = fig5(project)
    cases = PAIRED + ["same-size-and-time", "removed", "new-history", "empty-settings", "readme",
                      "removed-legacy", "ambiguous-legacy"]
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="nm-disk-") as directory:
            exercise(worker, Path(directory).resolve(), case, files)
    require(fig5(project) == files, "Original Fig5 files changed")
    print(json.dumps({"status": "passed", "worker_sha256": sha(worker), "cases": cases,
                      "paired": len(PAIRED), "independent_reopens": len(PAIRED), "ticks_per_reopen": 3200}, indent=2))


if __name__ == "__main__":
    main()
