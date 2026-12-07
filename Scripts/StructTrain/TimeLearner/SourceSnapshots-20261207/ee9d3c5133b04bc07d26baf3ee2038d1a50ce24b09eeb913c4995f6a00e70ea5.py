import json,os
from pathlib import Path
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
for n in ['FurtherParallelism-20261202.json','ParallelismDecision-20261202.json','NativeRecordedExportCost5-20261202.json']:
 p=R/'Docs/StructTrain/TimeLearner'/n;v=json.loads(p.read_bytes());print(n,p.stat().st_size,list(v)[:20])
f=json.loads((Path(os.environ['TEMP'])/'tl-fleet-further-parallel-20261201-a1.json').read_bytes())
for w in f['workers']:
 o=w['observation'];print(w['name'],'RAM_GiB',round(o['memory']['available_bytes']/1024**3,3),'logical_cpus',o['cpu']['logical_cpus'],'Native',w['native_processes'])
