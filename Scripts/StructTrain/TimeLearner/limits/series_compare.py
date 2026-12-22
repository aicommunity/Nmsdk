"""L09. Compare assignments, conditional recognition, and continuous recordings by target."""
import argparse
from collections import Counter,defaultdict
from math import comb,sqrt,log,fsum
from pathlib import Path
import random
from statistics import median,mean
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read,sha,verify,require,ARMS
from TimeLearner.limits.areas import table

LOCK='9d3a965afdd39f2b69780158fff4f34a518d5a1e9c57835707831118f4829bf1'


def wilson(x,n):
    if not n:
        return None,None
    z=1.959963984540054
    c=(x+z*z/2)/(n+z*z)
    r=z*sqrt(x*(1-x/n)+z*z/4)/(n+z*z)
    return max(0,c-r),min(1,c+r)


def exact(plus,minus):
    n=plus+minus
    return min(1.,2*sum(comb(n,k) for k in range(min(plus,minus)+1))/2**n)


def adjust(rows):
    ordered=sorted(rows,key=lambda x:x['p'])
    peak=0.
    for i,r in enumerate(ordered):
        peak=max(peak,min(1,r['p']*(len(rows)-i)))
        r.update(holm=peak)


def interval(delta,unit,seed):
    n=len(delta)
    if not n:
        return {}
    low,high=min(delta),max(delta)
    s=mean(delta)
    result=dict(delta=s,minimum=low,maximum=high)
    if n<8 or low==high:
        if unit is not None:
            e=unit*sqrt(2*log(40)/n)
            result.update(lower=max(-unit,s-e),upper=min(unit,s+e),ci='bounded sensitivity')
        else:
            result.update(ci='cases only')
    else:
        rng=random.Random(seed)
        # sum(float) varies between the Python versions on execution hosts.
        draws=sorted(fsum(rng.choices(delta,k=n))/n for _ in range(10000))
        result.update(lower=draws[249],upper=draws[9750],ci='paired target bootstrap')
    return result


def outcome(records):
    success=[r for r in records if r['admitted']]
    valid=[r for r in records if r['controlled']]
    n=len(records)
    solved=sum(r['solved'] for r in valid)
    data=dict(arm=records[0]['arm'],assigned=n,models=len(success),tested=len(valid),solved=solved,
              gaps=sum(r['state']=='gap' for r in records),
              structural=sum(r['state'].startswith('packet_first') for r in records),
              timeout=sum(r['state']=='timeout' for r in records),
              low95=wilson(solved,n)[0],high95=wilson(solved,n)[1],
              training_cpu=fsum(r['cpu'] for r in records),training_wall_median=median(r['wall'] for r in records),
              peak_rss_kib=max(r['rss_kib'] for r in records),training_windows=sum(r.get('physical',0) for r in records))
    for k in ('repeat','miss','pos_error','n_positive','false_near','false_remote','fp','n_negative',
              'early_trials','late_trials','repeated_trials'):
        data[k]=sum(r[k] for r in valid)
    data.update(cost_per_solved=data['training_cpu']/solved if solved else None,
                repeats_failed=len(valid)-data['repeat'])
    return data


def maps(records):
    return dict(models=len(records),positive=sum(r['positive'] for r in records),
                missing=sum(r['positive']-r['hit'] for r in records),
                negative=sum(r['negative'] for r in records),false=sum(r['false'] for r in records),
                premature=sum(r['premature'] for r in records),
                clean=sum(r['hit']==r['positive'] and r['false']==0 for r in records),
                positive_margin=sum(r['margin_ppm']>0 for r in records),
                median_margin_ppm=median(r['margin_ppm'] for r in records) if records else None)


def flows(records):
    data={k:sum(r[k] for r in records) for k in
          ('seconds','actual','hit','miss','extra','extra_on_grey','extra_outside_grey',
           'ambiguous','repeat','accidental','retained','retained_hit','grey')}
    if records:
        data.update(extra_per_sec=data['extra']/data['seconds'],
                    miss_rate=data['miss']/data['actual'] if data['actual'] else None)
    return data


def stream_limits(records,arm,policy):
    # Each resampled observation is an entire recording for one target.
    # In particular the per-target mean differs from the pooled miss rate.
    for label,field,base,limit in [('miss','miss','actual',1),('extra_per_s','extra','seconds',None),
                                   ('outside_per_s','extra_outside_grey','seconds',None)]:
        values=[r[field]/r[base] for r in records if r[base]]
        stats=interval(values,limit,arm+policy+label)
        if stats:
            stats['target_mean']=stats.pop('delta')
            if limit and 'lower' in stats:
                stats['lower']=max(0.,stats['lower'])
        yield dict(arm=arm,policy=policy,metric=label,n=len(values),**stats)


def compare(rows,*,isolated=False):
    attempts={r['source']:r for r in rows['attempts']}
    grid={r['source']:r for r in rows['grid']}
    streams={(r['source'],r['policy']):r for r in rows['streams']}
    ids=sorted({r['task'] for r in attempts.values()})
    result=defaultdict(list)
    for arm in sorted(ARMS):
        cohort=[attempts[i+arm] for i in ids]
        result['summary'].append(outcome(cohort))
        result['maps'].append(dict(arm=arm,**maps([grid[i+arm] for i in ids if i+arm in grid])))
        for policy in (() if isolated else ('embedded','whole')):
            subset=[streams[i+arm,policy] for i in ids if (i+arm,policy) in streams]
            result['flow_summary'].append(dict(arm=arm,policy=policy,**flows(subset)))
            result['flow_intervals'].extend(stream_limits(subset,arm,policy))
    primary=[('A'+k,'D'+k) for k in ('E2','T2','E3','T3')]
    secondary=[(k+'3',k+'2') for k in ('AE','AT','DE','DT')]
    for a,b in primary+secondary:
        paired=[(attempts[i+a],attempts[i+b]) for i in ids]
        both=[(x,y) for x,y in paired if x['controlled'] and y['controlled']]
        d=[x['solved']-y['solved'] for x,y in paired]
        pos,neg=d.count(1),d.count(-1)
        key=dict(left=a,right=b)
        result['primary' if (a,b) in primary else 'within'].append(dict(**key,n=len(d),only_left=pos,
          only_right=neg,both_solved=sum(x['solved']*y['solved'] for x,y in paired),joint=len(both),
          model_left_only=sum(x['admitted'] and not y['admitted'] for x,y in paired),
          model_right_only=sum(y['admitted'] and not x['admitted'] for x,y in paired),
          p=exact(pos,neg),**interval(d,1,a+b+'solved')))
        fields={'negative':(lambda r:r['fp']/r['n_negative'],1),
                'near':(lambda r:r['false_near']/16,1),
                'remote':(lambda r:r['false_remote']/16,1),
                'early':(lambda r:r['early_trials']/(33+r['n_positive']),1),
                'late':(lambda r:r['late_trials']/(33+r['n_positive']),1),
                'repeated':(lambda r:r['repeated_trials']/(33+r['n_positive']),1),
                'repeat_delay_ms':(lambda r:r['repeat_delay'],25),
                'grid_negative':(lambda r:grid[r['source']]['false']/grid[r['source']]['negative'],1),
                'margin_ppm':(lambda r:grid[r['source']]['margin_ppm'],None),
                'training_cpu':(lambda r:r['cpu'],None)}
        if a[1]=='T':
            fields.update(miss=(lambda r:r['miss']/r['n_positive'],1),
                          positive_error=(lambda r:r['pos_error']/r['n_positive'],1),
                          median_delay_ms=(lambda r:r['median_delay'],25))
        for mode in (() if isolated else ('embedded','whole')):
            fields[mode+'_miss']=(lambda r,m=mode:streams[r['source'],m]['miss']/streams[r['source'],m]['actual']
                                   if streams[r['source'],m]['actual'] else None,1)
            fields[mode+'_extra_per_s']=(lambda r,m=mode:streams[r['source'],m]['per_s'],None)
        for label,(fn,unit) in fields.items():
            vals=[(x['task'],fn(x),fn(y)) for x,y in (paired if label=='training_cpu' else both)]
            vals=[v for v in vals if all(type(z) in (float,int) for z in v[1:])]
            for task,u,v in vals:
                result['individual'].append(dict(**key,metric=label,task=task,x=u,y=v,delta=u-v))
            z=[u-v for task,u,v in vals]
            result['paired'].append(dict(**key,metric=label,n=len(z),
                **interval(z,unit,a+b+label)))
    adjust(result['primary'])
    return result


def assemble(root,*,isolated=False):
    require(sha(root/'protocol9/lock.json')==LOCK,'changed registration')
    series=verify(root/'protocol9')
    rows=defaultdict(list)
    for node in (11,12,17):
        expected={s['name']+a:(s,a,h) for s,h in series for a in ARMS if s['nodes'][a]==node}
        records=read(root/f'n{node}/part/results.json' if isolated else root/f'node{node}.json')
        received={}
        for file in sorted(root.glob(f'test-{node}-*.json')):
            tests=read(file)
            require(not set(received).intersection(tests),'duplicate delivery')
            received.update(tests)
        require(len(expected)==len(records['attempts']) and set(expected)==
             {r['source'] for r in records['attempts']},'missing assignment')
        ok=set()
        for r in records['attempts']:
            name=r['source']
            s,a,h=expected[name]
            require(r['arm']==a and r['task']==s['name'] and r['node']==node and
                    [20,r['t2'],r['t3'],520]==s['target'],'unknown assignment')
            if r['admitted']:
                ok.add(name)
                entry=received[name]
                panel=root/'protocol9/sealed'/(name+'.closed')
                require(r['controlled'] and entry['lock']==r['binding'] and sha(panel)==entry['sha']
                        and entry['panel']==read(panel),'panel or freeze mismatch')
        require(set(received)==ok and Counter(r['source'] for r in records['grid'])==Counter(ok)
                and Counter(r['source'] for r in records['presentations'])==
                 Counter({n:33 if n[4]=='E' else 42 for n in ok}),'unverified control')
        require(Counter((r['source'],r['policy']) for r in records.get('streams',[]))==
                (Counter() if isolated else Counter((n,p) for n in ok for p in ('whole','embedded'))),
                'unexpected continuous data')
        for r in records['grid']:
            n=r['source']
            header=read(root/f'n{node}/grid/{n}/summary.json')
            low,high=header['low'],header['high']
            r.update(low=low,high=high,best_margin_ppm=1e6*(high-low)/(high+low),
                     response_failures=r['positive']-r['hit'],
                     strict=int(r['positive']==r['hit'] and r['false']==0))
            r.update(accept_ms=r['accept']/20 if r['accept'] is not None else None,
                     reject_ms=r['reject']/20 if r['reject'] is not None else None)
        for k,values in records.items():
            rows[k].extend(values)
    for s,h in series:
        matching=[r for r in rows['streams'] if r['source'][:3]==s['name']]
        require(len({r['design'] for r in matching})<=1,'not a common continuous input')
    for records in rows.values():
        records.sort(key=lambda r:r['source'])
    rows.update(compare(rows,isolated=isolated))
    from TimeLearner.limits.series_bounds import bounds
    rows.update(bounds(rows,isolated,set(read(root/'test-17-3.json'))))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--isolated',action='store_true',help='Only after all 81 isolated checks, without stream results')
    a=p.parse_args()
    rows=assemble(a.input,isolated=a.isolated)
    a.output.mkdir()
    for key,records in rows.items():
        if records:
            table(a.output/(key+'.csv'),records)
        print(key,len(records))
