"""Separate, previously declared training controls and old model loading."""
from .packet_family_study import require, observation, read, write, properties, sha
from .compare_c16 import windows
from .common_temporal_comparison import measure, packet

NODES={'D-tip':11,'A-joint':4}


def control(root,m):
    admission=read(root/m/'training.json')
    spec=read(root/'protocol.json')
    original=read(root/m/(m+'-cold.json'))
    require(not admission['error'] and not original['train'] and original['model']==admission['model'],
            'frozen parameters')
    ticks=spec['controls'][m]
    return dict(original,node=NODES[m],phase='guard',start=0,inputs=[ticks])


def issue(root,m):
    dest=root/'guard'/m
    dest.mkdir(parents=True)
    write(dest/(m+'-guard.json'),control(root,m))


def check_usage(p,params):
    cost=read(p/'usage.json')
    task=p.with_suffix('.json')
    require(read(task)==params and cost['node']==params['node'] and cost['binary']==params['binary']
            and not cost['code'] and cost['wall']<=params['limit']+2 and cost['task']==sha(task)
            and cost['parameters']==sha(p/'Parameters_00.xml') and cost['initial']==sha(p/'initial.json'),
            'control project')
    initial=read(p/'initial.json')
    require(initial['IsNeedToTrain']=='0' and initial['PacketModel']==params['model'] and
            initial['PacketBaseline']==str(params['baseline']),'control model')
    return cost


def verify(root,m):
    run=root/'guard'/m/(m+'-guard')
    params=control(root,m)
    cost=check_usage(run,params)
    a=read(root/m/'training.json')
    require(cost['start']>=a['released']-10,'premature guard')
    rows,_,_,graph=observation(run,run.with_suffix('.json'))
    require(graph==a['proof']['graph'] and len(rows)==1,'wrong graph')
    z=measure(rows[0],packet(tuple(params['inputs'][0])),graph,rows[0].threshold)
    return dict(ticks=params['inputs'][0],spikes=z['spikes'],peak=max(z['before'],z['after']),
                cpu=cost['cpu'],wall=cost['wall'])


def compatibility(root):
    binary=read(root/'experiment.json')['binary']
    for m in ['D-gap','A-sync','A-wrong']:
        ref='A-sync' if m=='A-wrong' else m
        new=root/'compat'/m/(m+'-cold')
        old=root.parent/('C17' if m=='D-gap' else 'C16R')/ref/(ref+'-cold')
        params=read(old.with_suffix('.json'))
        params.update(binary=binary,node=11 if m=='D-gap' else 4)
        if m=='A-wrong':
            params['baseline']=5
            usage=check_usage(new,params)
            require(not usage['raw'] and properties(new)['PacketError']=='packet_model_mismatch'
                    and properties(new)['PacketWindows']=='0','wrong family not rejected')
            continue
        check_usage(new,params)
        _,model,_,graph=observation(old,old.with_suffix('.json'))
        _,loaded,_,loaded_graph=observation(new,new.with_suffix('.json'))
        require(graph==loaded_graph and loaded==model and list(windows(new))==list(windows(old)),
                'saved model changed')
