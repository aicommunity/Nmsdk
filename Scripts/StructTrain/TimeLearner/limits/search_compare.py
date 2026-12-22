"""Prespecified H contrasts. Keep the two backgrounds and both labels within the same target."""
from collections import Counter,defaultdict
import json
import math
from statistics import median
from TimeLearner.limits.cycle_compare import exact,average,paired,bounds
from TimeLearner.limits.series_compare import wilson,adjust
from TimeLearner.limits.search_fit import require


def tail_lower(k,n,tail):
    if not k:
        return 0.
    lo,hi=0.,1.
    for _ in range(60):
        p=(lo+hi)/2
        q=sum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))
        if q<tail:
            lo=p
        else:
            hi=p
    return lo


def paired_limits(w,l,n):
    # Simultaneous marginal exact intervals for the two discordant cells.
    # This sensitivity interval stays informative even with no discordance.
    lower=lambda k:tail_lower(k,n,.05/4)
    upper=lambda k:1-lower(n-k)
    return max(-1,lower(w)-upper(l)),min(1,upper(w)-lower(l))


def complexity(r):
    if not r['admitted']:
        return
    q=json.loads(r['request'])
    r.update(teacher_queries=0,contacts=4,rc_controls=2 if r['variant']=='h_fixed' else 0,
             output_thresholds=1,adaptive_stem=int(r['variant']=='h_stem'),
             additional_threshold_rule=int(r['variant']=='h_groups'))
    if r['method']=='A':
        r.update(links=sum(q['unit_links'])+4*40,geometry=tuple(q['unit_links']),turn_on=q['turn_on'],
                 gain=q['gain'],unit='relay',fixed_tail=160,receiving_sections=4)
    else:
        count=3+q.get('middle_contacts',2)
        r.update(links=q['tip'],geometry=(q['tip'],q['length'],q['site'],count),unit='cable',
                 contacts=count,receiving_sections=q['tip'])
    r['adjusted_R']=int(any(v!=86e6 for v in q.get('contact_ohms',q.get('synapse_ohms',[]))))
    r['adjusted_C']=int(any(v!=1 for v in q.get('receiver_scales',[])))


def summary(key,rows):
    valid=[r for r in rows if r['admitted']]
    n=len(rows)
    solved=sum(r['solved'] for r in rows)
    d=dict(group=key,assigned=n,ready=len(valid),solved=solved,rate=solved/n,
           states=json.dumps(Counter(r['state'] for r in rows),sort_keys=True),
           cpu_spent=math.fsum(r.get('cpu',0.) for r in rows))
    d['lo'],d['hi']=wilson(solved,n)
    d['ready_lo'],d['ready_hi']=wilson(len(valid),n)
    if valid:
        for field in ('repeat','miss','pos_error','n_positive','n_negative','fp','false_near','false_remote',
                      'early_trials','late_trials','repeated_trials','adjusted_R','adjusted_C','one_tick_fp'):
            if field in valid[0]:
                d[field]=sum(r[field] for r in valid)
        for field in ('total_cpu','total_wall','total_physical','total_search','links',
                      'safety_ppm','train_margin_ppm','offset','repeat_delay','median_delay'):
            v=[r[field] for r in valid if r.get(field) not in (None,'')]
            if v:
                d['median_'+field]=median(v)
    return d


def difference(data,index,comparison,primary):
    a,x,b,y=comparison
    rows=[(v,index[t,b,y]) for (t,c,z),v in sorted(index.items()) if (c,z)==(a,x)]
    n=len(rows)
    require(n and (not primary or n==16),'incomplete comparison')
    ident=dict(left=a+'-'+x,right=b+'-'+y)
    all_rows=[]
    both=[]
    for u,v in rows:
        rec=dict(**ident,task=u['task'],stratum=u['stratum'],a=u['state'],b=v['state'],
                 solved=u['solved']-v['solved'],ready=u['admitted']-v['admitted'])
        all_rows.append(rec)
        if u['admitted'] and v['admitted']:
            require(u['panel_id']==v['panel_id'],'different matched panels')
            fields=['fp_rate','fp','safety_ppm','total_cpu','total_physical']
            if u['n_positive']:
                fields+=['fn_rate','pos_error_rate','miss']
            rec.update({k:u[k]-v[k] for k in fields})
            rec.update(same_graph=int(u['graph']==v['graph']),same_geometry=int(u['geometry']==v['geometry']))
            if x in ('h_fixed','h_groups') and a==b and y=='h_base':
                require(rec['same_geometry'],'unplanned structure change')
            both.append(rec)
        data['pairs'].append(rec)
    win=sum(r['solved']==1 for r in all_rows)
    loss=sum(r['solved']==-1 for r in all_rows)
    out=dict(**ident,primary=int(primary),assigned=n,win=win,loss=loss,both=len(both),
             short=sum(r['stratum']=='short' for r in both),
             improved_margin=sum(r['safety_ppm']>0 for r in both),
             worse_margin=sum(r['safety_ppm']<0 for r in both),
             same_graph=sum(r['same_graph'] for r in both),
             same_geometry=sum(r['same_geometry'] for r in both),
             **paired(all_rows,['solved','ready']))
    out['risk_lo'],out['risk_hi']=paired_limits(win,loss,n)
    if primary:
        out['p']=exact(win,loss)
    if both:
        out.update(paired(both,fields))
    for k in ['fp_rate']+(['fn_rate'] if a[1]=='T' else []):
        out[k+'_worst_lo'],out[k+'_worst_hi']=bounds(rows,k,n)
    data['effects'].append(out)


def streams(data,groups):
    records={(r['source'],r['trial'],r['policy']):r for r in data['streams']}
    require(len(records)==len(data['streams']),'duplicate flow')
    for key,models in groups.items():
        if key[:3] not in ('DT3','AT3'):
            continue
        for policy in ('embedded','whole'):
            for limit in (.1,.5):
                eligible=[(m['source'],trial,policy) for m in models for trial in ('flow','flow2')
                          if int(m['task'][1:])<=(4 if trial=='flow' else 2)]
                subset=[records[k] for k in eligible if k in records]
                ok=[r for r in subset if r['per_s']<=limit]
                d=dict(group=key,policy=policy,limit=limit,planned=len(eligible),measured=len(subset),
                       seconds=sum(r['seconds'] for r in subset),within=len(ok),
                       acceptable=sum(r['hit']>=.8*r['actual'] for r in ok))
                require(d['planned']==6,'stream plan')
                if subset:
                    for k in ['actual','hit','miss','extra','repeat','retained','retained_hit',
                              'accidental','ambiguous','on_grey']:
                        d[k]=sum(r[k] for r in subset)
                    d['per_s']=d['extra']/d['seconds']
                    d['miss_rate']=d['miss']/d['actual']
                    d['peak_per_s']=max(r['per_s'] for r in subset)
                    d['max_delay_ms']=max((r['max_ms'] for r in subset if r['max_ms']!=''),default='')
                data['flow_limits'].append(d)
    for effect in data['effects']:
        if not effect['primary']:
            continue
        for policy in ('embedded','whole'):
            for limit in (.1,.5):
                x,y=effect['left'],effect['right']
                within=0
                measured=0
                total=0
                changes=defaultdict(list)
                for i in range(1,5):
                    t=f'H{i:02}'
                    for trial in ['flow']+(['flow2'] if i<=2 else []):
                        total+=1
                        a,b=(records.get((t+method,trial,policy)) for method in (x,y))
                        if not (a and b):
                            continue
                        require(a['valid']==b['valid'] and a['design']==b['design'],'input mismatch')
                        measured+=1
                        if max(a['per_s'],b['per_s'])>limit:
                            continue
                        within+=1
                        delta=(a['miss']-b['miss'])/a['actual']
                        changes[t].append(delta)
                        data['flow_pairs'].append(dict(left=x,right=y,task=t,trial=trial,policy=policy,
                            limit=limit,miss_rate=delta,per_s=a['per_s']-b['per_s'],
                            repeat=a['repeat']-b['repeat']))
                data['flow_effects'].append(dict(left=x,right=y,policy=policy,limit=limit,total=total,
                    measured=measured,excluded=total-within,within=within,targets=len(changes),
                    miss_rate=average([average(v) for v in changes.values()])))


def analyze(data,plan):
    groups=defaultdict(list)
    index={}
    for r in data['assignments']:
        complexity(r)
        groups[r['arm']+'-'+r['variant']].append(r)
        index[r['task'],r['arm'],r['variant']]=r
    require(len(index)==len(data['assignments']),'repeated assignment')
    for key,rows in sorted(groups.items()):
        data['groups'].append(summary(key,rows))
        for st in ('short','long'):
            data['strata'].append(dict(summary(key,[x for x in rows if x['stratum']==st]),stratum=st))
    require(len(plan['primary'])==5,'wrong primary family')
    for c in plan['primary']:
        difference(data,index,c,True)
    adjust(data['effects'])
    for c in [('DT3','h_pair','DT3','h_fixed'),('AT3','h_groups','AT3','h_fixed'),
              ('DT3','h_fixed','AT3','h_fixed'),('DT3','h_pair','AT3','h_groups'),
              ('DT2','h_base','AT2','h_base'),('DT2','h_fixed','AT2','h_fixed'),
              ('DT2','h_base','DT3','h_base'),('AT2','h_base','AT3','h_base'),
              ('DE3','h_base','AE3','h_base'),('AE3','h_stem','AE3','h_base'),
              ('AE3','h_stem','AE3','h_fixed'),('DE3','h_fixed','AE3','h_fixed')]:
        difference(data,index,c,False)
    streams(data,groups)
    for row in data['streams']:
        if row['actual']:
            row['miss_rate']=row['miss']/row['actual']
    by_case=defaultdict(list)
    for row in data['events']:
        if row['kind']=='hit':
            by_case[row['case'],row['trial'],row['policy']].append(row['delay_ms'])
    for row in data['streams']:
        latency=sorted(by_case[row['source'],row['trial'],row['policy']])
        require(len(latency)==row['hit'],'missing delays')
        if latency:
            row.update(p10_ms=latency[math.ceil(.1*len(latency))-1],
                       p90_ms=latency[math.ceil(.9*len(latency))-1])
    per_case=defaultdict(dict)
    for p in data['presentations']:
        per_case[p['source']][p['case']]=p
    for r in data['assignments']:
        origin=index[r['task'],r['arm'],'h_base']
        if not (origin['admitted'] and r['admitted']):
            continue
        x,y=(per_case[q['source']] for q in (r,origin))
        require(x.keys()==y.keys(),'panel rows')
        for k in x:
            require(all(x[k][v]==y[k][v] for v in ['t2','t3','label']),'different examples')
        r['corrected']=sum(x[k]['correct']>y[k]['correct'] for k in x)
        r['introduced']=sum(x[k]['correct']<y[k]['correct'] for k in x)
        r['changed_timing']=sum(x[k]['events']!=y[k]['events'] for k in x)
        r['delta_safety_ppm']=r['safety_ppm']-origin['safety_ppm']
