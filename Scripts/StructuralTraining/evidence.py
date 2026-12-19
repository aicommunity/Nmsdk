"""Verify event logs and rendered width, capture reproducible evidence for the GUI review."""
import argparse, hashlib, json, re, shutil, struct
from pathlib import Path
from projects import root

parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("batches",type=Path,nargs="+")
parser.add_argument("--partial",action="store_true")
args=parser.parse_args()
build=args.build.resolve()
base=build/"structural/evidence" if args.partial else root/"Reports/StructuralTraining"
screens=base/"screens" if args.partial else root/"Docs/GUI/StructuralTraining/screens"
screens.mkdir(parents=True,exist_ok=True)
base.mkdir(parents=True,exist_ok=True)
required={"smoke","series","docked","narrow","medium","large","compare","cancel","trainer","mc","spike","legacy","menu","pca","repeat"}
selected={}
checks=[]
for batch in args.batches:
    path=batch if batch.is_dir() else build/"structural"/batch
    for case in json.loads((path/"results.json").read_text(encoding="utf-8")):
        name=case["name"]
        assert case["passed"] and case["rc"]==0 and case["log"][-1]=="PASS",case
        folder=path/name
        screenshots=list(folder.glob("*-preview.png"))
        assert screenshots,folder
        for shot in screenshots:
            image=shot.read_bytes()
            assert image.startswith(b"\x89PNG\r\n\x1a\n")
            w,h=struct.unpack(">II",image[16:24])
            assert w>250 and h>150 and len(image)>2500,(shot,w,h,len(image))
        if (folder/"archive").is_dir():
            data=json.loads((folder/"archive/experiment.json").read_text(encoding="utf8"))
            for key,digest in data["sha256"].items():
                assert hashlib.sha256((folder/"archive"/key).read_bytes()).hexdigest()==digest,key
            restored=[json.loads(line) for line in (folder/"replay.jsonl").read_text().splitlines()]
            assert restored[-1]["event"]=="passed"
            assert restored[0]["D"]==data["final"]["lengths"]
            assert data["structures"][0]["lengths"]==restored[0]["D"]
            assert len(data["structures"])==restored[0]["prototypes"]
            if name in ("trainer","smoke"):
                ref=build/"structural"/("Trainer-restore.jsonl" if name=="trainer" else "Learner-restore.jsonl")
                record=[json.loads(line) for line in ref.read_text().splitlines() if '"event":"trained"' in line][0]
                assert record["D"]==data["final"]["lengths"] and record["S"]==data["final"]["synapses"]
                assert record["seconds"]==data["seconds"] and record["steps"]==len(data["history"])
                assert record["effective"]==data["effective"]
            if name=="smoke":
                assert "confirmed 15/15" in case["log"]
                if not args.partial:
                    assert "renamed calibration row rejected" in case["log"]
                    assert "held out 3/3 presentations" in case["log"]
                    staged=[row for row in data["responses"] if row["stage"]=="test"]
                    assert {row["pattern"]["dataset"][0]["id"] for row in staged}=={"7","56","106"}
                assert data["settings"]["threshold"]==restored[0]["threshold"]
        case["log"]=[re.sub(r"^.*?/Users/StructuralTraining/","Users/StructuralTraining/",s) for s in case["log"]]
        case["screens"]=len(screenshots)
        checks.append(case)
        selected[name]=folder
assert args.partial or required<=selected.keys(),required-selected.keys()
if not args.partial:
    assert {"docked","narrow","smoke"}<={r["name"] for r in checks if r["platform"]=="windows"}
for name,case,state in [
    ("learner","smoke","complete"),("threshold","smoke","threshold"),("network","medium","network"),
    ("topology","mc","active-network"),("signals","mc","prototype-signals"),("structure","smoke","trained-structure"),
    ("editor","narrow","invalid-input"),("forgetting","series","forgetting"),("host","docked","secondary"),
    ("baseline","smoke","baseline"),("menu","menu","created"),("recognition","smoke","held-out"),
    ("history","repeat","comparison")]:
    if case not in selected:continue
    src=selected[case]/(state+"-preview.png")
    if args.partial and not src.exists():continue
    shutil.copyfile(src,screens/(name+".png"))
(base/"gui.json").write_text(json.dumps(checks,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
print("PASS",len(checks),"cases,",sum(x["screens"] for x in checks),"rendered views")
