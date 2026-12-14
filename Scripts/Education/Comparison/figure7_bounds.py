"""Exhaustive contiguous event blocks, one common observation window, no time shifts."""
from ceur_windows import rows,table,root,json,defaultdict,np,window_sets
from itertools import product
from math import inf
from collections import Counter

def datasets():
    pool=defaultdict(dict)
    def add(version,r,method,hz,key):
        row=pool[version,r['group'],method,hz]
        name=r.get('cell',r.get('case'))
        assert name not in row
        a=np.fromstring(r[key],sep=';')
        assert len(a)>=2 and min(np.diff(a))>.5 and 0<a[0]<a[-1]<250
        row[name]=a
    for r in rows('Results/2015/Measurements.csv'):
        add('Initial',r,r['implementation'],int(r['Hz']),'events_ms')
    for r in rows('Results/Inertia/Comparison.csv'):
        if not r['group'].startswith('Size'):continue
        add('Inertia',r,r['implementation'],int(r['cpp_Hz']),'cpp_events_ms')
        if r['implementation']=='PulseLib' and r['cpp_Hz']=='32000':
            add('38938b6',r,'Simulink',0,'matlab_events_ms')
    for r in rows('Results/Recurrent2015/Sizes.csv'):
        add('857280b',r,'Simulink',0,'matlab_events_ms')
    assert len(pool)==52
    for key,cells in sorted(pool.items()):
        assert len(cells)==5
        yield key,[cells['L'+str(i)] for i in [1,2,3,4,6]]

def geometry(trains,target,low,high):
    # For each possible first included index, bound the two window edges
    # by the nearest excluded events and the required included events.
    for js in product(*(range(len(a)-n+1) for a,n in zip(trains,target))):
        blocks=list(zip(trains,target,js))
        prev=max((a[j-1] for a,n,j in blocks if j),default=-inf)
        first=min(a[j] for a,n,j in blocks)
        last=max(a[j+n-1] for a,n,j in blocks)
        nxt=min((a[j+n] for a,n,j in blocks if j+n<len(a)),default=inf)
        gaps=[prev-first,last-nxt,last-first-high,prev+low-nxt]
        # Infimum in the relaxed problem with no recording boundaries.
        # Each constraint can shrink by at most twice the timing uncertainty.
        bound=max(0.,max(gaps)/2)
        yield bound,js,prev,first,last,nxt,max(gaps)<0,max(gaps)<.5

def relaxed_start(trains,target,low,high,tolerance):
    # Independent sweep. Permit each cell to choose its own duration in the
    # allowed range. Requiring only a common start enlarges the feasible set.
    unions=[]
    for a,n in zip(trains,target):
        ranges=[]
        for j in range(len(a)-n+1):
            left=max(a[j-1] if j else -inf,a[j+n-1]-high)-tolerance
            right=min(a[j],a[j+n]-low if j+n<len(a) else inf)+tolerance
            if left<=right:ranges.append((left,right))
        unions.append(ranges)
    return any(all(any(l<=x<=r for l,r in ranges) for ranges in unions)
               for group in unions for x,_ in group)

def test():
    # One common window with both included and excluded events at its edges.
    a=[np.array([3.,7.,13.]),np.array([4.,8.,12.])]
    candidates=list(geometry(a,[2,2],5.1,5.1))
    assert any(q[-2] for q in candidates)
    assert relaxed_start(a,[2,2],5.1,5.1,0.)
    assert not list(geometry(a,[4,2],5.,6.))
    gap,=geometry([np.array([2.,8.])],[2],5.5,5.5)
    assert gap[0]==.25 and not gap[-1]
    near,=geometry([np.array([2.,8.])],[2],5.51,5.51)
    assert near[-1] and not near[-2]

def generate():
    test()
    spec=json.loads((root/'Experiments/size-2015.json').read_text())
    target=spec['figure7b_counts']
    freq=spec['figure7a_hz']
    widths=[.5,.05,.05,.05,.05]
    low=max(1000*n/(f+d) for n,f,d in zip(target,freq,widths))
    high=min(1000*n/(f-d) for n,f,d in zip(target,freq,widths))
    result=[];metrics=[];previous=rows('Results/2015/Window-Test.csv')
    for key,trains in datasets():
        counts=[len(a) for a in trains]
        windows=list(window_sets(trains,target))
        exact=any(max(low,x-r)<min(high,y-l) for l,r,x,y in windows)
        trials=list(geometry(trains,target,low,high))
        assert exact==any(q[-2] for q in trials)
        if key[3] in [0,32000] and key[0]!='Initial':
            name='Simulink 2015' if key[0]=='857280b' else key[2]
            prior,=[r for r in previous if r['group']==key[1] and r['method']==name]
            assert str(exact)==prior['consistent_duration'] and int(prior['feasible_regions'])==len(windows)
        best=min(trials) if trials else None
        relaxed=relaxed_start(trains,target,low,high,.25)
        assert not any(q[-1] for q in trials) or relaxed
        good=Counter()
        for i,(a,n,f,d) in enumerate(zip(trains,target,freq,widths)):
            rates=[1000/np.diff(a).mean(),np.mean(1000/np.diff(a)),1000*len(a)/(a[-1]-a[0]),
                   1000*len(a)/a[-1],1000*(len(a)-1)/a[-1],1000*(len(a)-1)/66]
            for j,v in enumerate(rates):good[j]+=int(abs(v-f)<=d)
            metrics.append([*key,[1,2,3,4,6][i],n,f,len(a),a[0],a[-1],*rates])
        result.append([*key,' '.join(map(str,counts)),counts==target,[x-1 for x in counts]==target,
                       len(windows),len(trials),exact,any(q[-1] for q in trials),
                       best[0] if best else None,' '.join(map(str,best[1])) if best else None,relaxed,
                       *[good[j] for j in range(6)]])
    prefix='Results/2015/Figure7-'
    methods='inverse_ISI mean_inverse_ISI count_span count_last intervals_last intervals_66'
    table(prefix+'Rates','version group method Hz Ns target_count target_Hz spikes first_ms last_ms '+methods,metrics)
    table(prefix+'Bounds','version group method Hz counts all_counts all_intervals regions combinations exact possible_025ms lower_bound_ms skip relaxed_025ms '+' '.join('matches_'+s for s in methods.split()),result)
    print(len(result),len(metrics),sum(x[8] for x in result),sum(x[9] for x in result),sum(x[10] for x in result))
    print(Counter(x[1] for x in result if x[6]),[sum(x[i]==5 for x in result) for i in range(-6,0)])
    print('relaxed',sum(x[13] for x in result),'min bound',min(x[11] for x in result if x[11] is not None))
if __name__=='__main__':generate()
