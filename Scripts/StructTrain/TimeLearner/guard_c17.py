"""Separate diagnostic on the existing middle-pair training constraint."""
import time
from .packet_family_study import require, read, write, sealed, sha, properties, observation
from .common_temporal_allocation import middle_controls

NODES={'D-gap':4,'D-full':11}


def declare(root):
    _,d,_=sealed(root)
    probe,=middle_controls(d.target.ticks)
    require(probe not in d.test+d.calibration,'reserved probe overlap')
    require(not any(root.glob('D-*/training.json')) or
            not any('released' in read(f) for f in root.glob('D-*/training.json')),
            'guard declaration after admission')
    folder=root/'guard'
    folder.mkdir()
    write(folder/'plan.json',dict(nodes=NODES,ticks=probe.ticks,time=time.time(),
                                  diagnostic=sha(root/'training_paths.txt'),
                                  role='post-design training diagnostic, excluded from C17 score'))


def job(root,m):
    admission=read(root/m/'training.json')
    require(not admission['error'],'untrained guard')
    plan=read(root/'guard/plan.json')
    _,d,_=sealed(root)
    probe,=middle_controls(d.target.ticks)
    require(plan['ticks']==list(probe.ticks) and plan['time']<admission['released'] and
            plan['nodes']==NODES and plan['diagnostic']==sha(root/'training_paths.txt')
            and probe not in d.test+d.calibration,'guard protocol')
    original=read(root/m/(m+'-cold.json'))
    require(not original['train'] and original['model']==admission['model'],'changed model')
    return dict(original,node=NODES[m],phase='guard',start=0,inputs=[plan['ticks']])


def issue(root,m):
    p=root/'guard'/m
    p.mkdir()
    write(p/(m+'-guard.json'),job(root,m))


def verify(root,m):
    run=root/'guard'/m/(m+'-guard')
    f=run.with_suffix('.json')
    params=job(root,m)
    cost=read(run/'usage.json')
    a=read(root/m/'training.json')
    require(params==read(f) and cost['start']>=a['released']-10 and
            properties(run)['PacketBaseline']==str(params['baseline']),'diagnostic run')
    rows,_,_,graph=observation(run,f)
    require(graph==a['proof']['graph'] and len(rows)==1,'wrong graph')
    from .common_temporal_comparison import measure,packet
    z=measure(rows[0],packet(tuple(params['inputs'][0])),graph,rows[0].threshold)
    return dict(ticks=params['inputs'][0],spikes=z['spikes'],peak=max(z['before'],z['after']),
                cpu=cost['cpu'],wall=cost['wall'])
