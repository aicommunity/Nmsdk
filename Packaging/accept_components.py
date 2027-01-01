"""Trial only. Compare the desktop selection with pinned standalone bytes. Never publish the mixed test medium."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import layout
from accept_standalone import measured_output, unpack
from layout import digest, document, load, measure, ordinary, require, sha, write_new, zip_stream

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"Installer"/"tests"))
import parts_setup


def fixture(work, archive, tool, pins, target):
    _, desktop = unpack(archive,work/"source",target,pins)
    full=work/"fixture"
    # The six other components are test entries, never install or launch them.
    _, mixed = parts_setup.fixture(layout,full,target,tool,desktop["version"])
    desktop_parts={"common","console","designer","examples"}
    mixed["files"]={n:row for n,row in mixed["files"].items() if row["part"] not in desktop_parts}
    for path,row in desktop["files"].items():
        mixed["files"][path]=dict(row,part="common" if path=="license.txt" else row["part"])
    for part in ("designer","examples"):
        blob=desktop["parts"][part]
        shutil.copyfile(work/"source"/blob["path"],full/blob["path"])
        require(measure(full/blob["path"])==(blob["size"],blob["sha256"]),part)
        mixed["parts"][part]=blob
    console={name:f for name,f in desktop["files"].items() if f["part"]=="console"}
    with zipfile.ZipFile(work/"source"/"payload"/"console.zip") as source:
        require(source.namelist()==sorted(console),"Unknown console file")
        items={n:(source.read(n),row) for n,row in console.items()}
        for name,(raw,info) in items.items():
            require((len(raw),digest(raw))==(info["size"],info["sha256"]),name)
        for part in ("common","console"):
            dest=mixed["parts"][part]["path"]
            chosen={k:v for k,v in items.items() if mixed["files"][k]["part"]==part}
            with (full/dest).open("wb") as stream:
                mixed["parts"][part]=dict(path=dest,**zip_stream(chosen,stream))
    raw=document(mixed)
    (full/"layout.json").write_bytes(raw)
    return full,mixed,digest(raw)


def exercise(directory,archive,tool,stamp,scratch):
    ordinary(tool)
    require(sha(stamp) and measure(tool)[1]==stamp,"Unapproved setup")
    ref=load(HERE.parent/"Docs"/"ResearchPortal"/"StandaloneEvidence.json")
    client="windows" if os.name=="nt" else "linux"
    row=ref["trials"][client]["report"]
    target=row["target"]
    pins=(row["archive"],row["layout"],row["setup"])
    ordinary(directory.parent,True)
    directory.mkdir(mode=0o700)
    report=dict(archive=pins[0],sourceLayout=pins[1],setup=stamp,target=target,version=row["version"],
                releaseAuthorized=False,fixture=True,cleanSystem=False,calls=[],counts={},runs={})
    with tempfile.TemporaryDirectory(dir=scratch,prefix="nm-") as tmp:
        work=Path(tmp).resolve()
        medium,index,pin=fixture(work,archive,tool,pins,target)
        require(index["setup"]["sha256"]==stamp,"Setup changed")
        report["fixturePin"]=pin
        home,install,data=work/"home",work/"app",work/"data"
        home.mkdir(mode=0o700)
        env=dict(HOME=str(home),TMPDIR=str(home),TEMP=str(home),TMP=str(home),PYTHON_MANAGER_AUTOMATIC_INSTALL="false",
                 PATH="/usr/bin:/bin",LC_ALL="C.UTF-8",NMSDK_LLM_ENABLE="0")
        if os.name=="nt":
            system=Path(os.environ["SystemRoot"])
            env.update({k:os.environ[k] for k in ("SystemDrive","SystemRoot","WINDIR","OS","PATHEXT",
                        "PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS") if k in os.environ})
            env.update(USERPROFILE=str(home),APPDATA=str(home/"Roaming"),LOCALAPPDATA=str(home/"Local"),
                       PATH=os.pathsep.join(map(str,(system/"System32",system))))
        common=["--target",target,"--approved",pin,"--root",install]

        def invoke(label,*args):
            p=subprocess.run([tool,*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL,
                             cwd=home,env=env,timeout=180,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            write_new(directory/(label+".out"),p.stdout)
            write_new(directory/(label+".err"),p.stderr)
            require(p.returncode==0,(label,p.returncode,p.stdout[-120:],p.stderr[-160:]))
            report["calls"].append([label,p.returncode,digest(p.stdout),digest(p.stderr)])
            return p.stdout

        def setup(label,action,*args):
            extra=["--medium",medium,"--mode","full"] if action in ("install","change") else []
            confirm=[] if action=="check" else ["--yes"]
            result=json.loads(invoke(label,action,*common,*extra,*args,*confirm,"--json"))
            require(result["ok"] and not result["developer"] and result["downloadBytes"]==0,label)
            return result

        identities=[]
        for label,action,parts,options in (
            ("desktop","install","console designer examples",("--preset","desktop")),
            ("console","change","console",("--components","console")),
            ("restored","rollback","console designer examples",())):
            result=setup(label,action,*options)
            program=parts_setup.inspect_tree(layout,install,index,parts)
            report["counts"][label]=result["files"]
            require(result["files"]==(row["files"] if label!="console" else
                                      ref["packages"][client]["counts"]["console"]),"Selection differs")
            identities.append(program.parent.name)
            project=directory/label
            relative="Bin/Configs/SpikeSamples/MC-Muscles/MC-M-01-EyeMuscle"
            if label=="desktop":
                shutil.copytree(program/relative,project)
                baseline=work/"sample"
                shutil.copytree(project,baseline)
            else:
                shutil.copytree(baseline,project)
            launch=["--launch","--root",install,"--data",data,"--target",target,"--approved",pin,
                    "--edition","base","--activation",result["activation"],"console","--"]
            check=invoke(label+"-open",*launch,"--check-config",project/"Project.ini")
            require(b"Configuration is VALID" in check and b"Errors: 0" in check and b"Warnings: 0" in check,label)
            invoke(label+"-run",*launch,"--config",project/"Project.ini","--start-calc","--calc-time","0.4",
                   "--exit-after-calc")
            traces=list((project/"StatisticLog").glob("*/EyeMuscle.OutputLength.txt"))
            require(len(traces)==1,"Wrong number of signals")
            measured=measured_output(traces[0],8)
            require(measured==row["runs"]["01"],"Standalone signal mismatch")
            report["runs"][label]=measured
            expected="designer,examples" if label!="console" else "console"
            require(setup(label+"-check","check")["requested"]==expected,"Lost explicit choices")
            require((data/"Runtime"/identities[-1]/"layout.json").read_bytes()==
                    (program.parent/"layout.json").read_bytes(),"Runtime manifest differs")
        require(identities[0]==identities[2]!=identities[1],"Selection rollback failed")
        removed=setup("remove","remove")
        require(removed["removed"]==report["counts"]["desktop"]+report["counts"]["console"] and
                not install.exists() and (data/".nm-user-root").is_file(),"Removal failed")
        report.update(slots=identities,removed=removed["removed"],preserved=True)
    write_new(directory/"verified.json",document(report))
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    for key in ("work","archive","setup","scratch"):
        cli.add_argument("--"+key,required=True,type=Path)
    cli.add_argument("--setup-sha256",required=True)
    args=cli.parse_args()
    result=exercise(args.work.absolute(),args.archive.absolute(),args.setup.absolute(),args.setup_sha256,
                    args.scratch.absolute())
    print(digest(document(result)),result["counts"],result["removed"])
