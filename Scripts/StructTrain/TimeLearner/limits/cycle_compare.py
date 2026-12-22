"""Prespecified G contrasts. The paired sampling unit is the target, never a trace or a grid cell."""
from collections import Counter
import json
import math
import random
from statistics import median
from TimeLearner.limits.cycle_allocate import METHODS,variants,require

SEED=22122026
B=10000


def wilson(x,n):
    z=1.959963984540054
    p=x/n
    w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    c=(p+z*z/(2*n))/(1+z*z/n)
    return max(0.,c-w),min(1.,c+w)


def exact(win,loss):
    n=win+loss
    return min(1.,2*sum(math.comb(n,i) for i in range(min(win,loss)+1))/2**n)


def average(values):
    return math.fsum(values)/len(values) if values else None


def interval(seq,p):
    x=p*(len(seq)-1)
    i=int(x)
    return seq[i]+(x-i)*(seq[i+1]-seq[i])


def paired(rows,fields):
    # The same draws apply to all outcomes of each retained target.
    out={}
    if not rows:
        return out
    n=len(rows)
    require(len({x['task'] for x in rows})==n,'non-independent units')
    strata=[[i for i,x in enumerate(rows) if x['stratum']==s] for s in ('short','long')]
    for key in fields:
        out[key]=average([x[key] for x in rows])
    if n<8:
        return out
    rng=random.Random(SEED)
    values={k:[x[k] for x in rows] for k in fields}
    samples={k:[] for k in fields}
    for _ in range(B):
        sample=[rng.choice(g) for g in strata for _ in g]
        for k,x in values.items():
            samples[k].append(math.fsum(x[i] for i in sample)/n)
    for k in fields:
        y=sorted(samples[k])
        out[k+'_lo'],out[k+'_hi']=interval(y,.025),interval(y,.975)
    return out


def bounds(rows,key,n):
    # For missing members allow any error rate in [0,1] independently.
    lo=hi=0.
    for left,right in rows:
        a,b=left.get(key),right.get(key)
        lo+=(0 if a is None else a)-(1 if b is None else b)
        hi+=(1 if a is None else a)-(0 if b is None else b)
    return lo/n,hi/n


def contrast(data,index,flows,arm,left,right,primary=False):
    pairs=[(row,index[t,right]) for (t,v),row in sorted(index.items()) if v==left]
    n=len(pairs)
    agree=[]
    overall=[]
    byflow={'whole':[],'embedded':[]}
    ident=dict(arm=arm,left=left,right=right)
    for a,b in pairs:
        require(a['task']==b['task'],'pair')
        d=dict(**ident,task=a['task'],stratum=a['stratum'],a=a['state'],b=b['state'],
               solved=a['solved']-b['solved'],ready=a['controlled']-b['controlled'])
        overall.append(d)
        if a['controlled'] and b['controlled']:
            keys=['fp_rate','map_fn_rate','map_fp_rate','margin_ppm','train_margin_ppm','miss','fp',
                  'false','grid_miss','grid_solved','total_physical','total_cpu']
            if a['n_positive']:
                keys+=['fn_rate','pos_error_rate']
            d.update({k:a[k]-b[k] for k in keys})
            d.update(same_graph=int(a['graph']==b['graph']),same_training=int(a['signal']==b['signal']))
            agree.append(d)
            for policy in byflow:
                if (a['source'],policy) in flows:
                    u,v=(flows[r['source'],policy] for r in (a,b))
                    require(u['design']==v['design'] and u['actual']==v['actual'] and u['actual']>0,
                            'different stream')
                    change=dict(**ident,task=a['task'],stratum=a['stratum'],policy=policy,
                                miss_rate=(u['miss']-v['miss'])/u['actual'],per_s=u['per_s']-v['per_s'],
                                repeat=u['repeat']-v['repeat'])
                    byflow[policy].append(change)
                    data['stream_pairs'].append(change)
        data['pairs'].append(d)
    win=sum(x['solved']==1 for x in overall)
    loss=sum(x['solved']==-1 for x in overall)
    ans=dict(**ident,primary=int(primary),assigned=n,win=win,loss=loss,both=len(agree),
             gained=sum(x['ready']==1 for x in overall),lost=sum(x['ready']==-1 for x in overall),
             same=sum(x['same_graph'] for x in agree),short=sum(x['stratum']=='short' for x in agree),
             **paired(overall,['solved','ready']))
    if primary:
        require(n==16,'primary size')
        ans['p']=exact(win,loss)
    if agree:
        ans.update(paired(agree,keys))
    for k in ['fp_rate','map_fn_rate','map_fp_rate']+(['fn_rate'] if 'T' in arm else []):
        ans[k+'_worst_lo'],ans[k+'_worst_hi']=bounds(pairs,k,n)
    data['effects'].append(ans)
    for policy,subset in byflow.items():
        if subset:
            data['flow_effects'].append(dict(**ident,policy=policy,n=len(subset),short=sum(
                x['stratum']=='short' for x in subset),**paired(subset,['miss_rate','per_s','repeat'])))


def describe(data,arm,variant,rows):
    n=len(rows)
    ok=[x for x in rows if x['controlled']]
    require(len(ok)==sum(x['admitted'] for x in rows),'missing measurement')
    solved=sum(x['solved'] for x in ok)
    lo,hi=wilson(solved,n)
    s=dict(arm=arm,variant=variant,assigned=n,admitted=len(ok),solved=solved,proportion=solved/n,
           low=lo,high=hi,grid_solved=sum(x['grid_solved'] for x in ok),
           panel_only=sum(x['solved'] and not x['grid_solved'] for x in ok),
           cpu_spent=math.fsum(x.get('cpu',0) or 0 for x in rows),states=dict(sorted(Counter(
                   x['state'] for x in rows).items())))
    if ok:
        for k in ('n_positive','n_negative','miss','fp','false_near','false_remote','pos_error',
                  'early_trials','repeated_trials','grid_miss','false','positive','negative'):
            s[k]=sum(x[k] for x in ok)
        for k in ('total_cpu','total_physical','train_margin_ppm','margin_ppm'):
            s['median_'+k]=median(x[k] for x in ok)
        for k in ['map_fp_rate','map_fn_rate','fp_rate']+(['fn_rate'] if 'T' in arm else []):
            s[k]=average([x[k] for x in ok])
    data['outcomes'].append(s)


def streams(data,flows):
    for arm in ('DT3','AT3'):
        for policy in ('whole','embedded'):
            for v in variants(arm):
                rows=[r for (k,p),r in flows.items() if p==policy and k[3:6]==arm and k[7:]==v]
                if not rows:
                    continue
                sums={k:sum(r[k] for r in rows) for k in ('seconds','actual','hit','miss','extra','accidental',
                       'repeat','retained','retained_hit','extra_on_grey','extra_outside_grey','ambiguous')}
                data['flow_summary'].append(dict(arm=arm,policy=policy,variant=v,admitted=len(rows),
                    eligible=8,**sums,recall=sums['hit']/sums['actual'],per_s=sums['extra']/sums['seconds'],
                    median_delay=median(r['median_ms'] for r in rows if r['median_ms']!='')
                    if any(r['median_ms']!='' for r in rows) else None,
                    within01=sum(r['within01'] for r in rows),within05=sum(r['within05'] for r in rows),
                    pass01=sum(r['pass01'] for r in rows),pass05=sum(r['pass05'] for r in rows)))
            for task in sorted({k[:3] for k,p in flows if k[3:6]==arm}):
                candidates=[r for (k,p),r in flows.items() if p==policy and k[:6]==task+arm]
                require(len({x['design'] for x in candidates})==1,'stream mismatch')
                for r in candidates:
                    r['dominated']=int(any(
                        x['miss']<=r['miss'] and x['extra']<=r['extra'] and
                        (x['miss'],x['extra'])!=(r['miss'],r['extra']) for x in candidates))
                for limit in (.1,.5):
                    feasible=[x for x in candidates if x['per_s']<=limit]
                    highest=max((x['recall'] for x in feasible),default=None)
                    data['stream_limits'].append(dict(task=task,arm=arm,policy=policy,limit=limit,
                        candidates=len(candidates),feasible=len(feasible),best=highest,
                        variants=' '.join(x['source'][7:] for x in feasible if x['recall']==highest)))


def adaptation(data):
    # Count changes in the selected circuit, separately from available
    # degrees of freedom and the cost of the search that led to it.
    schemes={}
    for row in data['attempts']:
        if not row['controlled']:
            continue
        a=row['arm']
        v=row['variant']
        k=row['source']
        q=json.loads(row['request'])
        if a.startswith('A'):
            addresses=q['unit_links']
            ohms=q['synapse_ohms']
        else:
            addresses=[1,q['site'],q['length']]
            if 'tip' in q:
                addresses.append(q['tip'])
            ohms=q.get('contact_ohms',[86e6]*len(addresses))
        scales=q.get('receiver_scales',[1.]*len(addresses))
        schemes[k]=(addresses,ohms,scales)
    for row in data['attempts']:
        k=row['source']
        if k not in schemes:
            continue
        v=row['variant']
        left,r,c=schemes[k]
        other=k.split('-')[0]+'-base' if v!='previous' else k
        right,u,w=schemes[other]
        require(len(left)==len(right) and len(r)==len(u)==len(c)==len(w),'continuation geometry')
        moves=sum(x!=y for x,y in zip(left,right))
        nr=sum(x!=y for x,y in zip(r,u))
        nc=sum(x!=y for x,y in zip(c,w))
        adjustable=v in ('fixed','joint')
        require((adjustable or nr==nc==0) and (v!='fixed' or not moves),'scope')
        point=dict(source=k,arm=row['arm'],variant=v,relative_to=other,
                   geometry=left,ohms=r,capacity_scales=c,free_factors=2*int(adjustable),
                   selected_factors=int(bool(nr))+int(bool(nc)),changed_R=nr,changed_C=nc,
                   changed_positions=moves,changed_any=int(bool(nr or nc or moves)),
                   theta=row['theta'],training=row['train_margin_ppm'],grid=row['margin_ppm'],
                   additional_presentations=row['physical'] if v not in ('base','previous') else 0,
                   total_presentations=row['total_physical'],cpu=row['total_cpu'])
        data['adaptation'].append(point)
    for outcome in data['outcomes']:
        decisions=[p for p in data['adaptation'] if p['arm']==outcome['arm'] and
                   p['variant']==outcome['variant']]
        for metric in ('changed_R','changed_C','changed_positions','changed_any'):
            outcome[metric]=sum(bool(q[metric]) for q in decisions)


def compare(data):
    index={}
    flows={}
    for x in data['attempts']:
        index.setdefault(x['arm'],{})[x['task'],x['variant']]=x
        if x['controlled']:
            require(x['n_negative']==32 and x['n_positive']==(9 if x['rule']=='T' else 0),'panel size')
            x.update(fp_rate=x['fp']/x['n_negative'],map_fn_rate=x['grid_miss']/x['positive'],
                     map_fp_rate=x['false']/x['negative'])
            if x['n_positive']:
                x.update(fn_rate=x['miss']/x['n_positive'],pos_error_rate=x['pos_error']/x['n_positive'])
            else:
                require(x['negative']==72770 and x['positive']==1,'exact map population')
    for r in data['streams']:
        k=r['source'],r['policy']
        require(k not in flows and r['seconds']==20 and r['actual']>0,'stream duration or labels')
        flows[k]=r
        r['recall']=r['hit']/r['actual']
        for tag,limit in [('01',.1),('05',.5)]:
            r['within'+tag]=int(r['per_s']<=limit)
            r['pass'+tag]=int(r['per_s']<=limit and r['recall']>=.8)
    streams(data,flows)
    for arm,values in sorted(index.items()):
        for v in variants(arm):
            describe(data,arm,v,[x for (_,name),x in values.items() if name==v])
        for a,b in [('fixed','base'),('joint','structure'),('structure','base'),('joint','fixed'),
                    ('joint','base')]+([('base','previous')] if arm.startswith('D') else []):
            primary=arm.endswith('T3') and (a,b) in [('fixed','base'),('joint','structure')]
            contrast(data,values,flows,arm,a,b,primary)
    adaptation(data)
    primary=sorted([x for x in data['effects'] if x['primary']],key=lambda r:r['p'])
    require(len(primary)==4,'family size')
    adjusted=0.
    for i,r in enumerate(primary):
        adjusted=max(adjusted,min(1.,(4-i)*r['p']))
        r['holm']=adjusted
    for setting in ('T3','T2','E2','E3'):
        for v in METHODS:
            joint={(task,arm+v):r for arm in ('A','D') for (task,name),r in index[arm+setting].items()
                   if name==v}
            contrast(data,joint,flows,'D-A '+setting,'D'+v,'A'+v)
