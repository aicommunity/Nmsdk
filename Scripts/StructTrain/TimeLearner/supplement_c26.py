"""Prespecified C26 supplements. No influence on admission or primary score."""
import json
from pathlib import Path
import sys
from .common_temporal_allocation import middle_controls
from .common_temporal_comparison import measure, packet
from .guard_c17r import check_usage
from .packet_family_study import require, observation, read, write, sealed

M='D-first'


def plan(root,stage):
    c,d,_=sealed(root)
    rec=read(root/'development'/(stage.lower()+'.json'))
    probe,=middle_controls(d.target.ticks)
    require(rec['stage']==stage and rec['ticks']==list(probe.ticks) and
            probe not in d.test+d.calibration and
            all(c[k]==rec[k] for k in ('design','sealed')),'supplement protocol')
    require(all(rec['time']<read(r).get('released',float('inf'))
                for r in root.glob('*/training.json')),'late hypothesis')
    return rec


def job(root):
    rec=plan(root,'D366')
    admission=read(root/M/'training.json')
    require(not admission['error'] and admission['released']>rec['time'],'not admitted')
    model=read(root/M/(M+'-cold.json'))
    require(not model['train'] and model['model']==admission['model'],'changed model')
    return dict(model,node=11,phase='guard',start=0,inputs=[rec['ticks']])


def issue(root):
    p=root/'development'/M
    params=job(root)
    p.mkdir()
    write(p/(M+'-guard.json'),params)


def verify(root):
    report={}
    for k,m in [('D365','D-scale'),('D366',M)]:
        reg=plan(root,k)
        a=read(root/m/'training.json')
        if a['error']:
            require(not (root/'development'/m).exists() and not (root/'guard'/m).exists(),
                    'tested refused model')
            report[k]=dict(error=a['error'],tested=False)
            continue
        if k=='D365':
            from .guard_c20 import verify as inspect
            from .allocate_c26 import NODES
            report[k]=dict(inspect(root,m,NODES),tested=True)
            continue
        run=root/'development'/m/(m+'-guard')
        check=job(root)
        cost=check_usage(run,check)
        require(cost['start']>=a['released']-10,'premature supplement')
        rows,_,_,graph=observation(run,run.with_suffix('.json'))
        require(graph==a['proof']['graph'] and len(rows)==1,'wrong graph')
        z=measure(rows[0],packet(tuple(reg['ticks'])),graph,rows[0].threshold)
        report[k]=dict(tested=True,ticks=reg['ticks'],spikes=z['spikes'],
                       peak=max(z['before'],z['after']),cpu=cost['cpu'],wall=cost['wall'])
    return report


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
