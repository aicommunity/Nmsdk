"""Teaching fragments and a separate reconstruction of the native history rule."""
import math
from TimeLearner.common_temporal_comparison import require
from TimeLearner.limits.protocol import YES, NO


def history_panel(rows):
    # The teacher uses only already labelled training examples. Prefixes
    # precede the packet and are disjoint between learning and calibration.
    classes={label:[r['ticks'] for r in rows if r['role']=='train' and r['label']==label]
             for label in (YES,NO)}
    result=[]
    for i,prefix in enumerate(([300],[81,260],[46,184,239],[278],[77,256],[93,156,214])):
        for label in (YES,NO):
            group=classes[label]
            sample=group[0 if label==YES and i%3!=2 else (1+i%3)%len(group)]
            result.append(dict(ticks=list(prefix)+[x+400 for x in sample],label=label,
                               role='train' if i<3 else 'calibration'))
    require(len({tuple(r['ticks']) for r in result})==len(result),'duplicate history')
    return result


def point(lo,hi,rows,penalty,calibration):
    group=[r for r in rows if r['calibration']==calibration]
    levels={lo,hi}
    for r in group:
        for x in ('early','late','tail'):
            if lo<r[x]<hi:
                levels.add(r[x])
    best=(-100000,-1,0)
    if lo<hi:
        levels=sorted(levels)
        for a,b in zip(levels,levels[1:]):
            theta=(a+b)*.5
            if not a<theta<=b:
                continue
            cost=0
            for r in group:
                early,late,tail=[r[k]>=theta for k in ('early','late','tail')]
                if r['accept']:
                    cost+=int(early or not late)+penalty*int(early or (not late and tail))
                else:
                    cost+=penalty*int(early or late or tail)
            q=(-cost,(b-a)/(a+b),theta)
            if q[:2]>best[:2]:
                best=q
    return best


def history_requests(q,method,ext,epochs,rows,bounds):
    keys=[]
    axon=method=='A'
    for e in epochs:
        r=e['fragments']
        require(len(r)==len(ext['fragments']) and all(
            t['ticks']==s['source'] and (t['label']==YES)==s['accept']
            and (t['role']=='calibration')==s['calibration']
            and all(math.isfinite(s[k]) and 0<=s[k]<.99 for k in ('early','late','tail'))
            for t,s in zip(ext['fragments'],r)),'invalid fragment observation')
        b=bounds(rows,e['observations'])
        keys.append(point(b['low'],b['high'],r,ext['penalty'],False)[:2])
    expected=[q]
    if ext['mode']!='threshold':
        for step in (-1,1):
            t=dict(q)
            if axon:
                u=list(t['unit_links'])
                u[1]+=step
                if not u[0]>u[1]>u[2]:
                    continue
                t['unit_links']=u
            else:
                t['site']+=step
                if not 1<t['site']<t['length']:
                    continue
            expected.append(t)
    if ext['mode']=='historyRC':
        n=len(expected)
        require(len(keys)==n+3,'missing history proposals')
        origin=expected[max(range(n),key=lambda j:keys[j])]
        size=4 if axon or 'tip' in origin else 3
        dc=1 if keys[n+1]>keys[n] else -1
        for direction in (-1,1,dc):
            expected.append(dict(origin,receiver_scales=[1+.01*direction]*size))
        expected[-1]['synapse_ohms' if axon else 'contact_ohms']=[86e6*.99]*size
    return expected,max(range(len(keys)),key=lambda i:keys[i])
