"""Read the pinned 1.2.4.2 medium as data. Exercise migration of two public samples only."""
import argparse
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from accept_full import SOURCE, environment, extract, smoke
from launcher_pair import checked_setup
from layout import digest, document, load, measure, ordinary, require, safe_file, verify_tree, write_new

TARGET = "win-x64-qt5"
OLD = "f2c16819103670b086953cdb2a7efee8d033ff13013cab326eaf4c70335cfcde"
FIG = smoke.SAMPLE
IRIS = Path("Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022")
MODEL = ("Interface.xml", "Model_00.xml", "Parameters_00.xml", "project.ini", "README.md")


def unpack_old(exe, folder):
    """The metadata names are checked, never used to construct an output path."""
    ordinary(exe)
    require(exe.stat().st_size == 55342718, "Unexpected size of the old installer")
    raw = exe.read_bytes()
    require(digest(raw) == OLD and raw[-13:-10] == b"ZYX", "Unknown old release")
    split = len(raw) - 13 - int(raw[-10:])
    with zipfile.ZipFile(io.BytesIO(raw[split:-13])) as meta:
        ini = meta.read("aisetup.ini").decode("cp1251").splitlines()
    for setting in ("AIVer=6.5", "AppVersion=1.2.4.2", "64-bit=1", "TotalFiles=2765",
                    r"MainExecutable=<InstallDir>\Bin\Platform\Win\NeuroModeler.exe"):
        require(setting in ini, "Wrong Actual Installer metadata")
    files = [line for line in ini[ini.index("[Files]")+1:] if line]
    folder.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw[:split])) as payload:
        require(len(files) == len(payload.infolist()) == 2765, "Wrong payload count")
        for start, prefix, names in ((705, FIG, MODEL), (2213, IRIS, ("input_data.txt", *MODEL))):
            (folder/prefix).mkdir(parents=True)
            for i, name in enumerate(names, start):
                expected = str(i) + "=<InstallDir>\\" + (prefix/name).as_posix().replace("/", "\\")
                require(files[i].split("?", 1)[0] == expected, "Unexpected public example member")
                write_new(folder/prefix/name, payload.read(str(i)))


def inventory(root):
    ordinary(root, True)
    result = {}
    for item in sorted(root.iterdir()):
        if item.is_dir():
            result.update({item.name + "/" + key: value for key, value in inventory(item).items()})
        else:
            ordinary(item)
            result[item.name] = measure(item)[1]
    return result


def require_pins(root, pins):
    for key, value in pins.items():
        path = root/key
        ordinary(path)
        require(measure(path)[1] == value, "Protected file changed: " + key)


def fixture(old):
    # Synthetic personal work. The project and a shared parameter file have one common parent.
    personal = old/"Work01"
    project = personal/"Project"
    shared = personal/"Shared"
    shared.mkdir(parents=True)
    for name in MODEL:
        if name != "Parameters_00.xml":
            project.mkdir(exist_ok=True)
            shutil.copyfile(old/FIG/name, project/name)
    ini = project/"project.ini"
    value = ini.read_bytes()
    require(value.count(b"Parameters_00.xml") == 1, "Unexpected sample configuration")
    ini.write_bytes(value.replace(b"Parameters_00.xml", b"../Shared/Parameters_00.xml"))
    params = (old/FIG/"Parameters_00.xml").read_bytes()
    require(params.count(b">1</Amplitude>") == 1, "Unexpected amplitude")
    write_new(shared/"Parameters_00.xml", params.replace(b">1</Amplitude>", b">0.5</Amplitude>"))
    with (project/"README.md").open("ab") as f:
        f.write(b"\nLocal note 01, deliberately different from the distribution.\n")
    archive = personal/"Archive01"
    archive.mkdir()
    write_new(archive/"results.csv", b"step,observation\n0,1\n1,0\n")
    with zipfile.ZipFile(archive/"notes.zip", "x") as z:
        z.writestr(zipfile.ZipInfo("note.txt"), b"Synthetic archived user data 01\n")
    # Keep prior recorder files out of the runnable copy. They can otherwise be overwritten.
    logs = project/"StatisticLog"
    logs.mkdir()
    write_new(logs/"PGenerator.Output.txt", b"previous result; preserve this file\n")


def check_bundle(source):
    """Check only the known layout of the synthetic study, not arbitrary XML or user files."""
    path = source/"Work01/Project"
    cfg = (path/"project.ini").read_bytes()
    pointer = b"<ParametersFileName>../Shared/Parameters_00.xml</ParametersFileName>"
    require(cfg.count(pointer) == 1, "Review the external dependency")
    require((path/"../Shared/Parameters_00.xml").resolve(strict=True)
            == source/"Work01/Shared/Parameters_00.xml", "Missing shared parameters")
    safe_file(source, "Work01/Shared/Parameters_00.xml")


def transfer(source, expected, target):
    """No merge, overwrite or automatic renaming. Test operates in a new private sandbox."""
    require(inventory(source) == expected, "Source revision changed")
    check_bundle(source)
    if os.path.lexists(target):
        require(inventory(target) == expected, "Destination conflict")
        return "identical"
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".copy-") as temp:
        stage = Path(temp)/"stage"
        shutil.copytree(source, stage)
        require(inventory(stage) == expected and inventory(source) == expected, "Copy differs")
        check_bundle(stage)
        # In Windows rename fails even for an existing empty destination directory.
        require(os.name == "nt" and not os.path.lexists(target), "Destination conflict")
        stage.rename(target)
    return "created"


def reject(reason, call):
    try:
        call()
    except ValueError as exc:
        require(str(exc) == reason, "Unexpected refusal: " + str(exc))
    else:
        raise AssertionError("Expected refusal: " + reason)


def check_variant(project, rows):
    signal = project/"StatisticLog/PGenerator.Output.txt"
    ordinary(signal)
    lines = signal.read_text("utf-8-sig").splitlines()
    require(len(lines) == len(rows) == 3200, "Variant length")
    active = 0
    for i, line in enumerate(lines):
        tick, t, level = map(float, line.replace(",", ".").split())
        want = rows[i][8] * 0.5
        require(tick == i and math.isclose(t, rows[i][0], rel_tol=0, abs_tol=1e-12)
                and level == want, f"Shared parameter ignored at tick {i}")
        active += int(level != 0)
    require(active == 16, "Unexpected active tick count in variant")
    return dict(rows=len(lines), highTicks=active, sha256=measure(signal)[1])


def run(args):
    out = args.out
    require(os.name == "nt" and out.is_absolute() and out == out.resolve()
            and out.parent.is_dir() and not out.is_relative_to(SOURCE) and not os.path.lexists(out),
            "Use a new private Windows folder outside the source tree")
    out.mkdir(mode=0o700)
    env = environment(out/"home")    # passed only to Setup and its children
    old, app, data = out/"Old01", out/"App", out/"Data"
    unpack_old(args.legacy, old)
    public = inventory(old)
    fixture(old)
    original = inventory(old)
    write_new(out/"files.json", document(dict(public=public, snapshot=original)))
    setup = extract(args.full, args.full_sha256, TARGET, out/"Full")
    index = setup.parent/"layout.json"
    proof = checked_setup(TARGET, index, args.approved, setup)
    require(proof["scope"] == "local-test", "Use a local-test Full")
    manifest = load(index)
    rows, control = smoke.reference(SOURCE)
    checks = []
    report = dict(legacy=OLD, actualVersion="6.5", legacyFiles=len(public), backupFiles=len(original),
                  full=args.full_sha256, embedded=proof, checks=checks, reference=control,
                  realLegacyInstall=False, cleanSystemProven=False, distributionAuthorized=False)
    options = ["--target", TARGET, "--approved", args.approved]

    def command(label, argv, expected=0):
        proc = subprocess.run([setup, *argv], cwd=out, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=360, creationflags=subprocess.CREATE_NO_WINDOW)
        write_new(out/(label+".out"), proc.stdout)
        write_new(out/(label+".log"), proc.stderr)
        print(label, proc.returncode, flush=True)
        checks.append(dict(name=label, code=proc.returncode))
        require(proc.returncode == expected, "Unexpected exit code: " + label)
        return proc.stdout

    def operation(op, stage="", *, dest=app, label=None, conflict=False):
        argv = [op, *options, "--json"]
        if op != "verify":
            argv += ["--root", dest]
        if op in ("verify", "install", "developer"):
            argv += ["--mode", "full", "--medium", setup.parent]
        if stage:
            argv += ["--"+stage]
        reply = json.loads(command(label or op+("-"+stage if stage else ""), argv, 65 if conflict else 0))
        if conflict:
            require(reply["ok"] is False and reply["error"] == "changed", "Unexpected conflict status")
        else:
            require(reply["ok"] is True and reply["operation"] == op and reply["downloadBytes"] == 0
                    and reply["status"] == ("plan" if stage == "plan" else "done"), "Wrong setup receipt")
        return reply

    def confirm(label, dev):
        reply = operation("check", label=label)
        require(reply["pin"] == args.approved and reply["developer"] is dev and reply["testPackage"],
                "Unexpected active edition")
        return verify_tree(manifest, app/"versions"/(args.approved+("d" if dev else "b"))/"program", dev)

    def launch(label, *params, expected=0):
        reply = command(label, ["--launch", "--root", app, "--data", data, *options,
                               "console", "--", *params], expected)
        if params[0] == "--check-config":
            state = "INVALID" if expected else "VALID"
            require(("Configuration is " + state).encode() in reply, "Configuration state: " + label)
        return reply

    operation("verify")
    # Real target collision only in this test's disposable imitation of the previous tree.
    occupant = out/"Occupied"
    shutil.copytree(old, occupant)
    operation("install", "yes", dest=occupant, label="occupied-refused", conflict=True)
    require(inventory(occupant) == original, "Occupied target changed")
    operation("install", "plan")
    require(not app.exists(), "Plan changed installation")
    operation("install", "yes")
    confirm("base-check", False)
    launch("initial", "--help")
    work = data/"Profile/Configs"
    ordinary(work, True)
    backup = out/"Backup01"
    report["transfer"] = [transfer(old, original, backup), transfer(old, original, backup)]
    require(report["transfer"] == ["created", "identical"], "Non-idempotent copy")
    conflict = out/"Conflict"
    shutil.copytree(backup, conflict)
    (conflict/"Work01/Project/README.md").write_bytes(b"edited after import\n")
    before = inventory(conflict)
    reject("Destination conflict", lambda: transfer(old, original, conflict))
    require(before == inventory(conflict), "Conflict overwrote the edit")
    reject("Source revision changed", lambda: transfer(conflict, original, out/"Refused"))
    require(not (out/"Refused").exists(), "Mismatched copy created")
    report["conflicts"] = ["occupied-root", "destination-changed", "source-changed"]

    fig, iris = work/"OldFig5", work/"OldIris"
    shutil.copytree(backup/FIG, fig)
    shutil.copytree(backup/IRIS, iris)
    for project, prefix in ((fig, FIG), (iris, IRIS)):
        require(inventory(project) == inventory(old/prefix), "Not a literal copy of the old example")
        launch(project.name, "--check-config", project/"project.ini")
    launch("calculate", "-c", fig/"project.ini", "-s", "-t", "0.4", "-x")
    traces = smoke.check_project(fig, out/"calculate.log", rows)
    report["signals"] = {name: len(series) for name, series in traces.items()}

    # Do not let a run replace the immutable backup or its historical StatisticLog.
    relative = work/"Relative01"
    shutil.copytree(backup/"Work01", relative, ignore=shutil.ignore_patterns("StatisticLog", "Archive01"))
    project = relative/"Project"
    shared = relative/"Shared/Parameters_00.xml"
    missing = work/"Missing01/Project"
    shutil.copytree(project, missing)
    launch("missing", "--check-config", missing/"project.ini", expected=1)
    diag = (out/"missing.log").read_bytes() + (out/"missing.out").read_bytes()
    require(b"Parameters_00.xml" in diag, "Need a missing parameters diagnostic")
    # In 0.0.0.3 a path with a directory is not rebased on project.ini. Do not silently
    # fall back to default parameter values. Keep the failed copy and all originals.
    ordinary(shared)
    require((project/"../Shared/Parameters_00.xml").resolve(strict=True) == shared,
            "Test requires an existing sibling, unlike the missing case")
    if args.replay_03:
        require(proof["version"] == "0.0.0.3", "Only the original 0.0.0.3 trial has this exception")
        launch("relative", "--check-config", project/"project.ini", expected=1)
        diag = (out/"relative.log").read_bytes() + (out/"relative.out").read_bytes()
        require(b"Can't open parameters file: ../Shared/Parameters_00.xml" in diag and
                b"Configuration is INVALID" in diag, "Unexpected relative-path diagnostic")
        report["relativeSibling"] = "rejected-while-present"
    else:
        launch("relative", "--check-config", project/"project.ini")
        launch("relative-calculate", "-c", project/"project.ini", "-s", "-t", "0.4", "-x")
        report["relativeResult"] = check_variant(project, rows)
        report["sharedTraces"] = {name: measure(project/"StatisticLog"/(name+".Output.txt"))[1]
                                  for name in traces}
        report["relativeSibling"] = "resolved"
    # Explicit, fixture-specific relocation. General projects require individual review.
    relative_before = inventory(relative)
    project = work/"Rebound01"
    project.mkdir()
    for name in MODEL:
        if name != "Parameters_00.xml":
            shutil.copyfile(backup/"Work01/Project"/name, project/name)
    local = project/"Reviewed_00.xml"
    shutil.copyfile(backup/"Work01/Shared/Parameters_00.xml", local)
    require(measure(local) == measure(shared), "External parameter copy mismatch")
    ini = project/"project.ini"
    ini.write_bytes(ini.read_bytes().replace(b"../Shared/Parameters_00.xml", local.name.encode("ascii")))
    launch("rebound", "--check-config", ini)
    launch("personal", "-c", ini, "-s", "-t", "0.4", "-x")
    report["personal"] = check_variant(project, rows)
    if not args.replay_03:
        require(report["relativeResult"] == report["personal"] and
                all(measure(project/"StatisticLog"/(key+".Output.txt"))[1] == value
                    for key, value in report["sharedTraces"].items()), "Shared and local copies disagree")
    require(measure(shared)[1] == original["Work01/Shared/Parameters_00.xml"], "Personal edit lost")
    require(measure(project/"README.md")[1] == original["Work01/Project/README.md"], "Local note lost")
    protected = {p.relative_to(data).as_posix(): measure(p)[1] for p in
                 [*(fig/"StatisticLog"/(name+".Output.txt") for name in traces),
                  ini, local, shared, project/"README.md", project/"StatisticLog/PGenerator.Output.txt",
                  iris/"input_data.txt", iris/"project.ini", fig/"project.ini"]}

    def intact():
        require(inventory(old) == inventory(backup) == original, "Backup or original changed")
        require_pins(data, protected)
        require(before == inventory(conflict) and relative_before == inventory(relative), "A retained copy changed")

    intact()
    operation("developer", "plan")
    operation("developer", "yes")
    confirm("developer-check", True)
    intact()
    operation("rollback", "plan")
    operation("rollback", "yes")
    confirm("rollback-check", False)
    launch("reopen", "--check-config", project/"project.ini")
    intact()
    operation("remove", "plan")
    operation("remove", "yes")
    require(not app.exists(), "Application still installed")
    intact()
    require(measure(args.legacy) == (55342718, OLD) and measure(args.full)[1] == args.full_sha256,
            "Distribution media changed")
    report.update(kept=protected, rolledBack=True, removed=True, sourceUnchanged=True)
    write_new(out/"report.json", document(report))
    print("Verified", report["signals"], report["personal"], len(checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("legacy", "full", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--full-sha256", required=True)
    parser.add_argument("--approved", required=True)
    parser.add_argument("--replay-03", action="store_true", help="reproduce the known 0.0.0.3 sibling-path failure")
    run(parser.parse_args())
