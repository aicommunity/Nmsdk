"""Replay the frozen historical NPCAClassifier in a Release console."""
import argparse, csv, json, os, shutil, subprocess
from pathlib import Path

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))

root=Path(__file__).resolve().parents[2]
src=root/"Bin/Configs/StructuralTraining/PCAReplay"
parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
args=parser.parse_args()
build=args.build.resolve()
out=build/"structural/PCAReplay"
out.mkdir(exist_ok=True,parents=True)
for path in src.iterdir():
    if path.is_file() and path.name not in ("signals.csv","output_data.txt"):
        shutil.copyfile(path,out/path.name)
for name in ["signals.csv","output_data.txt"]:
    (out/name).unlink(missing_ok=True)
env=dict(os.environ,PATH=os.pathsep.join(map(str,[build/'runtime/Release',root/'Bin/Platform/Win',qt/"bin",os.environ['PATH']])))
with (out/"console.log").open("wb") as stream:
    subprocess.run([root/"Bin/Platform/Win/NeuroModelerConsole.exe","-c","Project.ini","-s","-t","60","-x","-S"],
                   cwd=out,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=600)
expected=json.loads((src/"reference.json").read_text())
bits=[int(x) for x in (out/"output_data.txt").read_text().split()]
with (out/"signals.csv").open(newline="") as stream:
    reader=csv.reader(stream)
    next(reader)
    previous=False
    spikes=[]
    for step,(t,v) in enumerate(reader):
        assert abs(float(t)-step*.0005)<1e-10
        high=float(v)>1e-5
        if high and not previous:
            spikes.append(step)
        previous=high
result=dict(bits=bits,rising_steps=spikes,samples=step+1)
(out/"observed.json").write_text(json.dumps(result,indent=2))
print(f"{len(bits)} decisions, {len(spikes)} rising edges, {bits.count(0)} silent, {step+1} samples")
# The old branch predates channel, synapse and generator changes in autoPreset.
assert bits==expected["bits"] and len(bits)==80
assert result["samples"]==expected["samples"]
assert [int(step*.0005*1.5) for step in spikes]==[i for i,v in enumerate(bits) if v]
diff=[x-y for x,y in zip(spikes,expected["rising_steps"])]
print("Historical shifts, ticks:", {d:diff.count(d) for d in sorted(set(diff))})
assert result==json.loads((src/"autoPreset.json").read_text()),"new dynamics regression"
print("PASS")
