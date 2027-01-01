"""Exercise a pinned experimental standalone medium with both MC-Muscles samples."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import zipfile

from layout import digest, document, exact_tree, load, measure, ordinary, require, safe_file, sha, write_new


def unpack(archive, dest, target, pins):
    ordinary(archive)
    require(all(map(sha, pins)) and measure(archive)[1] == pins[0], "Unknown archive")
    setup = "NeuroModelerSetup" + (".exe" if os.name == "nt" else "")
    parts = ("console", "designer", "examples")
    names = [setup, "layout.json"] + ["payload/" + part + ".zip" for part in parts]
    dest.mkdir(mode=0o700)
    (dest/"payload").mkdir(mode=0o700)
    with zipfile.ZipFile(archive) as source:
        require(sorted(source.namelist()) == sorted(names), "Wrong standalone medium")
        for name in names:
            info = source.getinfo(name)
            require(info.compress_type == zipfile.ZIP_STORED and 0 < info.file_size < 2**31, "Unexpected entry")
            with source.open(info) as inp, (dest/name).open("xb") as out:
                shutil.copyfileobj(inp, out, 1024**2)
    require(measure(dest/setup)[1] == pins[2] and measure(dest/"layout.json")[1] == pins[1], "Different trial")
    layout = load(dest/"layout.json")
    require(layout["schema"] == 2 and layout["distribution"] == "standalone" and
            layout["target"] == target and layout["setup"]["sha256"] == pins[2] and
            set(layout["parts"]) == set(parts) and layout["version"].startswith("0.0.0."), "Wrong index")
    projects = [n for n in layout["files"] if n.lower().endswith("/project.ini")]
    require(len(projects) == 340 and not any(n.startswith(("Portal/","Developer/")) for n in layout["files"]),
            "Wrong desktop content")
    if os.name != "nt":
        (dest/setup).chmod(0o700)
    return dest/setup, layout


def measured_output(path, frequency):
    lines = path.read_bytes().splitlines()
    require(len(lines) == 800, "Wrong measurement count")
    result = bytearray()
    a = b = c = y = 0.
    gate = .5
    error = 0.
    for i, line in enumerate(lines):
        idx, raw = line.split()
        sample = float(raw.replace(b",", b"."))
        # Parameters in the two distributed fixtures. Rectangular 1 ms pulse at phase zero.
        gate = max(0., min(1., gate + (.4*y - .005*y*y)))
        x = gate if i % (2000 // frequency) < 2 else 0.
        a += (x - .5*c - .74*a) / (.003*2000)
        b += (a - .75*b) / (.0092*2000)
        c += b / (.0327*2000)
        y = .2*c
        require(int(idx) == i and abs(y-sample) <= 1.e-14, "Different muscle output at tick " + str(i))
        error = max(error, abs(y-sample))
        result.extend(struct.pack("<Id", i, sample))
    return dict(rows=len(lines), packed=digest(result), lf=digest(b"\n".join(lines)+b"\n"), maxError=error)


def trial(work, archive, target, pins):
    ordinary(work.parent, True)
    work.mkdir(mode=0o700)
    tool, layout = unpack(archive, work/"medium", target, pins)
    home, root, data = work/"profile", work/"program", work/"data"
    home.mkdir(mode=0o700)
    temp = home/"tmp"
    temp.mkdir(mode=0o700)
    env = dict(HOME=str(home), TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp), PYTHON_MANAGER_AUTOMATIC_INSTALL="false",
               NMSDK_LLM_ENABLE="0", PATH="/usr/bin:/bin", LC_ALL="C.UTF-8")
    if os.name == "nt":
        system = Path(os.environ["SystemRoot"])
        env.update({k:os.environ[k] for k in ("SystemDrive","SystemRoot","WINDIR","OS","PATHEXT",
                                               "PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS") if k in os.environ})
        env.update(USERPROFILE=str(home), LOCALAPPDATA=str(home/"Local"), APPDATA=str(home/"Roaming"),
                   PATH=os.pathsep.join(map(str, (system/"System32",system))))
    report = dict(archive=pins[0], layout=pins[1], setup=pins[2], target=target, version=layout["version"],
                  files=len(layout["files"]), projects=340, cleanSystem=False, releaseAuthorized=False, calls=[], runs={})
    def invoke(label, args, expected=0):
        proc = subprocess.run([tool,*args], cwd=home, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=env, stdin=subprocess.DEVNULL, timeout=120,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        write_new(work/(label+".out"),proc.stdout)
        write_new(work/(label+".err"),proc.stderr)
        require(proc.returncode==expected,(label,proc.returncode,proc.stdout[-250:],proc.stderr[-250:]))
        report["calls"].append([label,proc.returncode,digest(proc.stdout),digest(proc.stderr)])
        return proc

    common = ["--target",target,"--approved",pins[1]]
    def setup(op, *args):
        path = [] if op=="verify" else ["--root",root]
        if op in ("verify","install"):
            path += ["--mode","standalone"]
        obj = json.loads(invoke(op, [op,*common,*path,*args,"--json"]).stdout)
        require(obj["standalone"] and obj["ok"] and not obj["developer"] and obj["downloadBytes"]==0 and
                obj["files"]==report["files"], "Wrong setup result")
        return obj

    setup("verify")
    setup("install","--yes")
    installed = root/"versions"/(pins[1]+"b")/"program"
    exact_tree(installed, layout["files"])
    for name, f in layout["files"].items():
        require(measure(safe_file(installed,name)) == (f["size"],f["sha256"]), "Installed file differs")
    launch = ["--launch","--root",root,"--data",data,*common,"--edition","base"]
    for role in ("portal","dispatcher","compute","developer-gui","developer-console","developer-compute"):
        proc = invoke("excluded-"+role, [*launch,role,"--","--version"],65)
        require(b"entry unavailable" in proc.stderr and not data.exists(), "Unavailable entry created a session")
    inputs = {}
    for case in ("00","01"):
        project = "Bin/Configs/SpikeSamples/MC-Muscles/MC-M-"+case+"-EyeMuscle"
        saved = work/("copy"+case)
        shutil.copytree(installed/project,saved)
        require(not (saved/"History.xml").exists(), "Personal history in distribution")
        for child in saved.iterdir():
            inputs[child] = measure(child)
        ini = saved/"Project.ini"
        chk = invoke("check"+case,[*launch,"console","--","--check-config",ini])
        require(all(v in chk.stdout for v in (b"Configuration is VALID",b"Errors: 0",b"Warnings: 0",
                b"Channels loaded: 1/1",b"Components count per channel: [0]="+(b"2" if case=="00" else b"3"))),
                "Unexpected project structure")
        invoke("run"+case, [*launch,"console","--","--config",ini,"--start-calc","--calc-time","0.4","--exit-after-calc"])
        series = list((saved/"StatisticLog").glob("*/EyeMuscle.OutputLength.txt"))
        require(len(series)==int(case=="01"), "Unexpected recorder")
        if case=="01":
            signal = measured_output(series[0],8)
            require(signal["packed"]=="ab589ba1f938f4393b8def99c46b6e0f7b78277222372545a49e087562bfc5a0",
                    "Output differs from the reference run")
            inputs[series[0]] = measure(series[0])
            report["runs"][case] = signal
        else:
            logs = [file.read_bytes() for file in (saved/"EventsLog").rglob("*")
                    if file.is_file() and not file.is_symlink()]
            require(any(b"Calculation started for all channels" in log and
                        b"Calculation paused for all channels" in log for log in logs),
                    "Missing calculation events for the example without recorder")
            report["runs"][case] = dict(start=True, pause=True, rows=0)
    setup("check")
    report["removed"] = setup("remove","--yes")["removed"]
    require(report["removed"] == report["files"] and not root.exists() and
            all(measure(f)==pin for f,pin in inputs.items()) and (data/".nm-user-root").is_file(), "Removal mismatch")
    report["preserved"] = True
    write_new(work/"verified.json",document(report))
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    cli.add_argument("--target",choices=["win-x64-qt5", "linux-x64-qt6"],required=True)
    for k in ("archive","work"):
        cli.add_argument("--"+k, type=Path, required=True)
    for k in ("archive","layout","setup"):
        cli.add_argument("--"+k+"-sha256", required=True)
    a = cli.parse_args()
    res = trial(a.work.absolute(), a.archive.absolute(), a.target, (a.archive_sha256,a.layout_sha256,a.setup_sha256))
    print(digest(document(res)),res["runs"])
