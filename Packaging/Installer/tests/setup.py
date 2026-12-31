"""Exercise the actual setup program against private inert layouts and loopback."""
import argparse
from collections import Counter
import hashlib
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def invoke(argv, cwd, expected=0, lines=()):
    result = subprocess.run(argv, cwd=cwd, input="\n".join(lines)+"\n", capture_output=True,
                            encoding="utf-8", timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    require(result.returncode == expected, (argv[1:2], result.returncode, result.stdout, result.stderr))
    return result


def medium(root, n, layout, target, tool):
    src = root/"sources"
    plan = dict(target=target, version="0.0.0."+str(n), qt={
        "win-x64-qt5":"5.15.2", "linux-x64-qt5":"5.15.3", "linux-x64-qt6":"6.2.4"}[target], files={})
    for part, file, data, executable in [
        ("bootstrap", tool.name, tool.read_bytes(), True),
        ("base", "Bin/Test.dat", bytes(range(256))*1024+bytes([n]), False),
        ("developer", "Developer/Example.h", b"// sample", False),
    ]:
        dest=src/file
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        if executable and sys.platform!="win32":
            dest.chmod(0o755)
        plan["files"][file]=dict(part=part,root="input",path=file,executable=executable,
                                 size=len(data),sha256=hashlib.sha256(data).hexdigest())
    info=layout.create(plan,{"input":src},root/"generated")
    for mode in ("Full","Lite"):
        with zipfile.ZipFile(root/"generated"/(mode+".zip")) as archive:
            archive.extractall(root/mode)
        if sys.platform!="win32":
            (root/mode/tool.name).chmod(0o755)
    return info["layoutSha256"]


def test(args, layout, local_server, target, home):
    tool=args.production
    one,two,three=[medium(home/f"{n:02}",n,layout,target,tool) for n in (1,2,3)]
    installed=home/"Тест программы"
    full=home/"01"/"Full"
    lite=home/"01"/"Lite"
    test_file=home/"Мои данные"
    test_file.write_bytes(b"untouched")
    counts=Counter()

    def cli(op, *extra, binary=tool, expected=0, pins=(one,), path=installed):
        params=[binary,op,"--target",target,"--json"]
        if op!="verify":
            params.extend(("--root", path))
        for value in pins:
            params.extend(("--approved",value))
        result=invoke([*params,*extra],home,expected)
        obj=json.loads(result.stdout)
        require(obj["ok"]==(expected==0) and str(home) not in result.stdout, obj)
        if not expected:
            require(obj["operation"]==op and obj["target"]==target, obj)
        else:
            require(obj["message"] and any("А"<=c<="я" for c in obj["message"]),obj)
        phases=[json.loads(line) for line in result.stderr.splitlines()]
        require(all("phase" in event for event in phases),phases)
        counts["cli"]+=1
        counts["refused" if expected else "accepted"]+=1
        return obj,phases

    def wizard(lines, expected, message):
        result=invoke([full/tool.name,"--interactive"],home,expected,lines)
        require(message in result.stdout+result.stderr, result.stdout+result.stderr)
        counts["wizard"]+=1

    require("Мастер установки" in invoke([tool,"--help"],home).stdout,"help")
    model=invoke([args.model,target,one,two,three],home)
    require("PASS SetupModel" in model.stdout,model.stdout)
    counts["model"]=1
    package=["--medium",full,"--mode","full"]
    upgrade=["--medium",home/"02"/"Full","--mode","full"]
    # Real binary inside the generated Full, no explicit --medium.
    report,_=cli("verify","--mode","full",binary=full/tool.name)
    require(report["files"]==2 and report["pin"]==one and report["testPackage"],report)
    report,_=cli("install",*package,"--plan")
    require(report["files"]==1 and report["status"]=="plan" and report["confirmation"] and
            report["fileBytes"]==report["candidateBytes"]==report["runtimeBytes"]==262145 and
            not report["downloadBytes"],report)
    cli("install",*package,expected=64)
    cli("install",*package,"--yes","--plan",expected=64)
    cli("install",*package,"--yes",pins=(),expected=64)
    cli("install",*package,"--yes",pins=(two,),expected=69)
    cli("install",*package,"--yes","--origin",one+"=https://example.invalid/",expected=64)
    cli("install",*package,"--yes","--root",installed,expected=64)
    require(not installed.exists(),"writes during preview or invalid requests")

    platform=[] if sys.platform=="win32" else [target[-1]]
    create=["1",*platform,str(installed),one,"","1"]
    wizard([*create,"нет"],130,"тестовый пакет")
    require(not installed.exists(),"decline")
    wizard(["!"],130,"отменена")
    wizard(["1",*platform,str(installed),"invalid","","1","ДА",*create,"ДА"],0,"Активная версия")
    current=installed/"current"
    initial=current.read_bytes()
    cli("install",*package,"--yes",expected=65)
    cli("rollback","--yes",expected=69)
    cli("developer",*upgrade,"--yes",pins=(one,two),expected=65)
    cli("update",*package,"--yes",expected=65)
    require(current.read_bytes()==initial,"refusals changed current")
    done,_=cli("developer",*package,"--yes")
    require(done["developer"] and done["fileBytes"]==262154 and not done["previousDeveloper"],done)
    cli("developer",*package,"--yes",expected=65)
    cli("update",*upgrade,pins=(one,two),expected=64)
    update,phases=cli("update",*upgrade,"--yes",pins=(one,two))
    require(update["developer"] and update["previousDeveloper"] and update["pin"]==two and
            any(e["phase"]=="before-switch" for e in phases),update)
    cli("rollback",pins=(one,two),expected=64)
    back,_=cli("rollback","--yes",pins=(one,two))
    require(back["pin"]==one and back["developer"] and back["previous"]=="0.0.0.2",back)
    check,_=cli("check")
    require(check["version"]=="0.0.0.1" and check["developer"],check)
    cli("remove","--yes",expected=69)  # second edition not approved
    dirty=installed/"versions"/(one+"d")/"program"/"Bin"/"Test.dat"
    before=dirty.read_bytes()
    dirty.write_bytes(bytes([before[0]^1])+before[1:])
    cli("check",expected=65)
    foreign=installed/"own.dat"
    foreign.write_bytes(b"keep")
    cli("remove",pins=(one,two),expected=64)
    require(current.exists(),"removal without confirmation")
    removed,_=cli("remove","--yes",pins=(one,two))
    require(removed["retained"]==1 and removed["folderRemains"] and removed["versionsBefore"]==3 and
            dirty.exists() and foreign.read_bytes()==b"keep" and not current.exists(),removed)

    # Exercise confirmed resumption of a pending uninstall using the real activation record.
    pending=home/"Pending"
    cli("install",*package,"--yes",path=pending)
    (pending/"current").rename(pending/".removing")
    preview,_=cli("remove","--plan",path=pending)
    require(preview["resumingRemoval"] and pending.exists(),preview)
    cli("remove","--yes",path=pending)
    require(not pending.exists(),"pending removal")

    root=home/"Второй пример"
    scratch=home/"scratch"
    scratch.mkdir(mode=0o700)
    calls=Counter()
    payload={part:(full/"payload"/(part+".zip")).read_bytes() for part in ("base","developer")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            calls[self.path]+=1
            if self.path not in ("/payload/base.zip","/payload/developer.zip"):
                self.send_error(404)
                return
            data=payload[Path(self.path).stem]
            self.send_response(200)
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            if self.path=="/payload/base.zip" and calls[self.path]==1:
                self.wfile.write(data[:65536])
                self.close_connection=True
            else:
                self.wfile.write(data)

    with local_server(Handler) as url:
        desc=["--mode","lite","--medium",lite,"--scratch",scratch]
        args_lite=[*desc,"--origin",one+"="+url]
        cli("install",*args_lite,"--yes",path=root,expected=64)
        cli("install",*desc,"--yes",path=root,expected=69)
        cli("install",*desc,"--origin",two+"="+url,"--yes",path=root,expected=69)
        cli("install",*args_lite,path=root,binary=args.local,expected=64)
        cli("verify",*args_lite,binary=args.local,expected=64)
        preview,_=cli("install",*args_lite,"--plan",path=root,binary=args.local)
        require(not calls and preview["confirmation"] and preview["downloadBytes"]==len(payload["base"]) and
                not root.exists(),preview)
        received,phases=cli("install",*args_lite,"--yes",path=root,binary=args.local)
        require(received["downloadBytes"]==len(payload["base"]) and
                any(e["phase"]=="retrying" for e in phases) and calls=={"/payload/base.zip":2},phases)
        addon,_=cli("developer",*args_lite,"--yes",path=root,binary=args.local)
        require(addon["downloadBytes"]==len(payload["developer"]) and addon["developer"] and
                calls=={"/payload/base.zip":2,"/payload/developer.zip":1},addon)
        report,_=cli("verify",*args_lite,"--verify-developer","--yes",binary=args.local)
        require(report["files"]==2 and report["downloadBytes"]==sum(map(len,payload.values())),report)
        require(calls=={"/payload/base.zip":3,"/payload/developer.zip":2},calls)
    require(not list(scratch.iterdir()) and test_file.read_bytes()==b"untouched","changed unrelated files")
    cli("remove","--yes",path=root)
    require(not root.exists(),"clean removal")
    return dict(target=target,counts=counts,requests=calls,preserved=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("layout","production","local","model","work"):
        parser.add_argument("--"+key,required=True,type=lambda s:Path(s).resolve())
    args=parser.parse_args()
    sys.path.insert(0,str(Path(__file__).parent))
    from lite import local_server
    sys.path.insert(0,str(args.layout))
    import layout

    targets=("win-x64-qt5",) if sys.platform=="win32" else ("linux-x64-qt5","linux-x64-qt6")
    for target in targets:
        with tempfile.TemporaryDirectory(prefix="setup-",dir=args.work) as tmp:
            report=test(args,layout,local_server,target,Path(tmp))
            print(json.dumps(report,sort_keys=True),flush=True)
