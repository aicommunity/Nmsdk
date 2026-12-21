"""Prespecified extension of four repeated stem sequences. Keep primary rows intact."""
import sys
import json
from pathlib import Path
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import training_controls,early_probes,middle_controls
from .packet_family_study import require,read,sha,write,observation,sealed,properties,digest
from .guard_c17r import check_usage
from .compare_packet_restricted import decode

SUPPLEMENT=[[20,249,290,520],[20,249,296,520],[20,247,294,520],[20,251,292,520]]
METHODS={'A-policy':4,'D-policy':17}


def select(folder):
    c,d,h=sealed(folder)
    t=d.target.ticks
    require(list(t)==[20,249,293,520],'assignment')
    past=(*h,*d.test,*d.calibration,*training_controls(t),*early_probes(t),*middle_controls(t))
    known=[set(z) for z in zip(*(q.identities(historical=True) for q in past))]
    return [v for v in SUPPLEMENT if all(k not in s for s,k in zip(known,packet(tuple(v)).identities(),strict=True))]


def job(root,m):
    folder=root.parent/'C32'
    r=read(folder/m/'result.json')
    x=read(folder/m/'training.json')
    spec=read(root/'plan.json')
    require(r['complete'] and r['cold_equal'] and r['admission']==digest(x['proof'])
            and spec['design']==r['protocol'] and spec['protocol']==sha(root/'protocol438.txt')
            and spec['inputs']==select(folder) and spec['inputs'],'frozen negatives')
    before=read(folder/m/(m+'-cold.json'))
    require(not before['train'] and before['model']==x['model'] and before['baseline']==19,'admission')
    return dict(before,phase='guard',inputs=spec['inputs'],start=0,node=METHODS[m])


def verify(base):
    root=base/'D438'
    folder=base/'C32'
    plan=read(root/'plan.json')
    last=max(z['start']+z['wall'] for m in METHODS for z in read(folder/m/'result.json')['costs'])
    rows={}
    for m in METHODS:
        spec=job(root,m)
        run=root/'compat'/m
        cost=check_usage(run,spec)
        require(cost['start']>=max(last,plan['time'])-10,'premature supplement')
        signals,model,_,graph=observation(run,run.with_suffix('.json'))
        require(model==json.loads(spec['model']) and graph==read(folder/m/'result.json')['graph'],'binding')
        data=[]
        for t,z in zip(spec['inputs'],signals,strict=True):
            obs=measure(z,packet(tuple(t)),graph,z.threshold)
            data.append(dict(input=t,spikes=obs['spikes'],peak=max(obs['before'],obs['after'])))
        rows[m]=dict(data=data,cpu=cost['cpu'],threshold=model['threshold'])
    model=read(folder/'summary.json')['results']['A-policy']['timing']
    known={tuple(t) for t in model['controls']+model['calibration']}
    observed={tuple(t) for t in model['test']}
    trains=json.loads(properties(root/'compat/A-policy')['PacketEvidence'])['stem_trains']
    starts=[tuple(decode(z)) for z in trains]
    new=set(starts)-known-observed
    out=dict(methods=rows,starts=starts,novel=len(new))
    if len(new)==4:
        excluded=[i for i,t in enumerate(model['test']) if tuple(t) in known]
        for m in METHODS:
            r=read(folder/m/'result.json')
            panel=[v for i,v in enumerate(r['classified']) if v['kind']!='target' and i not in excluded]
            require(len(panel)==28 and all(t['kind']=='target' or not t['spikes'] for t in
                    [v for i,v in enumerate(r['classified']) if i in excluded]),'primary matches')
            alt=panel+rows[m]['data']
            errors=sum(bool(z['spikes']) for z in alt)
            rows[m]['additional']=dict(n=len(alt),errors=errors,
                margin=None if errors else rows[m]['threshold']-max(z['peak'] for z in alt))
    return out


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,indent=2,sort_keys=True))
