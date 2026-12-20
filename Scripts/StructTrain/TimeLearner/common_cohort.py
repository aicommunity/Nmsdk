"""D370/A300. Compare the six methods on first assignments only.
An assignment has one trained target. Count a negative once per method.
Do not replace a failed fit by a false response, a successful run or another build.
"""
import json
import sys
from pathlib import Path
from statistics import median
from .compare_packet_restricted import table
from .common_temporal_allocation import contrast_group
from .common_temporal_comparison import packet
from .first_attempts import BASE, NAMES
from .packet_family_study import require, read, sha, digest
from .whole_cost import fields

PAIRS=[('D-S','D-RC'),('D-S','D-full'),('D-RC','D-full'),
       ('A-S','A-RC'),('A-S','A-full'),('A-RC','A-full'),
       ('D-S','A-S'),('D-RC','A-RC'),('D-full','A-full'),('D-S','A-full')]
CATEGORIES=['second','third','both','other']


def compare_pairs(left,right):
    scope=list(left)
    require(scope==list(right),'different assignments')
    both=[t for t in scope if left[t]['admit'] and right[t]['admit']]
    x=dict(assigned=len(scope),same_panel=both,
           left_only=[t for t in scope if left[t]['admit'] and not right[t]['admit']],
           right_only=[t for t in scope if right[t]['admit'] and not left[t]['admit']],
           neither=[t for t in scope if not left[t]['admit'] and not right[t]['admit']])
    if not both:return dict(x,decisions=None)
    d=[]
    for t in both:
        a,b=left[t],right[t]
        require(list(a['errors'])==list(b['errors']),'different order')
        d.extend((v,b['errors'][k]) for k,v in a['errors'].items())
    return dict(x,decisions=dict(negatives=len(d),left_false_only=sum(a and not b for a,b in d),
                   right_false_only=sum(b and not a for a,b in d),both_false=sum(a and b for a,b in d),
                   target_disagreement=sum(left[t]['hit']!=right[t]['hit'] for t in both),
                   latency_change_ms={t:(right[t]['onset']-left[t]['onset'])/20 for t in both
                                      if left[t]['hit'] and right[t]['hit']},
                   cycle_change_us={t:right[t]['cpu_us']-left[t]['cpu_us'] for t in both}))


def study(root,tmp):
    fixed=read(root/'C26/development/fixed.json')
    tasks=NAMES[:NAMES.index('C26')+1]
    require(set(fixed)==set(tasks),'cohort')
    cohort={m:{} for m in BASE}
    builds=set()
    for task in tasks:
        folder=root/('S25/S25-N' if task=='S25-N' else task)
        exp=read(folder/'experiment.json')
        builds.add(exp['binary'])
        for m in BASE:
            f=folder/m
            fit=read(f/'training.json')
            require(sha(f/'training.json')==fixed[task][m]['fit'],'fit')
            q=dict(admit=not fit['error'],windows=fit['windows'],cpu_us=round(fit['cpu']*1e6))
            cohort[m][task]=q
            if fit['error']:
                require(not (f/'result.json').exists(),'refusal exposed')
                continue
            r=read(f/'result.json')
            require(r['protocol']==exp['design'] and r['complete'] and r['cold_equal'] and
                    r['admission']==digest(fit['proof']),'incomplete')
            train=read(f/(m+'-train.json'))
            t=packet(tuple(train['target']))
            costs=[round(c['cpu']*1e6) for c in r['costs']]
            require(len(costs)==4,'extra measurements included')
            q['cpu_us']+=sum(costs)
            model=json.loads(fit['model'])
            q['non_nominal']=fields(m,model)['non_nominal']
            errors={}
            by={group:[] for group in CATEGORIES}
            target=[]
            for row in r['classified']:
                x=tuple(row['ticks'])
                kind=contrast_group(t,packet(x))
                if kind=='target':target.append(row['spikes'])
                else:
                    flag=bool(row['spikes'])
                    errors[x]=flag
                    by[kind].append(flag)
            require([len(by[k]) for k in CATEGORIES]==[4,4,8,16] and len(errors)==32 and
                    len(target)==1 and sum(errors.values())==r['false_positives'],'primary panel')
            single=len(target[0])==1 and target[0][0]>=520
            q.update(hit=single,onset=target[0][0] if single else None,
                     errors=errors,by={k:sum(v) for k,v in by.items()})
    result={}
    for m,rows in cohort.items():
        valid=[x for x in rows.values() if x['admit']]
        hits=[q for q in valid if q['hit']]
        successes=[q for q in hits if not any(q['errors'].values())]
        total=sum(q['cpu_us'] for q in rows.values())
        result[m]=dict(assigned=len(rows),construction=sum(q['windows']==0 for q in rows.values()),
            rejected_pair=sum(q['windows']==2 for q in rows.values()),admitted=len(valid),
            changed=sum(q['non_nominal']>0 for q in valid),target_once=len(hits),
            negatives=len(valid)*32,false=sum(sum(q['errors'].values()) for q in valid),
            exact=len(successes),median_ms=median((q['onset']-520)/20 for q in hits) if hits else None,
            cpu_all=total/1e6,cpu_per_exact=round(total/len(successes)/1e6,6) if successes else None,
            **{k:sum(q['by'][k] for q in valid) for k in CATEGORIES})
    columns=list(result['D-S'])
    table([[m,*[q[k] for k in columns]] for m,q in result.items()],
          tmp/'cohort.csv',['method',*columns])
    return dict(methods=result,builds=len(builds),tasks=tasks,
                pairs={a+' vs '+b:compare_pairs(cohort[a],cohort[b]) for a,b in PAIRS})


if __name__=='__main__':
    print(json.dumps(study(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
