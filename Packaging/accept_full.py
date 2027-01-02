"""Run a local-test Full install in a new private folder, with separately supplied pins."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from layout import measure, ordinary, require, safe_file, sha, verify_tree, write_new, document, load
from launcher_pair import checked_setup, pair
from native import TARGETS

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / "Scripts/ResearchPortal"))
import smoke


def extract(full, stamp, target, out):
    require(sha(stamp) and measure(full)[1] == stamp, "Full archive differs from review")
    name = "NeuroModelerSetup" + (".exe" if target.startswith("win") else "")
    names = [name, "layout.json", "payload/base.zip", "payload/developer.zip"]
    out.mkdir(mode=0o700)
    (out / "payload").mkdir(mode=0o700)
    with zipfile.ZipFile(full) as bundle:
        require(sorted(bundle.namelist()) == sorted(names), "Full media list")
        for entry in names:
            info = bundle.getinfo(entry)
            require(info.compress_type == zipfile.ZIP_STORED and 0 < info.file_size < 2**31, "Full member")
            with bundle.open(info) as src, (out / entry).open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024**2)
    return out / name


def environment(home):
    home.mkdir(mode=0o700)
    temp = home / "tmp"
    temp.mkdir(mode=0o700)
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("QT_", "NMSDK_", "LD_", "XDG_", "RDK_"))}
    env.update(HOME=str(home), TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp),
               XDG_RUNTIME_DIR=str(temp), PYTHON_MANAGER_AUTOMATIC_INSTALL="false")
    if os.name == "nt":
        system = Path(os.environ["SystemRoot"])
        env.update(USERPROFILE=str(home), APPDATA=str(home / "Roaming"),
                   LOCALAPPDATA=str(home / "Local"), PATH=os.pathsep.join(map(str, [system/"System32", system])))
    else:
        env.update(PATH="/usr/bin:/bin", LC_ALL="C.UTF-8")
    return env


def pulse(output):
    rows = output.read_text(encoding="utf-8-sig").splitlines()
    require(len(rows) == 24, "Developer sample count")
    for i, row in enumerate(rows):
        tick, start, level = map(float, row.replace(",", ".").split())
        require(tick == i and math.isclose(start, i / 1000, abs_tol=1e-12, rel_tol=0) and
                level == (0.75 if 2 <= i % 8 <= 4 else 0), f"Developer at tick {i}")
    return len(rows)


def designer(launch, addon, work, root, traces, rows, output):
    # Exercise both front ends and reopen the same private execution copy
    # after each exit. A cache written inside Runtime makes the next launch fail.
    cases = (("gui", smoke.SAMPLE, "0.4"), ("developer-gui", "Developer/PulseExample/Example01", "0.024"))
    for role, relative, duration in cases:
        project = work / role
        shutil.copytree(addon / relative, project)
        launch(role, role, "--scenario", "designer", "--config", project/"project.ini",
               "--start-calc", "--calc-time", duration, "--exit-after-calc")
        if role == "gui":
            require(smoke.check_project(project, root/"gui.log", rows) == traces, "GUI and console traces differ")
        else:
            result = safe_file(project/"StatisticLog", "Stimulus.Output.txt")
            require(pulse(result) == 24 and result.read_bytes() == output.read_bytes(), "Developer outputs differ")
    launch("reopen", "console", "--check-config", work/"Iris2022/project.ini")


def run(args):
    root, target, pin = args.out, args.target, args.approved
    require(target.startswith("win") == (os.name == "nt") and sha(pin), "Target platform or index")
    require(root.is_absolute() and not root.is_relative_to(SOURCE) and root.parent.is_dir()
            and root == root.resolve() and not root.exists(), "Use a new private folder outside the source")
    root.mkdir(mode=0o700)
    env = environment(root/"home")
    app, data = root/"Program", root/"Data"
    setup = extract(args.full, args.full_sha256, target, root/"Full")
    index = setup.parent/"layout.json"
    if args.embedded:
        proof = checked_setup(target, index, pin, setup)
        proof["embedded"] = True
        launch_cmd = [setup, "--launch"]
    else:
        proof = pair(target, index, pin, args.launcher, args.launcher_sha256, setup)
        launch_cmd = [args.launcher]
    require(proof["scope"] == "local-test", "This check is for local-test releases only")
    if os.name != "nt":
        setup.chmod(0o700)
    layout = load(index)
    rows, control = smoke.reference(SOURCE)
    checks = []
    report = dict(pair=proof, archive=args.full_sha256, checks=checks, reference=control,
                  cleanSystemProven=False, distributionAuthorized=False)
    options = ["--target", target, "--approved", pin]

    def command(label, cmd, expected=0):
        proc = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=360,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        write_new(root/(label+".out"), proc.stdout)
        write_new(root/(label+".log"), proc.stderr)
        print(label, proc.returncode, flush=True)
        require(proc.returncode == expected, f"Unexpected result, see {root / label}")
        checks.append(dict(name=label, code=proc.returncode))
        return proc.stdout

    def execute(operation, step=None):
        label = operation + ("-"+step if step else "")
        cmd = [setup, operation, *options, "--json"]
        if operation != "verify":
            cmd += ["--root", app]
        if operation in ("verify", "install", "developer"):
            cmd += ["--mode", "full", "--medium", setup.parent]
        if step:
            cmd.append("--"+step)
        result = json.loads(command(label, cmd))
        require(result["ok"] and result["operation"] == operation, label)
        return result

    def inspect(developer):
        version = pin + ("d" if developer else "b")
        tree = app/"versions"/version/"program"
        label = "developer-check" if developer else "base-check"
        status = json.loads(command(label, [setup, "check", *options, "--root", app, "--json"]))
        count = sum(x["part"] == "base" or developer for x in layout["files"].values())
        require(status["ok"] and status["pin"] == pin and status["developer"] is developer
                and status["testPackage"] and status["files"] == count, "Wrong activated set")
        verify_tree(layout, tree, developer)
        report[label] = count
        return tree

    def launch(label, role, *params, expected=0):
        return command(label, [*launch_cmd, "--root", app, "--data", data, *options,
                               role, "--", *params], expected)

    execute("verify")
    execute("install", "plan")
    require(not app.exists(), "Preview changed the proposed destination")
    execute("install", "yes")
    base = inspect(False)
    launch("initial", "console", "--help")
    work = data/"Profile/Configs"
    fig = work/"Fig5"
    iris = work/"Iris2022"
    shutil.copytree(base / smoke.SAMPLE, fig)
    shutil.copytree(base/"Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022", iris)
    for project in (fig, iris):
        launch(project.name, "console", "--check-config", project/"project.ini")
    launch("calculate", "console", "-c", fig/"project.ini", "-s", "-t", "0.4", "-x")
    traces = smoke.check_project(fig, root/"calculate.log", rows)
    report["signals"] = {name:len(series) for name,series in traces.items()}
    protected = {p:measure(p) for p in (safe_file(fig/"StatisticLog", name+".Output.txt") for name in traces)}
    require(len(protected) >= 3, "Missing saved signals")
    execute("developer", "plan")
    execute("developer", "yes")
    addon = inspect(True)
    sample = work/"Example01"
    shutil.copytree(addon/"Developer/PulseExample/Example01", sample)
    ini = sample/"project.ini"
    launch("registered", "developer-console", "--check-config", ini)
    launch("missing", "console", "--check-config", ini, expected=1)
    require(b"NCoursePulse" in (root/"missing.out").read_bytes() + (root/"missing.log").read_bytes(),
            "Missing diagnostic for standard edition")
    launch("pulse", "developer-console", "-c", ini, "-s", "-t", "0.024", "-x")
    # Generated logs are intentionally excluded from package member names.
    ordinary(sample, True)
    output = safe_file(sample/"StatisticLog", "Stimulus.Output.txt")
    report["developerTicks"] = pulse(output)
    protected[output] = measure(output)
    if args.designer:
        if args.offscreen_plugins:
            require(os.name != "nt" and args.offscreen_plugins.is_absolute(), "Linux Qt platform directory")
            plugin = safe_file(args.offscreen_plugins, "libqoffscreen.so")
            report["externalOffscreenSha256"] = measure(plugin)[1]
            env.update(QT_QPA_PLATFORM="offscreen", QT_QPA_PLATFORM_PLUGIN_PATH=str(args.offscreen_plugins))
        designer(launch, addon, work, root, traces, rows, output)
        report["designerReopened"] = True
    verify_tree(layout, base, False)
    verify_tree(layout, addon, True)
    require(all(measure(p) == identity for p, identity in protected.items()), "Result changed after upgrade")
    if args.remove:
        execute("remove", "plan")
        execute("remove", "yes")
        require(not app.exists(), "Uninstall did not finish")
        require(all(measure(p) == identity for p, identity in protected.items()), "Results lost at removal")
    report["removed"] = args.remove
    report["preserved"] = {p.relative_to(data).as_posix():digest for p, (_,digest) in protected.items()}
    write_new(root/"report.json", document(report))
    print("Verified", report["signals"], report["developerTicks"])


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--embedded", action="store_true", help="use only the approved Setup --launch in the archive")
    mode.add_argument("--launcher", type=Path, help="use an independently approved standalone launcher")
    parser.add_argument("--launcher-sha256")
    for name in ("full","out"):
        parser.add_argument("--"+name, type=Path, required=True)
    for name in ("full-sha256","approved"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--remove", action="store_true", help="also uninstall this new test installation")
    parser.add_argument("--designer", action="store_true", help="run both Designer applications on a test desktop")
    parser.add_argument("--offscreen-plugins", type=Path, help="directory with the Linux Qt offscreen test plugin")
    args = parser.parse_args(argv)
    if args.embedded and args.launcher_sha256 is not None:
        parser.error("--embedded cannot use a standalone launcher pin")
    if args.launcher:
        if not args.launcher_sha256 or not sha(args.launcher_sha256):
            parser.error("--launcher requires --launcher-sha256")
        args.launcher = args.launcher.absolute()
    if args.offscreen_plugins and not args.designer:
        parser.error("--offscreen-plugins requires --designer")
    return args


def main():
    run(options())


if __name__ == "__main__":
    main()
