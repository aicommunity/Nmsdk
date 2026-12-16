# Check and publish a complete GUI preset run.
from pathlib import Path
import hashlib
import json
import math
import sys

folder=Path(sys.argv[1])/'0'
log=(folder/'tests.log').read_text(encoding="utf-8").splitlines()
assert log[-1]=='DONE' and not any(l.startswith(('FAIL','ERROR')) for l in log)
stats=[l.split() for l in log if l.startswith('SWEEP ')]
assert len(stats)==10
plans=[]
files=sorted(folder.glob('Series-*/experiment.json'))
assert len(files)==10, 'Use a new folder for each session'
for file,stat in zip(files,stats):
    _,index,model,complete,finite,count,elapsed,samples,p95,longest=stat
    plan=json.loads(file.read_bytes())['series']
    points=plan['points']
    assert len(points)==int(count)==int(complete) and all(t['done'] for t in points)
    assert sum(t['value'] is not None for t in points)==int(finite)
    assert plan['start']==0 and math.isclose(plan['end']*1000,plan['duration'])
    for point in points:
        run=file.parent/point.pop('folder')
        trace=run/'trace.bin'
        columns=json.loads((run/'trace.json').read_bytes())['columns']
        assert plan['channel'] in columns
        point['bytes']=trace.stat().st_size
        assert point['bytes']>0 and point['bytes']%(8*len(columns))==0
        point['ticks']=point['bytes']//(8*len(columns))
        with trace.open('rb') as f:
            point['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    plans.append(dict(index=int(index),model=model,series=plan,wall_ms=int(elapsed),samples=int(samples),
                      timer_p95_ms=float(p95)/1e6,timer_max_ms=float(longest)/1e6))
assert [p['index'] for p in plans]==list(range(1,11))
peak=int((folder/'peak.txt').read_text())
result=dict(peak_gui_rss=peak,timer_period_ms=20,plans=plans)
out=Path(__file__).resolve().parents[2]/'Docs/GUI/NeuronLab/Sweeps.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(sum(len(p['series']['points']) for p in plans),'points',round(peak/2**20,2),'MiB')
