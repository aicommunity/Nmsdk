"""Paired direct controls on the same development examples. No closed targets."""
import argparse
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.limits.labelled_reader import design
from TimeLearner.limits.areas import TASKS,read
from TimeLearner.limits.point_project import binary,signals,simulate
from TimeLearner.limits.protocol import label_distance,YES,NO,score
from TimeLearner.packet_project_worker import sha,write


def run(a):
    spec=read(a.job)
    key=TASKS[tuple(spec['target'][1:3])]
    rule=spec['calibration']['rule']
    require(spec['calibration']['fixed_geometry'] and spec['train'],'missing matched panel')
    rows=design(spec)[0]
    goal=spec['target']
    path=a.grid/(key+'.gz')
    records=[{},{}]
    with gzip.open(path,'rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                x=next(f).split()
                require(len(x)==10 and (int(x[0]),int(x[1]))==(i,j),'grid')
                d=max(abs(i-goal[1]),abs(j-goal[2]))
                for k,offset in enumerate([2,6]):
                    e,l,h=map(float,x[offset:offset+3])
                    require(all(0<=v<.99 for v in (e,l,h)),'unsafe measurement')
                    records[k][20,i,j,520]=dict(early=e,late=l,tail=h,label=label_distance(d,rule),d=d)
        require(not f.read(),'unexpected rows')
    loader=[a.loader[0],'--library-path',a.loader[1]] if a.loader else []
    root=a.output.resolve()
    if a.exe:
        require(sha(a.exe)==spec['binary'],'wrong binary')
        exe=binary(root,a.exe)
    summaries=[]
    for family,grid in zip(['direct','point'],records):
        seen={tuple(r['ticks']) for r in rows}
        require(all(grid[tuple(r['ticks'])]['label']==r['label'] for r in rows),'wrong label')
        def bounds(t):
            r=grid[t]
            return r['early'] if r['label']==YES else max(r['early'],r['late'],r['tail'])
        pos=[t for t in grid if grid[t]['label']==YES]
        neg=[t for t in grid if grid[t]['label']==NO]
        weak=min([t for t in pos if t in seen],key=lambda t:grid[t]['late'])
        limit=max(sorted(seen),key=bounds)
        lo,hi=bounds(limit),grid[weak]['late']
        admitted=lo<hi
        theta=(lo+hi)/2 if admitted else None
        row=dict(task=key,rule=rule,receiver=family,lo=lo,hi=hi,admitted=int(admitted),threshold=theta,
                 positive=len(pos),negative=len(neg))
        selected=[tuple(goal),weak,limit]
        if admitted:
            hits=[t for t in pos if grid[t]['early']<theta<=grid[t]['late']]
            false=[t for t in neg if bounds(t)>=theta]
            low=max(bounds(t) for t in pos+neg)
            high=min(grid[t]['late'] for t in pos)
            row.update(hit=len(hits),false=len(false),margin_ppm=min(theta-low,high-theta)/theta*1e6)
            selected.extend([min(pos,key=lambda t:grid[t]['late']),max(neg,key=bounds)])
            if false:
                selected.append(min(false,key=lambda t:grid[t]['d']))
        print(key,family,row,flush=True)
        for i,t in enumerate(dict.fromkeys(selected)):
            peaks=grid[t]
            levels=[('measure',.99)]
            if admitted:
                levels.append(('working',theta))
                if key=='C35' and not i:
                    levels.append(('parameter',theta))
            previous=None
            for name,threshold in levels:
                folder=root/(family+str(i)+name)
                if a.exe:
                    r=simulate(folder,a.network,goal,list(t),threshold,family=='point',name=='parameter',exe,loader)
                else:
                    r=signals(folder,goal,list(t))
                if name=='measure':
                    require(not r['events'] and all(abs(r[k]-peaks[k])<1e-10 for k in ('early','late','tail')),
                            'measurement mismatch')
                else:
                    expected='early' if peaks['early']>=theta else 'hit' if peaks['late']>=theta else (
                             'late' if peaks['tail']>=theta else 'silent')
                    actual=score(peaks['label'],520,r['events'])
                    front=next(iter(r['events']),None)
                    observed='silent' if front is None else 'early' if front<520 else 'hit' if front<=1020 else 'late'
                    require(expected==observed,'threshold decision')
                    if peaks['label']==YES and expected=='hit':
                        require(actual['correct'],'repeated response')
                    if name=='parameter':
                        require(previous==r,'different parameter-delay signal')
                    previous=r
                result=dict(binary=spec['binary'],ticks=list(t),goal=goal,reference=peaks,threshold=threshold,
                            measured=r,grid=sha(path),mode=name)
                if a.exe:
                    write(folder/'result.json',result)
                else:
                    require(read(folder/'result.json')==result,'control changed')
        summaries.append(row)
    if a.exe:
        write(root/'results.json',summaries)
    else:
        require(read(root/'results.json')==summaries,'summary changed')
    return summaries


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    p.add_argument('grid',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--network',type=Path)
    p.add_argument('--exe',type=Path)
    p.add_argument('--loader',nargs=2)
    run(p.parse_args())
