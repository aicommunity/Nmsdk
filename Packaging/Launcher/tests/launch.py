"""Synthetic package, eight fixed entry points. Never starts an actual product or service."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile


def require(test,reason):
    if not test:
        raise RuntimeError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    return {f.relative_to(path).as_posix(): sha(f) for f in path.rglob("*") if f.is_file()}


def wait_for(file):
    for _ in range(300):
        if file.is_file():
            return
        time.sleep(.025)
    raise RuntimeError(f"child timeout: {file.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("layout","work","fixture","probe","launcher"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--qt",required=True)
    parser.add_argument("--desk",type=Path)
    parser.add_argument("--service",type=Path)
    args = parser.parse_args()
    sys.path.insert(0,str(args.layout.resolve()))
    import layout
    win = sys.platform=="win32"
    os_name = "Win" if win else "Linux"
    suffix = ".exe" if win else ""
    target = "win-x64-qt5" if win else "linux-x64-qt"+args.qt
    qt = "5.15.2" if win else "5.15.3" if args.qt=="5" else "6.2.4"
    binaries = {"gui":("Bin/Platform","NeuroModeler"),"console":("Bin/Platform","NeuroModelerConsole"),
                "dispatcher":("Portal","NeuroModelerDispatcher"),"compute":("Portal","NeuroModelerCompute"),
                "portal":("Portal","NeuroModelerPortal"),"developer-gui":("Bin/Platform","NeuroModeler"),
                "developer-console":("Bin/Platform","NeuroModelerConsole"),
                "developer-compute":("Portal","NeuroModelerCourseCompute")}
    def program(role):
        folder,exe = binaries[role]
        return folder+"/"+("Developer-" if role.startswith("developer-") else "")+os_name+"/"+exe+suffix

    home = Path(tempfile.mkdtemp(prefix="probe-",dir=args.work.resolve()))
    print("Fixture:",home,flush=True)
    (home/"synthetic.txt").write_text("only test programs\n",encoding="ascii")
    (home/"apps").mkdir(mode=0o700)
    install = home/"apps/Поставка 01"
    caller = home/"Рабочая папка"
    caller.mkdir()
    data = home/"Данные 01"
    pins = []
    sizes = {}
    report = {"target":target,"synthetic":True,"checks":[],"entries":{},"sizes":sizes,
              "binaries":{file.name:sha(file) for file in (args.fixture,args.probe,args.launcher)}}
    def passed(name):
        print("ok",name,flush=True)
        report["checks"].append(name)
    for generation in (1,2):
        folder=home/f"inputs{generation}"
        plan=dict(target=target,version=f"1.0.{generation}",qt=qt,files={})
        def add(kind,name,raw,exe=False):
            path = folder/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            plan["files"][name]=dict(root="input",part=kind,path=name,executable=exe,
                                     sha256=layout.digest(raw),size=len(raw))
        add("bootstrap","NeuroModelerSetup"+suffix,b"Not a setup program",True)
        for role in binaries:
            add("developer" if role.startswith("developer-") else "base",program(role),args.probe.read_bytes(),True)
        for file in ("Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini",
                     "Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022/project.ini",
                     "Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_NSPNeuronBio2_syns/Parameters_00.xml",
                     "Bin/Help/ru/console.html","Bin/ClDesc/blank.xml","Bin/WatchPresets/example.xml"):
            add("base",file,f"sample {generation}".encode())
        if not win:
            for part,prefix in (("base",""),("developer","Developer-")):
                add(part,"Bin/Platform/"+prefix+"Linux/lib/libProbeDesk.so",args.desk.read_bytes())
                add(part,"Portal/"+prefix+"Linux/lib/libProbePortal.so",args.service.read_bytes())
        archive = home/f"payload{generation}"
        pins.append(layout.create(plan,{"input":folder},archive)["layoutSha256"])
        with zipfile.ZipFile(archive/"Full.zip") as f:
            f.extractall(home/f"v{generation}")

    def command(cmd,expected=0,cwd=caller,*,env=None,diagnostic=None):
        process = subprocess.run(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25)
        require(process.returncode==expected,
                f"{cmd[0]} returned {process.returncode} instead of {expected}: "
                +process.stderr.decode("utf-8","replace")[:400])
        if diagnostic:
            require(diagnostic in process.stderr and str(home).encode() not in process.stderr,
                    "missing or non-private diagnostic")
        return process.stdout.decode("utf-8").strip()

    def fixture(mode,code=0):
        return Path(command([args.fixture,target,*pins,mode],code,home))

    def launch(role,*arguments,profile=data):
        return [args.launcher,"--root",install,"--data",profile,"--target",target,
                "--approved",pins[0],"--approved",pins[1],role,"--",*arguments]

    base = fixture("create")
    frozen = tree(base)
    require(frozen,"empty fixture")
    command(launch("developer-compute"),65)
    command(launch("unknown"),65)
    command(launch("gui",profile=install/"Profile"),65)
    require(not data.exists(),"bad request created a profile")
    if win:
        deep=home/("x"*100)
        command(launch("gui",profile=deep),65)
        require(not deep.exists(),"deep request left personal files")
        passed("reject deep personal path before writing data")
    passed("reject wrong role, uninstalled extension and overlapping profile")
    # Data or markers next to the user's chosen project must never select the application profile.
    (caller/".nm-runtime").write_text("redirect=elsewhere",encoding="utf-8")
    (caller/"Проект").mkdir()
    project=caller/"Проект"/"project.ini"
    project.write_bytes(b"selected user project")
    extras = ('', 'a "quoted" word', 'a\\b\\', 'x\\"y', 'путь и имя', '&& echo failure', '%TEMP%', '$(test)', ';', '&')
    first = json.loads(command(launch("gui","--config","Проект/project.ini",*extras)))
    require(first["arguments"]==["--config",str(project),*extras],"argument corruption or expansion")
    require(Path(first["work"])==data/"Profile/Platform"/os_name,"history location")
    require(Path(first["log"])==data/"Profile/EventsLog"/os_name,"log location")
    require(Path(first["cwd"])==Path(first["work"]),"personal working folder")
    require((Path(first["work"])/"../../Configs").resolve()==data/"Profile/Configs","relative project location")
    require(Path(first["ini"]).read_bytes().startswith(b"[General]"),"missing generated INI")
    first_runtime = data/"Runtime"/(pins[0]+"b")
    require(Path(first["program"])==first_runtime/program("gui"),"wrong runtime")
    sizes["initial"] = sum(f.stat().st_size for f in first_runtime.rglob("*") if f.is_file())
    passed("Unicode paths, relative input, literal arguments and separate writable profile")
    # Moving an entire data root leaves absolute paths in its generated INI files.
    # Preserve the rejected copy as evidence. Only a fresh Runtime is usable here.
    moved = home/"Данные 02"
    shutil.copytree(data,moved)
    snapshot = tree(moved)
    command(launch("console",profile=moved),65,diagnostic=b"without Runtime")
    require(tree(moved)==snapshot, "relocated data changed after refusal")
    restored = home/"Данные 03"
    shutil.copytree(moved,restored,ignore=lambda src,items: ["Runtime"] if Path(src)==moved else [])
    imported = tree(restored)
    resumed = json.loads(command(launch("console",profile=restored)))
    require(Path(resumed["work"])==restored/"Profile/Platform"/os_name and
            Path(resumed["ini"]).is_relative_to(restored/"Runtime") and
            (restored/"Runtime"/(pins[0]+"b")/"Bin").as_posix() in
            Path(resumed["ini"]).read_bytes().decode("mbcs" if win else "utf-8") and
            all(sha(restored/k)==v for k,v in imported.items()) and tree(moved)==snapshot,
            "restored data or regenerated local settings differ")
    passed("relocation rejects stale settings and preserves data with a fresh Runtime")
    # Redirecting Qt test settings must not redirect logs or history into Runtime.
    qt_home = home/"test-settings"
    qt_home.mkdir(mode=0o700)
    isolated = dict(os.environ, NMSDK_PORTAL_TEST_HOME=str(qt_home), QT_QPA_PLATFORM="offscreen")
    snapshot = tree(first_runtime)
    for role in ("gui","console"):
        ordinary = json.loads(command(launch(role)))
        probe = json.loads(command(launch(role),env=isolated))
        require(probe["work"]==first["work"] and probe["log"]==first["log"] and
                Path(probe["ini"]).is_absolute() and probe["ini"]==ordinary["ini"] and
                probe["cwd"]==ordinary["cwd"], "Qt test settings bypassed the personal profile for "+role)
        direct = json.loads(command([ordinary["program"]],env=isolated))
        require(all(direct[k]==probe[k] for k in ("work","log","ini")), "direct profile bypass for "+role)
    require(tree(first_runtime)==snapshot, "test launch changed runtime files")
    passed("offscreen settings preserve the installed GUI and console profile")
    explicit = json.loads(command([first["program"],"--own-workdir"]))
    require(explicit["work"]=="chosen-by-app/","explicit application profile ignored")
    direct = json.loads(command([first["program"]]))
    require(direct["work"]==first["work"] and direct["cwd"]==caller.as_posix(),"direct launch")
    passed("direct launch from independent cwd and explicit work directory precedence")
    keep={data/"Profile/Configs/Model/project.ini":b"user project",
          Path(first["work"])/"NeuroModeler.projecthist":b"history",data/"Workspace/completed/result.bin":b"trace",
          data/"Profile/EventsLog"/os_name/"app.log":b"first launch"}
    for f,content in keep.items():
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(content)
    def preserved():
        return all(f.read_bytes()==content for f,content in keep.items()) and project.read_bytes()==b"selected user project"
    command(launch("console","--config",base/"Bin/Help/ru/console.html"),65)
    command(launch("gui","--config="+str(first_runtime/"Bin/Help/ru/console.html")),65)
    command(launch("console","-c"+str(base/"Bin/Help/ru/console.html")),65)
    command(launch("console","--generate-cldesc"),65)
    linked=caller/"linked.ini"
    os.link(project,linked)
    try:
        command(launch("gui","--config",linked),65)
    finally:
        linked.unlink()
    chosen=json.loads(command(launch("console","-c","Проект/project.ini")))
    require(Path(chosen["arguments"][1])==project,"-c relative path")
    passed("separate -c works and private files cannot select a linked working project")
    command(launch("dispatcher","--gui",first["program"]),65)
    command(launch("console","--portal-run",str(caller)),65)
    command(launch("console","--exit"),37)
    passed("reject installed paths, arbitrary child paths and private command modes, forward exit code")
    # The real RDK engine creates this empty folder on --check-config.
    libraries = first_runtime/"Bin/RTlibs"
    libraries.mkdir()
    command(launch("console"))
    nested = libraries/"extra"
    nested.mkdir()
    command(launch("gui"),65)
    nested.rmdir()
    plugin = libraries/"foreign.txt"
    plugin.write_bytes(b"unexpected")
    command(launch("console"),65)
    require(plugin.read_bytes()==b"unexpected","changed runtime addition")
    plugin.unlink()
    libraries.rmdir()
    libraries.write_bytes(b"wrong kind")
    command(launch("console"),65)
    libraries.unlink()
    if not win:
        libraries.symlink_to(caller, target_is_directory=True)
        command(launch("gui"),65)
        libraries.unlink()
    libraries.mkdir()
    staged = base/"Bin/RTlibs"
    staged.mkdir()
    command(launch("gui"),65)
    staged.rmdir()
    command(launch("gui"))
    passed("only an empty RTlibs directory in the private copy can survive model startup")
    marker = first_runtime/".nm-runtime"
    saved = marker.read_bytes()
    marker.write_bytes(b"../caller")
    command([first["program"]],16,env=isolated)
    command([first["program"]],16)
    command(launch("gui"),65)
    marker.unlink()
    command([first["program"]],16,env=isolated)
    command([first["program"]],16)
    command(launch("gui"),65)
    marker.write_bytes(saved)
    passed("offscreen settings cannot bypass missing or corrupt runtime markers")
    history=Path(first["work"])/"NeuroModeler.projecthist"
    original=history.read_bytes()
    history.unlink()
    try:
        os.link(project,history)
        command([first["program"]],16)
        command(launch("gui"),16)
    finally:
        if history.exists():
            history.unlink()
        history.write_bytes(original)
    require(preserved(),"a linked history overwrote a private project")
    passed("missing marker and redirected .projecthist rejected")
    copied = first_runtime/"Bin/Help/ru/console.html"
    raw = copied.read_bytes()
    copied.write_bytes(b"x"*len(raw))
    command(launch("gui"),65,diagnostic=b"private Runtime file changed")
    copied.write_bytes(raw)
    unexpected = first_runtime/"injected.txt"
    unexpected.write_bytes(b"unexpected file")
    command(launch("gui"),65)
    require(unexpected.read_bytes()==b"unexpected file","unrecognized content lost")
    unexpected.unlink()
    passed("reject wrong marker, equal-length substitution and additional file")
    require(tree(base)==frozen and preserved(),"base or user data changed")
    expanded = fixture("add")
    expected = tree(expanded)
    addon = data/"Runtime"/(pins[0]+"d")
    if not win:
        os.environ["LD_LIBRARY_PATH"]=str(caller)
        command(launch("gui",profile=home/"path:with-separator"),65)
    for role in binaries:
        entry = json.loads(command(launch(role)))
        require(Path(entry["program"])==addon/program(role),"wrong program "+role)
        report["entries"][role]=str(Path(entry["program"]).relative_to(addon).as_posix())
        if role.endswith(("gui","console")):
            work = data/"Profile/Platform"/(("Developer-" if role.startswith("developer-") else "")+os_name)
            require(Path(entry["work"])==work and Path(entry["ini"]).is_file(),"profile mismatch")
        if not win:
            selected=("Developer-" if role.startswith("developer-") else "")+"Linux/lib"
            paths=[addon/"Bin/Platform"/selected,addon/"Portal"/selected]
            if program(role).startswith("Portal/"):
                paths.reverse()
            require(entry["libraries"]==os.pathsep.join(map(str,paths)), "wrong library paths "+role)
            require(os.environ["LD_LIBRARY_PATH"]==str(caller),"changed parent environment")
        passed("entry "+role)
    dispatch=json.loads(command(launch("dispatcher","--console","@default","--gui","@default",
                                       "--workspace","@default","--fig5","@default","--iris2022","@default")))
    chosen = dict(zip(dispatch["arguments"][::2],dispatch["arguments"][1::2]))
    require(Path(chosen["--gui"])==addon/program("gui") and Path(chosen["--console"])==addon/program("console")
            and Path(chosen["--workspace"])==data/"Workspace" and
            all((Path(chosen[k])/"project.ini").is_file() for k in ("--fig5","--iris2022")),"dispatcher defaults")
    compute=json.loads(command(launch("developer-compute","--console","@default")))
    require(Path(compute["arguments"][1])==addon/program("developer-console"),"developer uses stock console")
    require(tree(expanded)==expected and tree(base)==frozen,"installed files changed")
    passed("dispatcher paths, matching compute console and unchanged installed trees")
    work = Path(first["work"])
    with subprocess.Popen(launch("dispatcher","--spawn"),cwd=caller) as running:
        try:
            wait_for(work/"primary.done")
            wait_for(work/"child.ready")
            if not win:
                require(Path((work/"child.exe").read_text())==addon/program("console"),"wrong console")
                require((work/"child.path").read_text()==dispatch["libraries"],"wrong descendant libraries")
                passed("detached console loads modules from both verified directories")
            time.sleep(.25)
            require(running.poll() is None,"launcher left before child")
            fixture("update",75)
            fixture("remove",75)
        finally:
            (work/"child.finish").write_bytes(b"finish")
            result=running.wait(timeout=35)
        require(result==23 and (work/"child.done").exists(),"descendant or primary status")
    passed("detached child keeps application lease until its exit")
    newer = fixture("update")
    after = json.loads(command(launch("gui")))
    require(after["work"]==first["work"] and Path(after["program"])==data/"Runtime"/(pins[1]+"d")/program("gui")
            and preserved() and newer!=expanded, "user data lost after update")
    passed("new build reuses personal projects, history, logs and queue")
    fixture("remove")
    require(not install.exists() and preserved(),"files lost during uninstall")
    command(launch("gui"),65)
    passed("uninstall leaves all personal data and execution copies untouched")
    sizes["allRuntimeBytes"]=sum(f.stat().st_size for f in (data/"Runtime").rglob("*") if f.is_file())
    report.update(checkCount=len(report["checks"]),qt=first["qt"],pins=pins,
                  longestInstalled=max(len(str(base / name)) for name in frozen),
                  longestRuntime=max(len(str(first_runtime / name)) for name in frozen))
    (home/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("PASS",len(report["checks"]),target,sizes,flush=True)


if __name__=="__main__":
    main()
