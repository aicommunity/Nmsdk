"""D369/A299. Paired external diagnostics on frozen projects, outside all scores."""
from pathlib import Path
import json
import sys
import time
from .common_temporal_allocation import middle_controls, early_probes, training_controls
from .common_temporal_comparison import measure, packet
from .guard_c17r import check_usage
from .packet_family_study import require, observation, read, write, sealed, sha, digest

NODES={'C17':{'D-RC':11,'D-full':4,'A-joint':11},
       'C19':{'D-RC':4,'D-full':11,'A-joint':4}}
HYPOTHESIS='D-RC crosses on both, D-full and A-joint remain silent. No retraining, no changes to any original score.'


def plan(root):
    c,d,h=sealed(root)
    t=d.target.ticks
    prior=set(p.ticks for p in (*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)))
    variants={}
    for task in NODES:
        f=read(root.parent/task/'guard/plan.json')
        a,b,g,z=f['ticks']
        require((a,b,g,z) in prior and g-b==40,'middle pair')
        variants[task]=dict(original=f['ticks'],earlier=[a,b-1,g-1,z],later_seen=(a,b+1,g+1,z) in prior)
        require((a,b-1,g-1,z) not in prior,'previously used')
    require(variants['C19']['later_seen'],'reason for direction')
    return dict(variants=variants,previous=c['design'],prior_count=len(prior),nodes=NODES,
                prediction=HYPOTHESIS,exposure='one earlier displacement per task, outside primary scores')


def folder(base,task,m):
    return base/('C17R' if task=='C17' and m=='A-joint' else task)


def job(root,task,m,reg):
    f=folder(root.parent,task,m)
    r=read(f/m/'training.json')
    result=read(f/m/'result.json')
    exp=read(f/'experiment.json')
    orig=read(f/m/(m+'-cold.json'))
    require(exp['sealed']==read(root.parent/task/'experiment.json')['sealed'],'different task')
    require(result['cold_equal'] and result['complete'] and result['protocol']==exp['design']
            and r['released']<reg['time'] and result['admission']==digest(r['proof']),'model not frozen')
    require(not orig['train'] and orig['model']==r['model'] and orig['binary']==exp['binary'],'snapshot')
    return dict(orig,node=NODES[task][m],phase='guard',start=0,limit=1200,
                inputs=[reg['variants'][task]['earlier']])


def issue(root):
    reg=plan(root)
    p=root/'development/adjacent'
    p.mkdir()
    reg['time']=time.time()
    reg['reader']=sha(Path(__file__))
    write(p/'declaration.json',reg)
    for task,modes in NODES.items():
        dest=p/task
        dest.mkdir()
        for m in modes:
            write(dest/(m+'-guard.json'),job(root,task,m,reg))


def verify(root):
    p=root/'development/adjacent'
    reg=read(p/'declaration.json')
    require(reg==dict(plan(root),time=reg['time'],reader=sha(Path(__file__))),'protocol')
    out={}
    for task,modes in NODES.items():
        out[task]={}
        for m in modes:
            f=folder(root.parent,task,m)
            r=read(f/m/'training.json')
            path=p/task/(m+'-guard')
            params=job(root,task,m,reg)
            cost=check_usage(path,params)
            require(cost['start']>=reg['time']-10,'premature issue')
            rows,_,_,graph=observation(path,path.with_suffix('.json'))
            require(len(rows)==1 and graph==r['proof']['graph'],'graph')
            model=json.loads(r['model'])
            require(rows[0].threshold==model['threshold'],'threshold change')
            z=measure(rows[0],packet(tuple(params['inputs'][0])),graph,rows[0].threshold)
            out[task][m]=dict(ticks=params['inputs'][0],spikes=z['spikes'],peak=max(z['before'],z['after']),
                              threshold=model['threshold'],target=model['late_max'],cpu=cost['cpu'],
                              folder=f.name,binary=cost['binary'],graph=graph)
    return out


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
