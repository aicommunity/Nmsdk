"""Read a stopped run in a fresh native laboratory, with no inherited in-memory recording."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import shutil

from designer_integration import valid_uuid
from desktop_integration import DesktopTemp
from dispatch_integration import read, require, sha
from lab_session import checkpoint, export, start_lab


@contextmanager
def laboratory(args, files, mode):
    with DesktopTemp(prefix="nm-r-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        for path in (instances, base / "ipc"):
            path.mkdir(mode=0o700)
        known = {}
        key, steps, _ = start_lab(stack, args, instances, files, known, mode=mode)
        reader = known[key][0]
        yield reader, steps
        require(reader.wait(timeout=20) == 0 and not (instances / (key + ".lock")).exists(),
                "The laboratory did not exit cleanly")


def reopen(args, files, folder):
    with laboratory(args, files, "exit-read") as (reader, steps):
        dest = steps.parent / "stopped"
        export(folder, dest, folder.parent)
        before = {p.relative_to(dest): sha(p) for p in dest.rglob("*") if p.is_file()}
        view = checkpoint(steps, reader, "01-opened", "01-open")
        lab = view["lab"]
        require(view["parent"] == str(reader.pid) and view["visible"] and not view["child"] and
                view["ticks"] == 1 and lab["view"] == "project" and valid_uuid(lab["project"])
                and lab["run"] is None, "A loaded trace is not a running console")
        (steps / "02-exit").touch(exist_ok=False)
        require(reader.wait(timeout=20) == 0, "Archive reader failed")
        log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
        require(log[-1:] == ["DONE exit-read"] and all(line.startswith("OK ") for line in log[:-1])
                and "OK restored all 30 fields of the stopped run" in log
                and "OK restored complete reference separately" in log, "Incomplete native archive check")
        require(before == {p.relative_to(dest): sha(p) for p in dest.rglob("*") if p.is_file()},
                "Opening the stopped experiment modified its files")
        doc = read(dest / "experiment.json")
        return dict(snapshot=view, run=doc["runId"], reference=doc["referenceId"],
                    trace_sha256=before[Path("trace.bin")], reference_sha256=before[Path("reference.bin")],
                    files=len(before), qt_checks=len(log)-1)



def series_exit(args, files):
    """Check the final packet boundary on a two-point Fig5 series."""
    with laboratory(args, files, "exit-series") as (reader, steps):
        view = checkpoint(steps, reader, "01-resumed", "01-series")
        require(not view["child"] and view["parent"] == str(reader.pid), "Unexpected series worker")
        (steps / "02-exit").touch(exist_ok=False)
        require(reader.wait(timeout=20) == 0, "Series process failed")
        log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
        require(log[-1:] == ["DONE exit-series"] and all(line.startswith("OK ") for line in log[:-1])
                and "OK last series block in flight" in log and "OK no successor after confirmation" in log
                and "OK only completed point committed" in log and "OK resume second point" in log
                and "OK both points retained" in log, "Incomplete series evidence")
        folder, = steps.parent.glob("Series-*")
        manifest = read(folder / "experiment.json")["series"]
        require(manifest["x"] == "PGenerator.Delay" and manifest["duration"] == 6 and
                [p["x"] for p in manifest["points"]] == [0.002, 0.003], "Wrong series plan")
        traces = []
        for point in manifest["points"]:
            path = folder / point["folder"]
            require(path.resolve() == path and path.parent == folder and point["done"] is True and
                    point["samples"] == 48 and valid_uuid(point["runId"]), "Unexpected series point")
            doc = read(path / "experiment.json")
            raw = path / "trace.bin"
            require(doc["runId"] == point["runId"] and doc["state"] == "Complete" and
                    doc["hz"] == 8000 and raw.stat().st_size == 48 * 30 * 8, "Unexpected point archive")
            # Output column order can vary between platforms. Retain the
            # original headers and samples to permit a comparison by name.
            if args.out:
                target = args.out / "series" / f"{len(traces)+1:02d}"
                target.mkdir(parents=True, exist_ok=False)
                for name in ("trace.bin", "trace.json", "experiment.json"):
                    shutil.copyfile(path / name, target / name)
                    require(sha(target / name) == sha(path / name), "Series export changed")
            traces.append(dict(run=point["runId"], delay=point["x"], ticks=point["samples"], trace_sha256=sha(raw)))
        require(traces[0]["run"] != traces[1]["run"], "Overwritten series point")
        return dict(points=traces, qt_checks=len(log)-1)
