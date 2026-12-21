"""D392 and A318. Shift each previously registered supplementary pair by one tick."""
from pathlib import Path
import json
import sys
import time
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import middle_controls, training_controls, early_probes
from .packet_family_study import require, observation, read, write, sealed, sha, digest
from .guard_c17r import check_usage

CASES={'C16R':{'D-gap':4,'A-sync':11},'C26':{'D-first':4,'A-coupled':11},
       'C26R':{'D-direct':11},'C16R2':{'D-direct':11}}


def protocol(root):
    _,d,h=sealed(root.parent/'C27')
    seen={*h,*d.test,*d.calibration,*training_controls(d.target.ticks),*early_probes(d.target.ticks),
          *middle_controls(d.target.ticks)}
    entries={}
    for task,methods in CASES.items():
        path=root.parent/task
        c,study,_=sealed(path)
        center=study.target.ticks
        old,=middle_controls(center)
        probe=packet((20,center[2]-21,center[2]+19,520))
        require(probe not in seen and old in seen and probe.ticks in
                [(20,224,264,520),(20,193,233,520)],'overlap or target')
        entries[task]=dict(nodes=methods,design=c['design'],ticks=list(probe.ticks),
                           binary=read(path/'experiment.json')['binary'])
    return dict(cases=entries,reader=sha(Path(__file__)),protocol=sha(root/'protocol392.txt'),
                expected_spike=['D-gap','D-first'])


def declare(root):
    reg=dict(protocol(root),time=time.time())
    (root/'shift').mkdir()
    write(root/'shift/declaration.json',reg)


def job(root,task,m,reg):
    f=root.parent/task/m
    fit=read(f/'training.json')
    ref=read(f/(m+'-cold.json'))
    entry=reg['cases'][task]
    require(not fit['error'] and fit['released'] and ref['model']==fit['model'] and not ref['train']
            and ref['binary']==entry['binary'] and fit['proof']['protocol']==entry['design'],'model')
    return dict(ref,node=entry['nodes'][m],phase='guard',start=0,limit=1200,inputs=[entry['ticks']])


def issue(root,task):
    reg=read(root/'shift/declaration.json')
    require(dict(protocol(root),time=reg['time'])==reg,'changed protocol')
    folder=root/'shift'/task
    folder.mkdir()
    for m in CASES[task]:
        p=folder/m
        p.mkdir()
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
                require(m=='D-direct' and not path.parent.exists(),'ineligible')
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
