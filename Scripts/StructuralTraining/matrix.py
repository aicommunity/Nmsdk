"""Run one clean console process per scenario. All writes stay in build or report directories."""
import argparse, concurrent.futures, json, os, subprocess, time
from pathlib import Path
from projects import root, iris, ragged, demo

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))

parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("cases",nargs="*")
parser.add_argument("--workers",type=int,default=2)
parser.add_argument("--continue",dest="resume",action="store_true")
parser.add_argument("--probe",default="StructuralSessionProbe.exe")
parser.add_argument("--out",default="structural")
args=parser.parse_args()
build=args.build.resolve()
out=build/args.out
out.mkdir(exist_ok=True)
runtime=build/'runtime/Release'
env=dict(os.environ,PATH=os.pathsep.join(map(str,[runtime,root/'Bin/Platform/Win',qt/"bin",os.environ['PATH']])))
panel=json.loads((root/'Reports/StructTrainAutoPreset/SynapseComparison/panel-inputs.json').read_text(encoding="utf-8"))
ids=[int(x) for x in panel if x!='mean' and int(x) not in ragged]
assert len(ids)==30
cases=args.cases or ['MC01Learner:layout','MC01Trainer:layout','Learner:restore','Trainer:restore','Learner:only','Learner:preset','Learner:second2','Learner:second3']+[
    name+engine+':matrix' for name in ('MC01','Spike','MC02','MC03','MC05','MC06','MC04') for engine in ('Learner','Trainer')]

def launch(case):
    name,protocol=case.split(':')
    folder=demo/name
    path=out/(name+'-'+protocol+'.jsonl')
    if args.resume and path.exists() and '"event":"passed"' in path.read_text(encoding='utf8'):return 0
    rows=json.loads((folder/'patterns.json').read_text(encoding='utf8'))['dataset']
    used={tuple(x['pattern']) for x in rows if x['split']==0}
    probes=[]
    def include(key,stage):
        row=iris[key]
        token=tuple(row['pattern'])
        if token in used:return False
        probes.append(dict(row,stage=stage))
        used.add(token)
        return True
    if name.startswith('MC03'):
        for label in range(1,4):
            c=0
            for i in range(50*label-49,50*label+1):
                if i not in ids and include(i,'calibration'):
                    c+=1
                    if c==3:break
    for i in ids:include(i,'panel')
    if name.startswith('MC03'):
        for i in range(1,151):include(i,'other')
    panelFile=path.with_suffix('.panel.json')
    panelFile.write_text(json.dumps({'dataset':probes}),encoding='utf8')
    environment=dict(env,NMSDK_STRUCTURAL_PROBE=str(path),NMSDK_PROTOCOL=protocol,NMSDK_PANEL=str(panelFile))
    start=time.monotonic()
    print('start',case,flush=True)
    with path.with_suffix('.log').open('wb') as log:
        proc=subprocess.run([runtime/args.probe,'--config',folder/'project.ini'],
            env=environment,cwd=runtime,stdout=log,stderr=subprocess.STDOUT,timeout=14400)
    print(case,proc.returncode,round(time.monotonic()-start,2),flush=True)
    return proc.returncode
with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
    failures=list(pool.map(launch,cases))
raise SystemExit(int(any(failures)))
