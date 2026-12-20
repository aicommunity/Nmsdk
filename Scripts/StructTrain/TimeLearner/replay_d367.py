"""D367. Replay only the previously reserved middle control on frozen D-RC.
These are known training diagnostics, outside the primary scores.
"""
from pathlib import Path
import json
import sys
import time
from .common_temporal_allocation import middle_controls
from .common_temporal_comparison import measure, packet
from .guard_c17r import check_usage
from .packet_family_study import require, observation, read, write, sealed, sha, digest

NODES={'C17':11,'C19':4}
M='D-RC'


def job(base,task):
    p=base/task
    c,d,h=sealed(p)
    probe,=middle_controls(d.target.ticks)
    plan=read(p/'guard/plan.json')
    require(probe not in d.test+d.calibration and list(probe.ticks)==plan['ticks'],'reserved control')
    r=read(p/M/'training.json')
    recorded=read(p/M/'result.json')
    require(not r['error'] and recorded['cold_equal'] and recorded['complete'] and
            recorded['protocol']==c['design'] and digest(r['proof'])==recorded['admission'],'training')
    orig=read(p/M/(M+'-cold.json'))
    require(not orig['train'] and orig['model']==r['model'] and orig['baseline']==2 and
            orig['binary']==read(p/'experiment.json')['binary'],'original frozen project')
    return dict(orig,node=NODES[task],phase='guard',start=0,inputs=[plan['ticks']],limit=1200)


def issue(root):
    out=root/'development/D367'
    out.mkdir()
    decl=dict(time=time.time(),expected='spike on both additional controls with archived D-RC, none with D-full',
              prior=sha(root/'development/result.txt'),outside=True)
    write(out/'declaration.json',decl)
    for task in NODES:
        dest=out/task
        dest.mkdir()
        write(dest/'D-RC-guard.json',job(root.parent,task))


def verify(root):
    out=root/'development/D367'
    decl=read(out/'declaration.json')
    require(decl['prior']==sha(root/'development/result.txt') and decl['outside'],'preregistration')
    result={}
    lines=(root/'development/result.txt').read_text().splitlines()
    for task in NODES:
        params=job(root.parent,task)
        run=out/task/'D-RC-guard'
        cost=check_usage(run,params)
        prior=root.parent/task
        full=prior/'guard/D-full/D-full-guard'
        old=read(full.with_suffix('.json'))
        require(old['inputs']==params['inputs'] and not old['train'] and
                old['model']==read(prior/'D-full/training.json')['model'],'different control')
        check_usage(full,old)
        require(cost['start']>=decl['time']-10,'premature supplement')
        result[task]={}
        row=lines.index(task)
        for m,path,ref in [(M,run,1),('D-full',full,3)]:
            q=read(prior/m/'training.json')
            traces,_,_,graph=observation(path,path.with_suffix('.json'))
            require(len(traces)==1 and q['proof']['graph']==graph,'different graph')
            model=json.loads(q['model'])
            z=measure(traces[0],packet(tuple(params['inputs'][0])),graph,traces[0].threshold)
            expected=float(lines[row+ref].split()[-1])
            peak=max(z['before'],z['after'])
            require(bool(z['spikes'])==(expected>=model['threshold']),'crossing')
            if not z['spikes']:require(abs(peak-expected)<1e-12,'peak')
            result[task][m]=dict(ticks=params['inputs'][0],spikes=z['spikes'],peak=peak,
                                target=model['late_max'],threshold=model['threshold'],free=expected,
                                cpu=read(path/'usage.json')['cpu'],binary=read(path/'usage.json')['binary'])
    return result


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
