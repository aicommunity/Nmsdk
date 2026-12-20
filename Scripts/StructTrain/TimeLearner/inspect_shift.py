"""D344 and A282. Fixed models only. Training shifts and the C21R false response."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sealed, training_controls
from .compare_packet_families import native


def inspect(root,tmp,task,method):
    src=root/task
    _,panel,_=sealed(src)
    q,rows=native(src,method)
    t=list(panel.target.ticks)
    u,v=t.copy(),t.copy()
    u[1]+=1
    v[2]-=1
    z=[t[0],u[1],v[2],t[3]]
    target,=[x for x in rows if x['kind']=='target']
    foil,=[x for x in rows if list(x['ticks'])==z]
    require(list(target['ticks'])==t and set([tuple(u),tuple(v)]).issubset(
            {p.ticks for p in training_controls(t)}),'single shifts')
    r=q['request']
    level=q['model']['threshold']
    if method=='D-split':
        cmd=[tmp/'split_contacts','test']
        fields=read(src/'prediction.json')[method]['position']+' '+str(level)
    else:
        cmd=[tmp/'replay_c18_axon']
        fields=' '.join(map(str,[*r['unit_links'],r['gain'],r['turn_on'],level]))
        require(r['synapse_ohms']==[86000000]*4,'nonuniform')
    # The independent solver takes batches of 33. Use additional observed rows
    # only as crosschecks. No assignment or stored test row is changed.
    history=[target,None,None,foil]+[x for x in rows if list(x['ticks']) not in [t,z]][:29]
    sequence=[t,u,v,z]+[x['ticks'] for x in history[4:]]
    inp=fields+'\n'+''.join(' '.join(map(str,row))+'\n' for row in sequence)
    out=subprocess.check_output(cmd,input=inp,text=True,timeout=240)
    obs=[line.split() for line in out.splitlines()]
    require(len(obs)==33,'batch')
    for row,line in zip(history,obs):
        if row is not None:
            require((row['spikes'] or [-1])[0]==int(line[0]),'native onset')
            if not row['spikes']:require(abs(row['peak']-float(line[1]))<1e-10,'silent peak')
    a,b,c,d=peaks=[float(line[1]) for line in obs[:4]]
    require(abs(a-q['model']['late_max'])<1e-10 and b<level and c<level,'trained shifts')
    return dict(peaks=peaks,onsets=[int(line[0]) for line in obs[:4]],threshold=level,
                target=t,target_minus_joint=a-d,threshold_minus_joint=level-d,
                additive=b+c-a,residual=d-(b+c-a))


def compare(root,tmp):
    result=read(root/'C21R/mixed.json')
    res={k:v for k,v in result.items() if k.startswith('C21')}
    for task in ('C21','C22'):
        for method in ('A-S','A-route','D-split'):
            key=task+'/'+method
            r=inspect(root if method!='D-split' else root/'D341',tmp,task,method)
            if key in res:
                require(res[key]['onsets']==r['onsets'] and all(abs(x-y)<1e-12
                        for x,y in zip(res[key]['peaks'],r['peaks'])),'A277 reproduction')
            res[key]=r
    return res


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
