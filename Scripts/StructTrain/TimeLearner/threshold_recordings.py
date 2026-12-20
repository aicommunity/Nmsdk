"""Cross-check the lower threshold against native voltages up to the first spike."""
from pathlib import Path
import json
import sys
from .compare_c16 import windows
from .packet_project_reader import ROW
from .packet_family_study import require, read, sha, digest


def measure(folder,key,claim):
    base=folder/key
    fit=read(base/'training.json')
    result=read(base/'result.json')
    model=json.loads(fit['model'])
    require(result['admission']==digest(fit['proof']),'admission')
    train=windows(base/(key+'-train'))
    positive=list(ROW.iter_unpack(next(train)))
    early=max(t[3] for t in positive[:520])
    response=max(t[3] for t in positive[520:])
    calibration=max(max(t[3] for t in ROW.iter_unpack(next(train))) for _ in range(16))
    lower=max(early,calibration)
    reduced=(lower+response)/2
    require(response==claim['target_peak'] and lower==claim['calibration_max']
            and reduced==claim['without_training'],'wrong alternative threshold')
    rows=result['classified']
    n=0
    additions=[]
    advances=[]
    for phase in ('part0','part1','part2'):
        run=base/(key+'-'+phase)
        inputs=read(run.with_suffix('.json'))
        require(sha(run.with_suffix('.json'))==read(run/'usage.json')['task']
                and inputs['model']==fit['model'],'changed model')
        for stim,w in zip(inputs['inputs'],windows(run),strict=True):
            z=rows[n]
            n+=1
            require(stim==z['ticks'],'order')
            old=(z['spikes'] or [-1])[0]
            series=list(ROW.iter_unpack(w))
            require(all(t[4]==claim['level']==model['threshold'] for t in series),'threshold')
            first=next((k for k,t in enumerate(series) if t[3]>=t[4]),-1)
            require(first==old,'recorded crossing')
            earlier=next((k for k,t in enumerate(series) if t[3]>=reduced),-1)
            if old>=0:require(0<=earlier<=old,'onset')
            if z['kind']=='target':
                require(old>=520 and earlier>=520,'target')
                advances.append(old-earlier)
            elif old<0 and earlier>=0:
                additions.append(dict(ticks=stim,phase=phase,index=(n-1)%11,
                                 tick=earlier,peak=max(t[3] for t in series),kind=z['kind']))
    require(n==33 and advances==[claim['earlier_by']] and
            [x['ticks'] for x in additions]==claim['additional'],'counterfactual mismatch')
    return dict(additions=additions,earlier=advances[0],calibration=calibration,early=early,late=response)


def check(root,claims):
    return {k:measure(root/'S25'/task if task=='S25-N' else root/task,m,v)
            for k,v in read(claims).items() for task,m in [k.split()]}


if __name__=='__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False,indent=2))
