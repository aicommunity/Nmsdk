"""Exercise the actual post-install flow locally, with no compute engine and no browser."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile

def require(test,reason):
    if not test:
        raise RuntimeError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def until(fn,proc,timeout=32):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        value=fn()
        if value:
            return value
        require(proc.poll() is None,"test driver exited before the expected signal")
        time.sleep(.040)
    raise RuntimeError("timeout waiting for local test driver")


def package(args,target,home,platform,suffix):
    sys.path.insert(0,str(args.layout.resolve()))
    import layout
    src=home/"pieces"
    plan=dict(target=target,version="0.0.0.7",qt={
        "win-x64-qt5":"5.15.2","linux-x64-qt5":"5.15.3","linux-x64-qt6":"6.2.4"}[target],files={})
    def add(part,name,path,executable=False):
        to=src/name
        to.parent.mkdir(parents=True,exist_ok=True)
        if path is None:
            to.write_bytes(b"// Test-only empty example.\n")
        else:
            shutil.copyfile(path,to)
        if executable and sys.platform!="win32":
            to.chmod(0o755)
        plan["files"][name]=dict(part=part,root="input",path=name,executable=executable,size=to.stat().st_size,sha256=digest(to))
    add("bootstrap","NeuroModelerSetup"+suffix,args.setup,True)
    add("developer","Developer/Example.h",None)
    for name in ("NeuroModeler","NeuroModelerConsole"):
        add("base","Bin/Platform/"+platform+"/"+name+suffix,args.probe,True)
    for name in ("NeuroModelerPortal","NeuroModelerDispatcher"):
        add("base","Portal/"+platform+"/"+name+suffix,args.programs/(name+suffix),True)
    for name in ("Fig5.json","Fig5.dat","Iris2022.json"):
        add("base","Portal/"+platform+"/data/"+name,args.programs/"data"/name)
    if sys.platform=="win32":
        # The production dispatcher links OpenSSL directly. Include both
        # runtime files even on developer machines with them on PATH.
        dlls=["Qt5Core.dll","Qt5Network.dll","z.dll"]
        ssl=["libcrypto-3-x64.dll","libssl-3-x64.dll"]
        if any((args.programs/name).exists() for name in [*ssl,"NeuroModelerCompute.exe"]):
            dlls.extend(ssl)
        for name in dlls:
            add("base","Portal/Win/"+name,args.programs/name)
    for name,count in [('SpikeSamples/NM-Neurons/Article2022/Fig5',5),('StructuralTraining/Catalog/Profiles/Iris2022',6)]:
        clean=[f for f in (args.catalog/name).iterdir() if f.is_file() and f.name in {
            'project.ini','README.md','input_data.txt','Model_00.xml','Parameters_00.xml','Interface.xml'}]
        require(len(clean)==count,f"incomplete reference {name}")
        for item in clean:
            add("base","Bin/Configs/"+name+"/"+item.name,item)
    out=home/"media"
    pin=layout.create(plan,{"input":src},out)["layoutSha256"]
    with zipfile.ZipFile(out/"Full.zip") as archive:
        archive.extractall(home/"01/Full")
    if sys.platform!="win32":
        (home/"01/Full/NeuroModelerSetup").chmod(0o755)
    (home/"input.txt").write_text(pin+"\n",encoding="ascii")
    return pin


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("layout","driver","setup","probe","programs","work","catalog"):
        parser.add_argument("--"+key,type=Path,required=True)
    args=parser.parse_args()
    win=sys.platform=="win32"
    platform="Win" if win else "Linux"
    suffix=".exe" if win else ""
    target="win-x64-qt5" if win else "linux-x64-qt"+os.environ.get("WIZARD_TEST_QT","5")
    home=Path(tempfile.mkdtemp(prefix="wizard-start-",dir=args.work.resolve()))
    print("Fixture",home,flush=True)
    for folder in ("private","scratch"):
        (home/folder).mkdir(mode=0o700)
    (home/"sentinel").write_bytes(b"keep")
    pin=package(args,target,home,platform,suffix)
    env=os.environ.copy()
    if win:
        env["PATH"]=str(Path(os.environ["SystemRoot"])/"System32")
    env.update(QT_QPA_PLATFORM="offscreen",XDG_RUNTIME_DIR=str(home/"scratch"),WIZARD_TEST_TARGET=target,
               NMSDK_PORTAL_TEST_HOME=str(home/"scratch"),NMSDK_PORTAL_INSTANCES=str(home/"scratch"/"instances"))
    report={"target":target,"pin":pin,"actualPortal":True,"actualDispatcher":True,
            "browserOpened":False,"modelRun":False,"checks":[],
            "executables":{p.name:digest(p) for p in (args.driver,args.setup,args.probe,
                args.programs/("NeuroModelerPortal"+suffix),args.programs/("NeuroModelerDispatcher"+suffix))}}
    # The disposable stand-ins do not use a GUI profile.
    env.pop("NMSDK_PORTAL_TEST_HOME",None)
    root=home/"private/НМ & 01"
    data=home/"Данные & %(01)"
    index=data/"Workspace/queue.json"
    def passed(text):
        report["checks"].append(text)
        print("ok",text,flush=True)
    def cli(words,expected=0):
        proc=subprocess.run([args.setup,*words],cwd=home,env=env,capture_output=True,timeout=20)
        require(proc.returncode==expected,(proc.returncode,proc.stdout[-384:],proc.stderr[-384:]))
        return proc.stdout
    def connect(post=None,document=False):
        # No proxy. Contact only a wizard-announced private listener.
        con=http.client.HTTPConnection("127.0.0.1",18724,timeout=5)
        try:
            headers={"Origin":"http://127.0.0.1:18724","X-NeuroModeler":"portal"}
            if post:headers["Content-Type"]="application/json"
            con.request("POST" if post else "GET","/" if document else "/api/runs",
                        json.dumps(post).encode() if post else None,headers)
            res=con.getresponse()
            body=res.read()
            require(res.status==200,(res.status,body[:150]))
            if document:return body
            result=json.loads(body)
            require(result.get("ok"),result)
            return result
        finally:
            con.close()
    with (home/"ui.log").open("wb") as out:
        proc=subprocess.Popen([args.driver],cwd=home,env=env,stdout=out,stderr=subprocess.STDOUT)
        def sync(name):
            until(lambda:(home/(name+".ready")).exists(),proc)
        def proceed(name):
            (home/(name+".continue")).write_bytes(b"ok")
        try:
            sync("gui")
            platform_dir=data/"Profile/Platform"/platform
            until(lambda:(platform_dir/"probe-ready").is_file(),proc)
            cli(["remove","--root",root,"--target",target,"--approved",pin,"--yes"],75)
            require((root/"current").is_file(),"active version lost")
            passed("live GUI lease blocks removal, Unicode and punctuation survive both launches")
            (platform_dir/"probe-exit").write_bytes(b"finish")
            proceed("gui")
            sync("reader")
            require(b'data-dispatch="off"' in connect(document=True) and not index.exists(),"reader used a queue")
            passed("reader uses the approved local listener without queue creation")
            proceed("reader")
            sync("busy")
            require(b'data-dispatch="on"' in connect(document=True) and not connect()["runs"],"unrequested submission")
            passed("practice connects to existing CLI layout without submitting any work")
            submitted=connect({"command":str(uuid.uuid4()),"action":"submit","paused":False,"experiment":"neuron:variant:Fig5"})
            def state():
                rows=connect()["runs"]
                require(len(rows)==1 and rows[0]["id"]==submitted["id"],"queue identity")
                return rows[0]["state"]
            until(lambda:state()=="checking",proc,15)
            ready=until(lambda:next((data/"Workspace/runs").glob("*/validation-*/probe-ready"),None),proc,10)
            before=index.read_bytes()
            (home/"checking.json").write_bytes(before)
            proceed("busy")
            sync("cancel")
            require(state()=="checking" and not ready.with_name("probe-exit").exists(),"busy operation interrupted")
            passed("close request leaves validator, portal and queue available")
            connect({"command":str(uuid.uuid4()),"action":"cancel","id":submitted["id"]})
            ready.with_name("probe-exit").write_bytes(b"finish")
            until(lambda:state()=="cancelled",proc,12)
            after=index.read_bytes()
            (home/"cancelled.json").write_bytes(after)
            proceed("cancel")
            sync("pending")
            require(index.read_bytes()==after,"shutdown changed cancellation receipt")
            passed("explicit cancellation, acknowledgement and clean stop")
            # Deliberately replay just the previous in-flight test index with a
            # matching validation folder. No production archive is touched.
            index.write_bytes(before)
            proceed("pending")
            sync("foreign")
            require(index.read_bytes()==before and len(list((data/"Workspace/runs").glob("*/validation-*")))==1,
                    "managed restart reissued the old validation")
            index.write_bytes(after)
            passed("interrupted check retained, no automatic continuation")
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as occupied:
                if win:occupied.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                else:occupied.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                occupied.bind(("127.0.0.1",18724))
                occupied.listen(1)
                proceed("foreign")
                require(proc.wait(timeout=45)==0,"UI driver failed")
                occupied.settimeout(.12)
                try:
                    other,_=occupied.accept()
                except TimeoutError:
                    pass
                else:
                    other.close()
                    raise RuntimeError("unexpected connection to an unverified endpoint")
            require(index.read_bytes()==after,"port conflict changed queue")
            passed("occupied port is not a trusted service in either mode")
        finally:
            if proc.poll() is None:
                # The driver has bounded waits and owns any private channels.
                # Let it release its private desktop even on a failed assertion.
                try:
                    proc.wait(timeout=42)
                except subprocess.TimeoutExpired:
                    proc.terminate();proc.wait(timeout=10)
            print((home/"ui.log").read_text(encoding="utf-8",errors="replace")[-1700:],flush=True)
    args0=["--launch","--root",root,"--data",data,"--target",target,"--approved"]
    cli([*args0,"a"*64,"gui","--"],65)
    different=home/"new-personal"
    cli(["--launch","--root",root,"--data",different,"--target",target,"--approved",pin,
         "--edition","developer","gui","--"],65)
    require(not different.exists(),"stale edition prepared an unapproved execution copy")
    cli([*args0,pin,"portal","--","--help"])
    require((home/"sentinel").read_bytes()==b"keep" and index.read_bytes()==after,"personal data modified")
    passed("embedded CLI accepts exact active pin and refuses stale pin or edition")
    (home/"start.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("PASS",len(report["checks"]),target,flush=True)

if __name__=="__main__":
    main()
