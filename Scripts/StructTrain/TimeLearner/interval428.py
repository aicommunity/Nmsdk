"""D428 and A355. Two fixed contrasts on C31, no fitting."""
import json
from pathlib import Path
import sys
import time
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import middle_controls, training_controls, early_probes
from .packet_family_study import require, observation, read, write, sealed, sha, digest
from .guard_c17r import check_usage

CASES={'early':{'D-RC':11,'D-full':4,'A-coupled':17,'D-displaced':4},
       'wide':{'D-RC':4,'D-full':17,'A-coupled':11,'D-displaced':11}}


def source(root,m):
    return root.parent/'C31'


def protocol(root):
    c,d,h=sealed(root.parent/'C31')
    seen={*h,*d.test,*d.calibration,*training_controls(d.target.ticks),*early_probes(d.target.ticks),
          *middle_controls(d.target.ticks)}
    require(len(seen)==4660 and d.target.ticks==(20,93,389,520),'history')
    old,=middle_controls(d.target.ticks)
    entries={}
    for task,methods in CASES.items():
        probe=packet((20,old.ticks[1]-1,old.ticks[2]+(-1 if task=='early' else 1),520))
        require(probe not in seen and old in seen,'overlap or target')
        binaries={}
        for m in methods:
            x=read(source(root,m)/'experiment.json')
            require(x['design']==c['design'],'registration')
            binaries[m]=x['binary']
        entries[task]=dict(nodes=methods,design=c['design'],ticks=list(probe.ticks),binary=binaries)
    return dict(cases=entries,reader=sha(Path(__file__)),protocol=sha(root/'protocol428.txt'),
                expected_spike=['D-RC'])


def declare(root):
    require(not list((root.parent/'C31').glob('*/result.json')),'after scoring')
    reg=dict(protocol(root),time=time.time())
    (root/'shift').mkdir()
    write(root/'shift/declaration.json',reg)


def job(root,task,m,reg):
    f=source(root,m)/m
    fit=read(f/'training.json')
    ref=read(f/(m+'-cold.json'))
    score=read(f/'result.json')
    entry=reg['cases'][task]
    require(not fit['error'] and fit['released'] and ref['model']==fit['model'] and not ref['train']
            and score['complete'] and score['cold_equal'] and score['admission']==digest(fit['proof'])
            and ref['binary']==entry['binary'][m] and fit['proof']['protocol']==entry['design'],'model')
    require(max(z['start']+z['wall'] for z in score['costs'])<=time.time()+10,'unfinished recognition')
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
            fit=read(source(root,m)/m/'training.json')
            path=root/'shift'/task/m/(m+'-guard')
            if fit['error']:
                require(not path.parent.exists(),'ineligible')
                out[task][m]=dict(error=fit['error'])
                continue
            params=job(root,task,m,reg)
            cost=check_usage(path,params)
            require(cost['start']>=max(reg['time'],fit['released'],
                    max(z['start']+z['wall'] for z in read(source(root,m)/m/'result.json')['costs']))-10,'premature issue')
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
