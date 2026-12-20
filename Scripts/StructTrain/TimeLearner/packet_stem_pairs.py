"""A264 supplementary diagnostics. Reuse an admitted, unchanged model.
Use the C15 model to observe the nominal stem on the C14R pair.
An external decision is never credited to this cross-task diagnostic.
"""
from pathlib import Path
import json
from .packet_family_study import read, write, job, observation, properties, require

PAIRS = {
    'A-nominal': ('C15','C14R',17),
    'A-adjusted': ('C14R','C14R',17),
    'A-control': ('C15','C15',11),
    'A-transfer': ('S25-N','S25-N',4),
}


def pair_job(root,name):
    source,case,n=PAIRS[name]
    folder=root/source
    a=read(folder/'A-if/training.json')
    require(not a['error'] and 'released' in a,'no probe before admission')
    j=job(folder,'A-if','cold',a)
    target=read(root/case/'A-if/A-if-train.json')['target']
    neighbour=target.copy()
    neighbour[1]+=1
    j.update(inputs=[target,neighbour],start=0,node=n,phase='pair')
    return j


def setup_pairs(root):
    for name in PAIRS:
        dest=root/'probes'/name
        dest.mkdir(parents=True)
        write(dest/(name+'-pair.json'),pair_job(root,name))


def decode(train):
    require(len(train)==8,'four pulses')
    starts=[]
    for i in range(0,8,2):
        t,value=train[i]
        require(value==1 and train[i+1]==[t+20,0] and
                (not starts or t>starts[-1]+20),'fixed width required')
        starts.append(t)
    return starts


def evaluate_pairs(root):
    data={}
    for name,(source,case,n) in PAIRS.items():
        p=root/'probes'/name/(name+'-pair')
        f=p.with_suffix('.json')
        require(read(f)==pair_job(root,name),'wrong pair')
        a=read(root/source/'A-if/training.json')
        traces,model,_,graph=observation(p,f)
        require(graph==a['proof']['graph'] and model['baseline']==3 and
                properties(p)['PacketBaseline']=='3' and
                read(p/'usage.json')['start']>=a['released']-10,'probe model')
        x,y=json.loads(properties(p)['PacketEvidence'])['stem_trains']
        require(len(traces)==2 and traces[0].source!=traces[1].source,'identical inputs')
        pred=read(root/case/'prediction.json')['A-if']
        i=12 if name=='A-adjusted' else 4
        expected=[list(map(int,pred[k].split()))[i:i+4] for k in ('row0','row3')]
        require([decode(x),decode(y)]==expected,'unexpected common train')
        equal=(x==y)
        same=traces[0].potential==traces[1].potential
        require(equal==(name=='A-nominal') and (not equal or
                (same and traces[0].output==traces[1].output)),'indistinguishable output')
        data[name]=dict(case=case,source=source,stem_trains=[x,y],equal_potential=same,
                        output=json.loads(properties(p)['PacketResponses']))
    return data
