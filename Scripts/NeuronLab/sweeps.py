# Check and publish a complete GUI preset run, optionally against a previous run.
from pathlib import Path
import hashlib
import json
import math
import sys

import numpy as np


def check_metric(run,plan,point):
    "Recompute all shipped sweep metrics from binary columns without the C++ evaluator."
    def read(base):
        keys=json.loads(base.with_suffix('.json').read_bytes())['columns']
        rows=np.memmap(base.with_suffix('.bin'),mode='r',dtype='<f8').reshape(-1,len(keys))
        return dict(zip(keys,rows.T))
    trace=read(run/'trace')
    key=plan['channel']
    end=plan['end']+1e-13
    def edges(name):
        offset=name.rsplit('.',1)[0]+'.SwitchOffset[0]'
        if offset in trace:
            valid=trace[offset]>=0
            times=trace['t0'][valid]+trace[offset][valid]
        else:
            rising=np.diff((trace[name]>0).astype(int),prepend=0)>0
            times=trace['t0' if name=='PGenerator.Output' else 't1'][rising]
        return times[(times>=0)&(times<end)]
    mask=trace['t1']<end
    y=trace[key][mask]
    t=trace['t1'][mask]
    metric=plan['metric']
    if metric==0:
        value=y.max()
    elif metric==2:
        value=t[y.argmax()]*1e3
        point.update(minimum=float(y.min()),maximum=float(y.max()),firstSample=bool(y.argmax()==0))
    elif metric in (3,4):
        value=len(edges(key))/(end if metric==4 else 1)
    elif metric in (6,8):
        a,b=edges(plan['stimulus']),edges(key)
        response=b[b>=a[0]] if len(a) else []
        value=None
        if len(response):
            delta=response[0]-a[0]
            if metric==6:value=delta*1000
            elif len(a)>1:value=360*delta/(a[1]-a[0])%360
    elif metric==7:
        ref=read(run.parent/'reference')
        aligned=(t>=ref['t1'][0]-1e-12)&(t<=ref['t1'][-1]+1e-12)
        compare=np.interp(t[aligned],ref['t1'],ref[plan['reference']])
        value=np.sqrt(np.mean((compare-y[aligned])**2))
    else:raise ValueError(metric)
    assert (value is None and point['value'] is None) or (
        value is not None and point['value'] is not None and math.isclose(value,point['value'],rel_tol=1e-9,abs_tol=1e-10)
    ),(run,metric,value,point)
    point['independentCheck']=None if value is None else float(value)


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
        check_metric(run,plan,point)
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
if len(sys.argv)>2:
    previous=json.loads(Path(sys.argv[2]).read_bytes())
    for old,new in zip(previous['plans'],plans,strict=True):
        assert old['series']==new['series'],(old['index'],new['index'])
    result['before_time_column_cache']={
        'peak_gui_rss':previous['peak_gui_rss'],
        'series_match_including_hashes':True,
        'timings':[{k:v for k,v in row.items() if k!='series'} for row in previous['plans']]}
out=Path(__file__).resolve().parents[2]/'Docs/GUI/NeuronLab/Sweeps.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(sum(len(p['series']['points']) for p in plans),'points',round(peak/2**20,2),'MiB')
