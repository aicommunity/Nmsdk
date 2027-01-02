"""Verify the Qt Fig5 Results table, a real console run and reopening in a new laboratory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tempfile

from designer_integration import valid_uuid
from desktop_integration import fig5, uint64
from dispatch_integration import read, require, sha
from fig5_signals import COLUMNS, ROW, analyse, check_reference, compare_archive, read_archive
from lab_reopen import laboratory
from lab_session import checkpoint, export, trace


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in folder.rglob("*") if p.is_file()}


def observed(table, raw, names, expected_id, expected_sha, full=False):
    """Compare the displayed strings against all original binary samples, not the plot or a screenshot."""
    bounds = (0, 400) if full else (105, 200)
    require((table["startMs"], table["endMs"]) == bounds and table["trace"] == expected_id
            and table["sha256"] == expected_sha and table["columns"] == len(names)
            and set(table["readings"]) == {"CSNM", "IaF"}, "Unexpected Qt data source or measurement window")
    rows = list(ROW.iter_unpack(raw))
    require(len(rows) == 3200, "Incomplete nine-column trace")
    indices = range(3200) if full else range(839, 1600)
    for model, column in (("CSNM", 2), ("IaF", 5)):
        value = table["readings"][model]
        key = model + ".Output[0]"
        require(value["signal"] == key and value["column"] == names.index(key) and
                value["clock"] == "t1" and value["unit"] == "a.u.", f"{model}: wrong signal or units")
        tick = max(indices, key=lambda i: rows[i][column])
        maximum = rows[tick][column]
        # The Results table uses QString::number(v, 'g', 10). All Fig5 maxima
        # have absolute value between .01 and .1. Compare both marks separately.
        require(isinstance(value["max"], str) and abs(float(value["max"]) - maximum) <= 5.1e-12,
                f"{model} Max at {tick}: expected {maximum}, got {value['max']}")
        require(isinstance(value["tMaxMs"], str) and float(value["tMaxMs"]) == (tick + 1) / 8,
                f"{model} t max at {tick}: expected {(tick+1)/8} ms, got {value['tMaxMs']}")


def finish(proc, steps, mode):
    (steps / "02-exit").touch(exist_ok=False)
    require(proc.wait(timeout=20) == 0, "Qt laboratory failed to close")
    lines = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
    require(lines[-1:] == ["DONE " + mode] and all(line.startswith("OK ") for line in lines[:-1]),
            f"Incomplete Qt checks: {lines[-4:]}")


def measure(proc, steps, reading):
    ready = read(steps / "00-ready.json")
    require(ready == dict(parent=str(proc.pid), lab=dict(view="catalog", project="", label="", run=None)),
            "Expected the empty catalogue in a new laboratory")
    result = checkpoint(steps, proc, "01-measured", "01-measure")
    lab = result["lab"]
    require(result["parent"] == str(proc.pid) and lab["view"] == "project" and valid_uuid(lab["project"]),
            "Wrong laboratory process or project")
    if reading:
        require(result["child"] == "0" and result["directory"] == "Restored" and
                lab["run"] is None and not lab["label"], "Opening a study incorrectly started a calculation")
    else:
        run = lab["run"]
        require(uint64(result["child"]) and result["child"] != result["parent"] and
                re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{3}-[0-9a-f]{5}", result["directory"]) and
                lab["label"] == "Fig5" and valid_uuid(run["id"]) and
                run == dict(id=run["id"], phase="completed", pid="", ticks=3200, hz=8000, point=0, points=0),
                "The laboratory did not complete a new Fig5 run")
    return result


def panels(steps, out, phases):
    images = out / "images"
    images.mkdir(exist_ok=True)
    for phase in phases:
        for model in ("CSNM", "IaF"):
            path = steps / f"{phase}-{model}.png"
            require(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f"Missing Qt panel {path.name}")
            shutil.copyfile(path, images / path.name)


def exercise(args, out):
    files = fig5(args.project)
    configs = next(p for p in args.project.parents if p.name == "Configs")
    reference = read_archive(configs / "NeuronLab/References/Fig5.dat")
    archive = analyse(reference, (1, 1))
    check_reference(archive)
    if args.portal:
        require(read_archive(args.portal.parent / "data/Fig5.dat") == reference, "Different portal reference")
    copied = out / "completed"
    with laboratory(args, files, "fig5-measure") as (writer, steps):
        first = measure(writer, steps, False)
        folder = steps.parent / first["directory"]
        selected, info = trace(folder, 3200, reference, COLUMNS)
        require(info["width"] == 30, "Reference substituted for the full laboratory trace")
        calculated = analyse(selected, (1, 1))
        diff = compare_archive(reference, selected)
        require(diff is None, f"Calculated and published signals differ: {diff}")
        doc, meta = read(folder / "experiment.json"), read(folder / "trace.json")
        record_id, ref_id = doc["runId"], doc["referenceId"]
        require(valid_uuid(record_id) and valid_uuid(ref_id) and record_id != ref_id and
                first["referenceId"] == ref_id and first["referenceSha256"] == archive["traceSha256"] and
                doc["column"] == "CSNM.Output[0]" and doc["start"] == .105 and doc["end"] == .2,
                "Laboratory archive lost the study window, recording or reference")
        tables = first["observations"]
        observed(tables["archive"], reference, COLUMNS, ref_id, archive["traceSha256"])
        observed(tables["record"], selected, meta["columns"], record_id, info["sha256"])
        observed(tables["full"], selected, meta["columns"], record_id, info["sha256"], True)
        csnm = tables["record"]["readings"]["CSNM"]
        require(doc["metrics"]["Max · a.u."] == csnm["max"] and doc["metrics"]["t max · ms"] == csnm["tMaxMs"],
                "Saved metrics do not describe the selected potential")
        before = inventory(folder)
        finish(writer, steps, "fig5-measure")
        require(inventory(folder) == before, "Closing modified the completed recording")
        export(folder, copied, steps.parent.parent)
        panels(steps, out, ("archive", "completed"))

    # The original process, model and profile have now been removed. Supply a
    # portable copy to a clean laboratory after its empty catalogue is visible.
    before = inventory(copied)
    with laboratory(args, files, "fig5-read") as (reader, steps):
        restored = steps.parent / "Restored"
        export(copied, restored, steps.parent.parent)
        second = measure(reader, steps, True)
        require(second["lab"]["project"] != first["lab"]["project"] and second["referenceId"] == ref_id
                and second["referenceSha256"] == archive["traceSha256"], "Stale opening or wrong reference")
        require(second["observations"] == {k: tables[k] for k in ("record", "full")},
                "Reopened trace, channel selection or displayed numbers changed")
        finish(reader, steps, "fig5-read")
        require(before == inventory(restored), "Opening or closing rewrote the saved experiment")
        panels(steps, out, ("reopened",))
    require(fig5(args.project) == files, "The original Fig5 inputs changed")
    # Preserve the full experiment above. Only this separately named projection
    # has the nine-column layout expected by the common signal measurements.
    fixed = out / "fixed"
    fixed.mkdir()
    (fixed / "trace.bin").write_bytes(selected)
    return dict(version=1, status="passed", columns=COLUMNS, archive=archive, fixed=calculated,
                completed=info, fullColumns=meta["columns"], original=first, reopened=second,
                sha256=dict(driver=sha(args.driver), gui=sha(args.gui), console=sha(args.console),
                            projection=sha256(selected).hexdigest()), files=before, panels=inventory(out / "images"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("driver", "gui", "console", "project", "portal", "dispatcher", "out"):
        parser.add_argument("--" + key, type=Path, required=key not in ("portal", "dispatcher", "out"))
    args = parser.parse_args()
    for key in ("driver", "gui", "console", "project", "portal", "dispatcher"):
        if getattr(args, key):
            setattr(args, key, getattr(args, key).resolve(strict=True))
    require(b"fig5-measure" in args.driver.read_bytes(), "Rebuild the Qt laboratory driver with Fig5LabChecks.h")
    with tempfile.TemporaryDirectory(prefix="nm-table-") as tmp:
        out = args.out.resolve() if args.out else Path(tmp).resolve()
        if args.out:
            require(args.project not in out.parents, "Choose an output directory outside Fig5")
            out.mkdir(parents=True, exist_ok=False)
        report = exercise(args, out)
        text = json.dumps(report, indent=2, allow_nan=False)
        (out / "fig5-lab.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
