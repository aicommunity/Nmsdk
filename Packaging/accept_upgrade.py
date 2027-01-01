"""Exercise two pinned Full media in a fresh installation. No GUI or network."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from accept_full import extract,environment,pulse,smoke,SOURCE
from launcher_pair import pair
from layout import require,measure,load,document,write_new,verify_tree,ordinary
from native import TARGETS


def increasing(first,second):
    # The reviewed layouts already use canonical, range-checked versions.
    require(all(re.fullmatch(r"0[.]0[.]0[.][1-9][0-9]{0,9}",v) for v in (first,second))
            and int(first.split(".")[-1]) < int(second.split(".")[-1]),
            "Use increasing numbered local-test versions")


def run(a):
    root=a.out
    require(root.is_absolute() and not root.exists() and root.parent.is_dir() and root==root.resolve()
            and not root.is_relative_to(SOURCE),"Use a new private trial directory")
    pins=[a.previous_approved,a.approved]
    require(pins[0]!=pins[1] and a.target.startswith("win")== (os.name=="nt"),"Select two releases for this system")
    launcher=a.launcher.absolute()
    root.mkdir(mode=0o700)
    env=environment(root/"home")
    app,data=root/"Program",root/"Data"
    current=app/"current"
    work=data/"Profile/Configs"
    setup,layouts,proofs=[],[],[]
    for i,(path,stamp) in enumerate(((a.previous,a.previous_sha256),(a.full,a.full_sha256))):
        tool=extract(path,stamp,a.target,root/("Full%02d"%(i+1)))
        if os.name!="nt":
            tool.chmod(0o700)
        index=tool.parent/"layout.json"
        proof=pair(a.target,index,pins[i],launcher,a.launcher_sha256,tool)
        layout=load(index)
        require(proof["scope"]=="local-test","Use only local-test releases")
        setup.append(tool)
        layouts.append(layout)
        proofs.append(dict(proof,mediaSha256=stamp))
    increasing(*(layout["version"] for layout in layouts))
    ext=".exe" if os.name=="nt" else ""
    platform="Win" if os.name=="nt" else "Linux"
    for prefix in ("","Developer-"):
        rel=f"Bin/Platform/{prefix}{platform}/NeuroModelerConsole{ext}"
        require(layouts[0]["files"][rel]["sha256"]!=layouts[1]["files"][rel]["sha256"],"Expected different console builds")
    rows,control=smoke.reference(SOURCE)
    checks=[]
    protected={}
    report=dict(target=a.target,media=proofs,reference=control,checks=checks,states=[],
                attempts=[],series=[],removed=False,cleanSystemProven=False,distributionAuthorized=False)
    options=["--target",a.target,"--approved",pins[0],"--approved",pins[1]]
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    def remember(path):
        ordinary(path)
        key=path.relative_to(data).as_posix()
        require(key not in protected,"Repeated evidence path")
        protected[key]=measure(path)
    def unchanged():
        for key,before in protected.items():
            ordinary(data/key)
            require(measure(data/key)==before,"Changed user data: "+key)
    def record(label,rc,start,expected):
        total=round(time.monotonic()-start,3)
        print(label,rc,total,flush=True)
        checks.append(dict(name=label,code=rc,elapsedSeconds=total))
        require(rc==expected,"Unexpected exit, see "+label)
    def command(label,argv,expected=0):
        start=time.monotonic()
        result=subprocess.run(argv,stdin=subprocess.DEVNULL,cwd=root,env=env,creationflags=flags,
                              timeout=360,capture_output=True)
        write_new(root/(label+".out"),result.stdout)
        write_new(root/(label+".log"),result.stderr)
        record(label,result.returncode,start,expected)
        return result.stdout
    def operation(label,op,which,step="",error=None,medium=None):
        cmd=[setup[which],op,*options,"--json"]
        if op!="verify":
            cmd+=["--root",app]
        if op in ("verify","install","developer","update"):
            cmd+=["--mode","full","--medium",medium or setup[which].parent]
        if step:
            cmd+=["--"+step]
        code={None:0,"busy":75,"changed":65}[error]
        value=json.loads(command(label,cmd,code))
        if error:
            require(value["ok"] is False and value["error"]==error and value["message"],label)
        else:
            require(value["ok"] is True and value["target"]==a.target and value["operation"]==op
                    and value["status"]==("plan" if step=="plan" else "done")
                    and value["downloadBytes"]==0,label)
        return value
    def activate(label,op,source,target,dev):
        before=current.read_bytes() if current.exists() else None
        plan=operation(label+"-plan",op,source,"plan")
        require((current.read_bytes()==before if before else not app.exists()),"Preview wrote activation")
        unchanged()
        result=operation(label+"-yes",op,source,"yes")
        for value in (plan,result):
            require(value["pin"]==pins[target] and value["developer"] is dev and value["testPackage"]
                    and value["version"]==layouts[target]["version"],label)
        unchanged()
        return result
    def launch(role,*params):
        return [launcher,"--root",app,"--data",data,*options,role,"--",*params]
    base=pins[0]+"b"
    first=pins[0]+"d"
    second=pins[1]+"d"
    def tree(slot):
        return app/"versions"/slot/"program"
    def inspect(label,source,order,all_slots=False):
        status=operation(label+"-check","check",source)
        i=pins.index(order[0][:-1])
        dev=order[0].endswith("d")
        version=layouts[i]["version"]
        count=sum(dev or item["part"]=="base" for item in layouts[i]["files"].values())
        require(status["pin"]==pins[i] and status["version"]==version and status["testPackage"]
                and status["developer"] is dev and status["files"]==count and status["versionsBefore"]==len(order),
                "Incorrect active set")
        raw=current.read_bytes()
        header=("NeuroModeler current 1\n"+"\n".join(order)+"\n").encode()
        require(raw==header+hashlib.sha256(header).hexdigest().encode()+b"\n","Different version order")
        require(set(p.name for p in (app/"versions").iterdir())==set(order) and not (app/".next").exists(),"Unexpected slot")
        for slot in (order if all_slots else order[:1]):
            verify_tree(layouts[pins.index(slot[:-1])],tree(slot),slot.endswith("d"))
        for role in (["console","developer-console"] if dev else ["console"]):
            line=command(label+"-"+role,launch(role,"--version")).decode("utf-8-sig").strip()
            require(re.search(r"(?<![\d.])"+re.escape(version)+r"$",line),"Wrong running version: "+line)
            lib="Developer-" if role.startswith("developer") else ""
            rel=f"Bin/Platform/{lib}{platform}/NeuroModelerConsole{ext}"
            exe=data/"Runtime"/order[0]/rel
            require(measure(exe)[1]==layouts[i]["files"][rel]["sha256"],"Wrong runtime binary")
        unchanged()
        report["states"].append(dict(name=label,version=version,pin=pins[i],developer=dev,files=count,
                                     slots=order,currentSha256=hashlib.sha256(raw).hexdigest()))
    def reject(label,error,medium=None):
        before=current.read_bytes()
        folders={p.name for p in app.iterdir()}
        operation(label,"update",1,"yes",error,medium)
        require(current.read_bytes()==before and {p.name for p in app.iterdir()}==folders and
                {p.name for p in (app/"versions").iterdir()}=={base,first},"Rejected update changed active version")
        report["attempts"].append(dict(label=label,error=error,currentSha256=hashlib.sha256(before).hexdigest()))
        unchanged()
    def calculate(label,slot,active=False):
        unchanged()
        fig=work/(label+"-Fig5")
        sample=work/(label+"-Pulse")
        shutil.copytree(tree(slot)/smoke.SAMPLE,fig)
        shutil.copytree(tree(slot)/"Developer/PulseExample/Example01",sample)
        cmd=launch("console","-c",fig/"project.ini","-s","-t","0.4","-x")
        tag=label+"-calculate"
        if active:
            # The launcher is the real parent. Do not equate Popen with a running model.
            # Only a new recorder file from this private project authorizes the attempt.
            marker=fig/"StatisticLog/PGenerator.Output.txt"
            require(not marker.exists(),"Unexpected old signal")
            start=time.monotonic()
            with (root/(tag+".out")).open("xb") as out,(root/(tag+".log")).open("xb") as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                                      cwd=root,env=env,creationflags=flags)
                try:
                    while not marker.is_file() and proc.poll() is None and time.monotonic()-start<180:
                        time.sleep(.005)
                    require(marker.is_file() and proc.poll() is None,"No active recording")
                    elapsed=time.monotonic()-start
                    reject("blocked","busy")
                    report["running"]=dict(marker=marker.relative_to(data).as_posix(),observedSeconds=round(elapsed,4),
                                           activeAfterRefusal=proc.poll() is None)
                finally:
                    rc=proc.wait(timeout=360)
            record(tag,rc,start,0)
            require(report["running"]["activeAfterRefusal"], "Expected the session to remain open after refusal")
        else:
            command(tag,cmd)
        signals=smoke.check_project(fig,root/(tag+".log"),rows)
        code=label+"-pulse"
        command(code,launch("developer-console","-c",sample/"project.ini","-s","-t","0.024","-x"))
        output=sample/"StatisticLog/Stimulus.Output.txt"
        ticks=pulse(output)
        files={name:fig/"StatisticLog"/(name+".Output.txt") for name in signals}
        files["Stimulus"]=output
        for file in files.values():
            remember(file)
        for project in (fig,sample):
            remember(project/"project.ini")
            remember(project/"Model_00.xml")
        hashes={k:measure(file)[1] for k,file in files.items()}
        if report["series"]:
            require(report["series"][0]["outputs"]==hashes,"Numeric output bytes changed")
        report["series"].append(dict(name=label,slot=slot,signals={k:len(v) for k,v in signals.items()},
                                     developerTicks=ticks,outputs=hashes))
    for i in range(2):
        require(operation("verify0"+str(i+1),"verify",i)["pin"]==pins[i],"Unexpected Full")
    activate("initial","install",0,0,False)
    inspect("initial",0,[base])
    note=data/"Workspace"/"research-note.txt"
    write_new(note,b"Private Fig5 project and measurements.\n")
    remember(note)
    activate("extend","developer",0,0,True)
    inspect("extend",0,[first,base])
    # Separate damaged copy. Both original media and their expanded files remain intact.
    broken=root/"Short"
    shutil.copytree(setup[1].parent,broken)
    short=broken/"payload/base.zip"
    original=measure(short)
    with short.open("r+b") as out:
        out.truncate(original[0]-1)
    report["truncation"]=dict(before=original,after=measure(short))
    reject("truncated","changed",broken)
    calculate("before",first,True)
    inspect("rejected",0,[first,base])
    result=activate("upgrade","update",1,1,True)
    require(result["previous"]==layouts[0]["version"] and result["previousDeveloper"],"Lost Developer")
    inspect("upgrade",1,[second,first,base])
    calculate("new",second)
    activate("back","rollback",1,0,True)
    inspect("back",1,[first,second,base])
    calculate("restored",first)
    result=activate("again","update",1,1,True)
    require(result["candidateBytes"]==0,"Should reuse the verified edition")
    inspect("again",1,[second,first,base],True)
    calculate("returned",second)
    unchanged()
    if a.remove:
        plan=operation("remove-plan","remove",1,"plan")
        count=plan["files"]
        require(count==sum(r["files"] for r in report["states"] if r["name"] in ("initial","extend","upgrade")),
                "Incorrect removal plan")
        unchanged()
        result=operation("remove-yes","remove",1,"yes")
        require(result["removed"]==count and result["retained"]==0 and not result["folderRemains"]
                and not app.exists(),"Unexpected removal result")
        report["removed"]=True
        report["removedFiles"]=count
        unchanged()
    require(measure(a.previous)[1]==a.previous_sha256 and measure(a.full)[1]==a.full_sha256,"Media changed")
    report["preserved"]={k:dict(size=n,sha256=h) for k,(n,h) in protected.items()}
    write_new(root/"report.json",document(report))
    print("Verified",len(checks),"commands,",len(protected),"preserved files",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for field in ("previous","full","out","launcher"):
        parser.add_argument("--"+field,required=True,type=Path)
    for field in ("previous-sha256","previous-approved","full-sha256","approved","launcher-sha256"):
        parser.add_argument("--"+field,required=True)
    parser.add_argument("--target",required=True,choices=TARGETS)
    parser.add_argument("--remove",action="store_true",help="Uninstall the three trial versions at the end")
    run(parser.parse_args())
