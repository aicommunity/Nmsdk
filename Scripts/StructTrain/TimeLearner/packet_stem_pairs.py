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


def check_profile(root):
    import zlib,struct,hashlib
    raw=zlib.decompress((root/'profile/TimeLearner/stem-25pf.qz').read_bytes()[4:])
    require(hashlib.sha256(raw).hexdigest()=='7f130453f402fe782ab06ab3a32e45366ec3dbcf92faf3911ef8e555355fb161',
            'wrong receiver')
    t=json.loads(raw)
    nodes={x['path']:x for x in t['graph']['identity']['model']['nodes']}
    rec,=t['bindings']['receivers']
    require(len(rec['paths'])==4,'paths')
    for path in rec['paths']:
        key='$.%s.%s.ExcSynapse1'%(rec['receiver'],path['membrane'])
        node=nodes[key]
        p=node['parameters']
        duration,=struct.unpack('>d',bytes.fromhex(p['TypicalPulseDuration']['data']['value']))
        require(p['UsePulseSignal']['data']['value'] is True and
                duration==.001 and int(node['frequency_hz'])==20000,'edge-triggered synapses')


def decode(train):
    # The measured level is the stem output, BEFORE the synaptic timer.
    # Require complete binary pulses and compare the actual trailing edges
    # with the separate stem calculation. Only rises drive NPulseSynapse.
    require(len(train)==8,'four pulses')
    starts=[]
    previous=-1
    for i in range(0,8,2):
        t,value=train[i]
        end,off=train[i+1]
        require(value==1 and off==0 and previous<t<end<30001,'invalid transitions')
        previous=end
        starts.append(t)
    return starts


def evaluate_pairs(root):
    check_profile(root)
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
        if name!='A-adjusted':
            require([[v[0] for v in train[1::2]] for train in (x,y)]==
                    [list(map(int,pred[k].split()))[8:12] for k in ('row0','row3')],'trailing edges')
        equal=(decode(x)==decode(y))
        same=traces[0].potential==traces[1].potential
        require(equal==(name=='A-nominal') and (not equal or
                (same and traces[0].output==traces[1].output)),'indistinguishable output')
        data[name]=dict(case=case,source=source,stem_trains=[x,y],equal_starts=equal,equal_potential=same,
                        output=json.loads(properties(p)['PacketResponses']))
    return data
