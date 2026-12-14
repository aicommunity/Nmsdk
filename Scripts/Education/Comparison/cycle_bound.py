"""Infimum timing change required by the 13 complete input cycles of Fig. 10."""
from ceur_windows import rows,table,root,defaultdict,np,csv
import gzip

prefix='Results/2015/'

def bound(t,edges,counts):
    # For each input edge, exactly j events must lie strictly before it.
    # Only the last preceding and first following events can be limiting.
    t=np.asarray(t)
    assert np.all(np.diff(t)>0) and np.all(np.diff(edges)>0)
    cumulative=np.r_[0,np.cumsum(counts)]
    n=len(t)-cumulative[-1]+1
    assert n>0
    j=np.arange(n)
    padded=np.r_[-np.inf,t,np.inf]
    result=[]
    for start in range(0,len(edges)-len(counts),64):
        # Include only windows with all input edges present.
        width=min(64,len(edges)-len(counts)-start)
        worst=np.zeros((width,n))
        for i,k in enumerate(cumulative):
            edge=edges[start+i:start+i+width,None]
            np.maximum(worst,padded[j+k]-edge,out=worst)
            np.maximum(worst,edge-padded[j+k+1],out=worst)
        best=np.argmin(worst,axis=1)
        result.extend(zip(worst[np.arange(width),best],best))
    cost,offset=map(np.asarray,zip(*result))
    # Independent check: count feasible prefixes at each edge, then intersect.
    for eps,sign in [(cost+1e-10,1),(cost-1e-10,-1)]:
        windows=np.lib.stride_tricks.sliding_window_view(edges,len(cumulative))
        lo=np.searchsorted(t,windows-eps[:,None])-cumulative
        hi=np.searchsorted(t,windows+eps[:,None])-cumulative
        possible=lo.max(axis=1)<=hi.min(axis=1)
        if sign>0:assert possible.all()
        else:assert not possible[cost>1e-10].any()
    return cost,offset

def main():
    targets={}
    for port in ['motor','motor_open']:
        data=[r for r in rows(prefix+'Cycle-Raster.csv') if r['source']=='Source-Positions'
              and r['figure']=='10' and r['signal']==port]
        assert [int(r['cycle']) for r in data]==list(range(1,14))
        targets[port]=[int(r['count']) for r in data]
    assert targets['motor']==[1,0]*6+[1]
    inputs=rows(prefix+'Frame/Inputs.csv')
    records=[]
    for folder in ['Frame/','Frame/NativeEdges/Profile/Full/']:
        spikes=defaultdict(list)
        with gzip.open(root/prefix/(folder+'Spikes.csv.gz'),'rt') as f:
            for r in csv.DictReader(f):
                if r['cell']=='Motor':
                    spikes[r['group'],r['implementation'],int(r['Hz'])].append(float(r['on_s']))
        profile=folder!='Frame/'
        for (group,method,hz),t in sorted(spikes.items()):
            if group.endswith('K0'):continue
            rate=8000 if profile else (hz or 8000)
            inp=next(x for x in inputs if x['group']==group and int(x['Hz'])==rate)
            edges=float(inp['first_s'])+np.arange(int(inp['pulses']))*float(inp['period_ms'])/1000
            assert abs(edges[-1]-float(inp['last_s']))<1e-9
            a,k=bound(t,edges,targets['motor'])
            best=int(np.argmin(a))
            result=['profile' if profile else 'frame',group,method,hz,len(a),a[best]*1000,best+1,k[best]]
            if not profile:
                b,l=bound(spikes[group[:-1]+'0',method,hz],edges,targets['motor_open'])
                joint=np.maximum(a,b)
                i=int(np.argmin(joint))
                result.extend([b.min()*1000,joint[i]*1000,i+1,k[i],l[i]])
            else:result.extend(['']*5)
            records.append(result)
    for series,file in [('frame','Cycle-Figure10'),('profile','Cycle-Profile')]:
        prev=rows(prefix+file+'.csv')
        expected={(r.get('group','Y2021T200K2'),r['method'],int(r['Hz']),int(r['windows'])) for r in prev}
        observed=[tuple(r[1:5]) for r in records if r[0]==series]
        assert len(observed)==len(expected) and set(observed)==expected
    assert len(records)==60
    table(prefix+'Cycle-Bounds','series group method Hz windows closed_ms first_input preceding open_ms joint_ms joint_input closed_before open_before',records)

if __name__=='__main__':
    assert np.allclose(bound([.2,.7,1.1],np.array([0.,1.,2.]),[1,2])[0],[.3])
    assert np.allclose(bound([.1,1.4],np.array([0.,1.,2.]),[1,1])[0],[0])
    main()
