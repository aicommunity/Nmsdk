"""Verify schema 3 persistence, media boundaries and Launcher refusal without running payloads."""
import argparse
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import zipfile


def run(home, product, target):
    full, desk = home/"Full", home/"Desktop"
    one, before = parts_setup.fixture(layout, full, target, product, "0.0.0.1")
    two, _ = desktop_setup.fixture(layout, desk, target, product, "0.0.0.2")
    root, data = home/"install", home/"data"
    calls = []

    def cli(action,*args,expected=0,medium=None,pins=(one,two)):
        cmd = [product,action,"--target",target,"--json"]
        if action!="verify":
            cmd += ["--root",root]
        if medium:
            cmd += ["--medium",medium,"--mode","standalone" if medium==desk else "full"]
        for pin in pins:
            cmd += ["--approved",pin]
        proc = subprocess.run([*cmd,*args],capture_output=True,timeout=30,cwd=home)
        reply = json.loads(proc.stdout,object_pairs_hook=layout.object_pairs)
        layout.require(proc.returncode==expected and reply["ok"]==(expected==0),
                       (action,args,proc.returncode,reply))
        calls.append(proc.returncode)
        return reply

    # A release pin authenticates the publisher's document, not a local combination.
    for medium, pins in ((desk,(two,)),(full,(one,))):
        cli("install","--plan","--components","console",medium=medium,pins=pins,
            expected=64 if medium==desk else 0)
    cli("install","--plan",medium=full,expected=64)
    cli("install","--preset","desktop",medium=full,expected=64)
    layout.require(not root.exists(),"Preview or missing consent wrote an installation")
    for field in ("console","designer","examples","portal","publications","course","compute","control","developer"):
        document = json.loads(layout.document(before))
        # A renamed or misplaced archive is invalid even with a matching digest.
        document["parts"][field]["path"]="payload/base.zip"
        raw = layout.document(document)
        (full/"layout.json").write_bytes(raw)
        cli("verify","--plan","--preset","desktop",medium=full,pins=(layout.digest(raw),),expected=64)
    (full/"layout.json").write_bytes(layout.document(before))
    layout.require(layout.measure(full/"layout.json")[1]==one,"Fixture did not round-trip")

    auto = cli("install","--yes","--components","designer",medium=full)
    layout.require((auto["requested"],auto["installed"],auto["automatic"],auto["portal"])==
                   ("designer","designer,console","console",False),"Implicit dependency lost")
    path = parts_setup.inspect_tree(layout,root,before,"designer console")
    current = root/"current"
    original = current.read_bytes()
    record = path.parent/"layout.json"
    bytes_before = record.read_bytes()
    doc = json.loads(bytes_before)
    layout.require(doc["layout"]==before and layout.digest(bytes_before)==path.parent.name[:-1],"Bad slot binding")
    cli("check",pins=(layout.digest(bytes_before),),expected=69)
    cli("check",pins=(one,))
    cli("update","--yes",medium=desk,expected=65)
    cli("change","--yes","--components","designer",medium=full,expected=65)
    cli("check","--components","console",expected=64)
    cli("developer","--yes",medium=full,expected=64)
    layout.require(original==current.read_bytes(),"Rejected request activated a slot")

    doc["choices"]="11111111"
    record.write_bytes(layout.document(doc))
    try:
        for action,args in (("check",[]),("remove",["--yes"])):
            cli(action,*args,expected=65)
            layout.require(original==current.read_bytes(),"Tampered selection changed activation")
    finally:
        record.write_bytes(bytes_before)
    explicit = cli("change","--yes","--components","console,designer",medium=full)
    layout.require(explicit["requested"]==auto["installed"] and not explicit["automatic"],
                   "An explicit choice was silently converted to an implicit one")
    second = parts_setup.inspect_tree(layout,root,before,"designer console")
    layout.require(path!=second,"Identical dependency closures aliased different explicit choices")
    layout.require(auto["activation"]==path.parent.name and explicit["activation"]==second.parent.name,
                   "Wrong activation in preview")
    # Same release, edition and files, different explicit choices. Never run either inert binary.
    result=subprocess.run([product,"--launch","--root",root,"--data",data,"--target",target,"--approved",one,
                           "--edition","base","--activation",auto["activation"],"gui","--","--version"],
                          capture_output=True,timeout=30,cwd=home)
    layout.require(result.returncode==65 and b"active selection changed" in result.stderr and not data.exists(),
                   "Stale wizard selection reached the launcher")
    cli("rollback","--yes")
    layout.require(cli("check")["requested"]=="designer","Rollback lost user choices")
    cli("change","--yes","--components","publications",medium=full)
    read = cli("check")
    layout.require(read["portal"] and read["installed"]=="publications","Wrong reading installation")
    for entry in ("gui","console","compute","dispatcher","developer-gui"):
        proc = subprocess.run([product,"--launch","--root",root,"--data",data,"--target",target,
                               "--approved",one,entry,"--","--version"],capture_output=True,timeout=30,cwd=home)
        layout.require(proc.returncode==65 and b"entry unavailable" in proc.stderr and not data.exists(),
                       (entry,proc.returncode,proc.stderr))
    cli("remove","--yes")
    layout.require(not root.exists(),"Installation remains")

    # The reverse transition and all attempts to change a standalone selection are rejected.
    cli("install","--yes",medium=desk)
    saved=current.read_bytes()
    cli("update","--yes",medium=full,expected=65)
    cli("change","--components","console","--yes",medium=full,expected=65)
    layout.require(saved==current.read_bytes(),"Wrong standalone transition")
    cli("remove","--yes")
    layout.require(not root.exists(),"Standalone remains")
    # Each new installation owns two independent checked copies. These are
    # inert payload bytes. Never execute a fixture, even on a successful install.
    name = "NeuroModelerLauncher" + (".exe" if target.startswith("win") else "")
    sample = b"inert launcher"
    for folder, part, choice in ((desk, "console", ()), (full, "common", ("--components", "publications"))):
        index = layout.load(folder/"layout.json")
        archive = folder/index["parts"][part]["path"]
        with zipfile.ZipFile(archive) as source:
            entries = {n: (source.read(n), index["files"][n]) for n in source.namelist()}
        row = dict(part=part, executable=True, size=len(sample), sha256=layout.digest(sample))
        entries[name] = (sample, row)
        index["files"][name] = row
        with archive.open("wb") as stream:
            index["parts"][part].update(layout.zip_stream(entries, stream))
        for bad in (dict(row, executable=False), dict(row, part="designer")):
            index["files"][name] = bad
            raw = layout.document(index)
            (folder/"layout.json").write_bytes(raw)
            cli("install","--plan",*choice,medium=folder,pins=(layout.digest(raw),),expected=64)
            layout.require(not root.exists(),"Unapproved launcher created a folder")
        index["files"][name] = row
        payload = layout.document(index)
        (folder/"layout.json").write_bytes(payload)
        pins = (layout.digest(payload),)
        plan = cli("install","--plan",*choice,medium=folder,pins=pins)
        layout.require(plan["candidateBytes"] == plan["fileBytes"]+len(sample),"Missing launcher overhead")
        cli("install","--yes",*choice,medium=folder,pins=pins)
        slot = current.read_text(encoding="ascii").splitlines()[1]
        entry, original = root/name, root/"versions"/slot/"program"/name
        layout.require(not entry.samefile(original) and entry.read_bytes()==original.read_bytes()==sample,
                       "Missing or aliased launcher")
        if folder==full:
            cli("change","--yes","--components","console",medium=folder,pins=pins)
            cli("rollback","--yes",pins=pins)
            layout.require(entry.read_bytes()==sample,"Entry lost on component changes")
            entry.write_bytes(b"edited")
        removed = cli("remove","--yes",pins=pins)
        if folder==full:
            layout.require(removed["retained"]==1 and list(root.iterdir())==[entry]
                           and entry.read_bytes()==b"edited", "Modified launcher was lost")
        else:
            layout.require(not root.exists() and not removed["retained"],"Unmodified launcher left behind")
    print(json.dumps(dict(target=target,fixture=True,launcherCopies=True,accepted=calls.count(0),
                          rejected=len(calls)-calls.count(0),absentRoles=5,staleSelectionRefused=True)))


if __name__=="__main__":
    cli=argparse.ArgumentParser(allow_abbrev=False)
    for name in ("work","layout","production"):
        cli.add_argument("--"+name,required=True,type=Path)
    args=cli.parse_args()
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(args.layout.resolve())]
    import desktop_setup
    import parts_setup
    import layout
    target="win-x64-qt5" if sys.platform=="win32" else "linux-x64-qt"+os.environ.get("WIZARD_TEST_QT","5")
    with tempfile.TemporaryDirectory(prefix="choice-",dir=args.work) as folder:
        run(Path(folder).resolve(),args.production.resolve(),target)
