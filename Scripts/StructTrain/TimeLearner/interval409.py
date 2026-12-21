"""D409 and A335. One centered change of the inter-pulse interval, no retraining."""
import json
from pathlib import Path
import sys
import time
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import middle_controls, training_controls, early_probes
from .packet_family_study import require, observation, read, write, sealed, sha, digest
from .guard_c17r import check_usage

CASES={'C17':{'D-RC':11,'D-full':4},'C17R':{'A-joint':11},'C28':{'D-RC':17,'D-full':17,'A-coupled':4},
       'D400/C28':{'D-transfer':11},'D403/C17':{'D-half':4}}


def protocol(root):
    _,d,h=sealed(root.parent/'C28')
    seen={*h,*d.test,*d.calibration,*training_controls(d.target.ticks),*early_probes(d.target.ticks),
          *middle_controls(d.target.ticks)}
    seen.add(packet(tuple(read(root.parent/'D403/shift/declaration.json')['cases']['C28']['ticks'])))
    entries={}
    for task,methods in CASES.items():
        path=root.parent/task
        c,study,_=sealed(path)
        center=study.target.ticks
        old,=middle_controls(center)
        probe=packet((20,center[2]-21,center[2]+21,520))
        known=task in ('C17','C17R','D403/C17')
        require(probe not in seen and old in seen and probe.ticks==
                ((20,401,443,520) if known else (20,338,380,520)),'overlap or target')
        entries[task]=dict(nodes=methods,design=c['design'],ticks=list(probe.ticks),
                           binary=read(path/'experiment.json')['binary'])
    return dict(cases=entries,reader=sha(Path(__file__)),protocol=sha(root/'protocol409.txt'),
                expected_spike=['D-RC','D-half'])


def declare(root):
    reg=dict(protocol(root),time=time.time())
    (root/'shift').mkdir()
    write(root/'shift/declaration.json',reg)


def job(root,task,m,reg):
    f=root.parent/task/m
    fit=read(f/'training.json')
    ref=read(f/(m+'-cold.json'))
    score=read(f/'result.json')
    entry=reg['cases'][task]
    require(not fit['error'] and fit['released'] and ref['model']==fit['model'] and not ref['train']
            and score['complete'] and score['cold_equal'] and score['admission']==digest(fit['proof'])
            and ref['binary']==entry['binary'] and fit['proof']['protocol']==entry['design'],'model')
    return dict(ref,node=entry['nodes'][m],phase='guard',start=0,limit=600,inputs=[entry['ticks']])


def issue(root,task,m):
    reg=read(root/'shift/declaration.json')
    require(dict(protocol(root),time=reg['time'])==reg,'changed protocol')
    p=root/'shift'/task/m
    p.mkdir(parents=True)
    write(p/(m+'-guard.json'),job(root,task,m,reg))


def verify(root):
    reg=read(root/'shift/declaration.json')
    require(dict(protocol(root),time=reg['time'])==reg,'changed protocol')
    out={}
    for task,methods in CASES.items():
        out[task]={}
        for m in methods:
            fit=read(root.parent/task/m/'training.json')
            path=root/'shift'/task/m/(m+'-guard')
            if fit['error']:
                require(not path.parent.exists(),'ineligible')
                out[task][m]=dict(error=fit['error'])
                continue
            params=job(root,task,m,reg)
            cost=check_usage(path,params)
            require(cost['start']>=max(reg['time'],fit['released'])-10,'premature issue')
            rows,_,_,graph=observation(path,path.with_suffix('.json'))
            model=json.loads(fit['model'])
            require(len(rows)==1 and rows[0].threshold==model['threshold'] and graph==fit['proof']['graph'],'graph')
            ticks=params['inputs'][0]
            z=measure(rows[0],packet(tuple(ticks)),graph,rows[0].threshold)
            out[task][m]=dict(spikes=z['spikes'],peak=max(z['before'],z['after']),ticks=ticks,
                              binary=cost['binary'],threshold=model['threshold'],graph=graph,cpu=cost['cpu'])
    return out


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
