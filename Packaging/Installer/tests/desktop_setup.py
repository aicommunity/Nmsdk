"""Synthetic, inert, standalone-only install/upgrade/rollback and native wizard checks."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def require(ok, why):
    if not ok:
        raise ValueError(why)


def fixture(layout, dest, target, tool, version):
    windows = target.startswith("win")
    bin_dir = "Bin/Platform/" + ("Win/" if windows else "Linux/")
    ext = ".exe" if windows else ""
    setup = tool.read_bytes()
    name = "NeuroModelerSetup" + ext
    index = dict(distribution="standalone", files={}, parts={}, schema=2, target=target,
                 qt="5.15.2" if windows else ("6.2.4" if target.endswith("qt6") else "5.15.3"), version=version,
                 setup=dict(name=name, size=len(setup), sha256=layout.digest(setup)))
    dest.mkdir(parents=True)
    (dest/"payload").mkdir()
    (dest/name).write_bytes(setup)
    if not windows:
        (dest/name).chmod(0o755)
    sources = {
        "designer": {bin_dir+"NeuroModeler"+ext: b"designer", "Bin/Help/ru/index.html": b"ru",
                     "Bin/Help/en/index.html": b"en"},
        "console": {bin_dir+"NeuroModelerConsole"+ext: b"console", "license.txt": b"test"},
        "examples": {"Bin/Configs/Example/Project.ini": version.encode(), "Bin/Configs/Example/blank.txt": b""}}
    for part, entries in sources.items():
        key = "payload/"+part+".zip"
        items = {}
        for path, data in entries.items():
            row = dict(part=part, executable=path.startswith(bin_dir), size=len(data), sha256=layout.digest(data))
            index["files"][path] = row
            items[path] = (data, row)
        with (dest/key).open("xb") as f:
            index["parts"][part] = dict(path=key, **layout.zip_stream(items, f))
    contents = layout.document(index)
    (dest/"layout.json").write_bytes(contents)
    return layout.digest(contents), index


def run(layout, tool, target, home, driver):
    first, second = home/"01/Full", home/"02/Full"
    one, description = fixture(layout, first, target, tool, "0.0.0.1")
    two, _ = fixture(layout, second, target, tool, "0.0.0.2")
    names = set(description["files"])
    root = home/"installed"
    counts = {"accepted":0, "rejected":0}
    def cli(action, folder=None, *options, pins=(one,), expected=(0,), mode="standalone"):
        argv = [tool, action, "--target", target, "--json"]
        if action != "verify":
            argv += ["--root",root]
        if folder:
            argv += ["--mode",mode,"--medium",folder]
        for pin in pins:
            argv += ["--approved",pin]
        result = subprocess.run([*argv, *options], cwd=home, capture_output=True, timeout=30,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        require(result.returncode in expected, (action,result.returncode,result.stdout,result.stderr))
        report = json.loads(result.stdout)
        require(report["ok"] == (result.returncode == 0), report)
        if report["ok"]:
            require(report["standalone"] and not report["developer"] and report["downloadBytes"]==0,report)
            if folder:
                require(report["mode"]=="standalone",report)
        counts["accepted" if report["ok"] else "rejected"] += 1
        return report

    def files(pin):
        folder = root/"versions"/(pin+"b")/"program"
        layout.exact_tree(folder,names)
        return folder

    require(cli("verify",first)["files"]==len(names),"Incomplete verification")
    cli("verify",first,expected=(64,),mode="full")
    cli("verify",first,expected=(69,),pins=(two,))
    cli("install",first,expected=(64,))
    original = (first/"layout.json").read_bytes()
    for before, after in (('"schema":2','"schema":1'), ('"standalone"','"lite"'),
                          ('"examples"','"developer"'), ('Bin/Help/en/', 'Portal/en/'),
                          ('Project.ini','script.py'), ('"executable":true','"executable":false'),
                          ('"payload/console.zip"','"payload/base.zip"')):
        raw = original.replace(before.encode(),after.encode(),1)
        require(raw != original, "Missing mutation")
        (first/"layout.json").write_bytes(raw)
        cli("install",first,"--yes",pins=(layout.digest(raw),),expected=(64,))
        require(not root.exists(),"Changed index created a destination")
    (first/"layout.json").write_bytes(original)
    for part in description["parts"].values():
        archive = first/part["path"]
        data = archive.read_bytes()
        archive.write_bytes(data[:-1])
        cli("install",first,"--yes",expected=(65,))
        require(not root.exists(),"Broken payload activated")
        archive.write_bytes(data)
    require(cli("install",first,"--plan")["status"]=="plan" and not root.exists(),"Plan installed files")
    cli("install",first,"--yes")
    files(one)
    marker = home/"personal.txt"
    marker.write_bytes(b"keep")
    before = (root/"current").read_bytes()
    cli("developer",first,"--yes",expected=(65,))
    cli("update",first,"--yes",expected=(65,))
    require((root/"current").read_bytes()==before, "Failed action changed activation")
    cli("update",second,"--yes",pins=(two,one))
    require((files(two)/"Bin/Configs/Example/Project.ini").read_bytes()==b"0.0.0.2","Old project")
    require(cli("rollback",None,"--yes",pins=(one,two))["pin"]==one,"Wrong rollback")
    require(cli("check",pins=(one,two))["version"]=="0.0.0.1","Wrong active version")
    require((files(one)/"Bin/Configs/Example/Project.ini").read_bytes()==b"0.0.0.1","Newer project")
    cli("remove",None,"--yes",pins=(one,two))
    require(not root.exists() and marker.read_bytes()==b"keep","Removal failed")

    if driver:
        (home/"input.txt").write_text(one+"\n",encoding="ascii")
        (home/"sentinel").write_bytes(b"unchanged")
        for d in ("private","scratch"):
            (home/d).mkdir(mode=0o700)
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_RUNTIME_DIR=str(home/"scratch"),
                   WIZARD_TEST_TARGET=target)
        child = subprocess.run([driver],cwd=home,env=env,capture_output=True,timeout=60)
        print(child.stdout.decode("utf-8","replace"))
        require(child.returncode==0 and b"PASS standalone" in child.stdout,(child.returncode,child.stderr))
        require((home/"sentinel").read_bytes()==b"unchanged" and not list((home/"private").iterdir()),
                "Wizard left an installation")
    print(json.dumps(dict(target=target,fixture=True,wizard=bool(driver),**counts)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("layout","work","production","driver"):
        parser.add_argument("--"+name, type=Path, required=name!="driver")
    args = parser.parse_args()
    sys.path.insert(0,str(args.layout.resolve()))
    import layout
    platform = "win-x64-qt5" if sys.platform=="win32" else "linux-x64-qt"+os.environ.get("WIZARD_TEST_QT","5")
    with tempfile.TemporaryDirectory(prefix="wizard-desktop-",dir=args.work) as tmp:
        run(layout,args.production.resolve(),platform,Path(tmp).resolve(),args.driver.resolve() if args.driver else None)
