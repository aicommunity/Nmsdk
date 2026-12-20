"""D320: fixed two-sample cue with a one-tick registration uncertainty. No retraining."""
from pathlib import Path
import math
import json
import sys
from .packet_family_study import require, observation, read, sha


def run(root):
    manifest=read(root/'manifest.json')
    for f,h in manifest.items():
        if f.startswith(('projects/D-part','projects/D-cold','reader/D-model','reader/D-result')):
            require(sha(root/f)==h,'changed trace '+f)
    fit=read(root/'reader/D-model.json')['prefix']
    prior=read(root/'reader/D-result.json')['prefix']
    require(fit['ticks']==[490,510] and fit['radius']>0,'prefix disabled')
    records=[]
    for part in ('part0','part1','part2','cold'):
        src=root/'projects'/('D-'+part)
        rows,_,_,_=observation(src,src.with_suffix('.json'))
        if part=='cold':
            one,=rows
            require(one.potential==records[prior['target_slot']].potential,'different target')
        else:records.extend(rows)
    require(len(records)==33 and all(u.slot==i for i,u in enumerate(records)),'length')
    slot=prior['target_slot']
    def onset(u):
        a=[i for i in range(1,490) if u.source[i]>0 and u.source[i-1]==0]
        require(len(a)==3 and a[0]==20,'source')
        return a
    first=onset(records[slot])
    exact=[i for i,r in enumerate(records) if onset(r)==first]
    output=dict(three_input_onsets=first,exact_matches=exact,target_slot=slot)
    for lag in (-1,0,1):
        narrow=[]
        window=[]
        # Decision issued on source tick 511. Only voltage data already
        # available then are used. Relative shift acts on voltage, not time.
        for u in records:
            def dist(i):
                return math.hypot(u.potential[490+i+lag]-fit['v1'],
                                  u.potential[510+i+lag]-fit['v2'])/fit['radius']
            narrow.append(dist(0))
            window.append(min(dist(i) for i in (-1,0,1)))
        def metrics(z):
            return dict(target=z[slot],nearest=min(x for i,x in enumerate(z) if i!=slot),
                        matched=[i for i,x in enumerate(z) if x<1])
        output[lag]=dict(fixed=metrics(narrow),window=metrics(window))
    output['window_eligible']=all(output[i]['window']['matched']==[slot] for i in (-1,0,1))
    output['decision_tick']=511
    output['lead_ms']=.45
    return output


if __name__=='__main__':
    print(json.dumps({task:run(Path(sys.argv[1])/task) for task in ('C11','C12')},
                     allow_nan=False,indent=2))
