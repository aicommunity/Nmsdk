"""One auxiliary training control, declared before admission, outside the C20 score."""
import time
from .common_temporal_allocation import middle_controls
from .packet_family_study import require, observation, read, write, sealed, sha
from .guard_c17r import check_usage
from .common_temporal_comparison import measure, packet

NODES={'D-gap':11,'D-full':17,'A-joint':4}


def declare(root,nodes=NODES):
    _,d,_=sealed(root)
    if not middle_controls(d.target.ticks):return
    probe,=middle_controls(d.target.ticks)
    require(probe not in d.test+d.calibration,'reserved probe overlap')
    require(not any('released' in read(f) for f in root.glob('*/training.json')),'after admission')
    dest=root/'guard'
    dest.mkdir()
    write(dest/'plan.json',dict(nodes=nodes,ticks=probe.ticks,time=time.time(),
                                diagnostic=sha(root/'prediction.json'),
                                role='prespecified supplement, excluded from C20 score'))


def job(root,m,nodes=NODES):
    admission=read(root/m/'training.json')
    plan=read(root/'guard/plan.json')
    _,d,_=sealed(root)
    probe,=middle_controls(d.target.ticks)
    require(plan['ticks']==list(probe.ticks) and plan['time']<admission['released'] and
            plan['nodes']==nodes and plan['diagnostic']==sha(root/'prediction.json')
            and probe not in d.test+d.calibration,'guard protocol')
    original=read(root/m/(m+'-cold.json'))
    require(not original['train'] and original['model']==admission['model'],'changed model')
    return dict(original,node=NODES[m],phase='guard',start=0,inputs=[plan['ticks']])


def issue(root,m,nodes=NODES):
    params=job(root,m,nodes)
    p=root/'guard'/m
    p.mkdir()
    write(p/(m+'-guard.json'),params)


def verify(root,m,nodes=NODES):
    run=root/'guard'/m/(m+'-guard')
    params=job(root,m,nodes)
    cost=check_usage(run,params)
    a=read(root/m/'training.json')
    require(cost['start']>=a['released']-10,'premature guard')
    rows,_,_,graph=observation(run,run.with_suffix('.json'))
    require(graph==a['proof']['graph'] and len(rows)==1,'wrong graph')
    z=measure(rows[0],packet(tuple(params['inputs'][0])),graph,rows[0].threshold)
    return dict(ticks=params['inputs'][0],spikes=z['spikes'],peak=max(z['before'],z['after']),
                cpu=cost['cpu'],wall=cost['wall'])
