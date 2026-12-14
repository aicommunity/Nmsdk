"""Check both discrete updates and solve the no-leak control by integration of the input."""
from integrate_control import out, pair, readrows, plan, cells, np, hashlib, table, folder, labels
from iaf_pair_dense import solution
from math import exp, expm1, floor

stim=plan['input']
onsets=stim['onsets_s']


def charge(seconds,starts=onsets):
    # Return integral(I dt) and instantaneous current, continuous mediator.
    total,m,last=0.,0.,0.
    gain=stim['SynapticInputCoeff']/stim['Resistance']
    for start in [*starts,plan['duration_s']]:
        for end,target,tau in [(start,0.,stim['DissociationTC']),
                               (start+stim['width_s'],1.,stim['SecretionTC'])]:
            dt=min(end,seconds)-last
            total+=dt*target+(m-target)*tau*(-expm1(-dt/tau))
            m=target+(m-target)*exp(-dt/tau)
            if seconds<=end:return gain*total,gain*m
            last=end
    raise ValueError(seconds)


def exact(c):
    boundary=c['C']*(c['Upr']-c['U0'])
    end=plan['duration_s']
    count=floor(charge(end)[0]/boundary)
    events=[]
    for i in range(1,count+1):
        a,b=0.,end
        for _ in range(65):
            t=(a+b)/2
            if charge(t)[0]<=i*boundary:a=t
            else:b=t
        events.append(b)
    return np.array(events)


def integrate(x,hz,c,leak=False,inclusive=False):
    v=c['U0']
    values=[]
    events=[]
    for k,i in enumerate(x.tolist()):
        if leak:v+=((-.07-v)/.01+i/c['C'])/hz
        else:v+=i*(1./hz)/c['C']
        if v>c['Upr'] or (inclusive and v==c['Upr']):
            events.append((k+1)/hz)
            v=c['U0']
        values.append(v)
    return np.array(values),np.array(events)


def matlab():
    for r in readrows(pair/'Dense/Simulink.csv'):
        p=pair/'Dense'/(r['signal']+'.csv.gz')
        assert r['run1_sha256']==r['run2_sha256']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['stored_sha256']
    t,pulse=np.loadtxt(pair/'Dense/Stimulus.csv.gz',delimiter=',').T
    assert np.allclose(t[1:][np.diff(pulse)>.5],onsets,rtol=0,atol=1e-12)
    t,y=np.loadtxt(pair/'Dense/IaF.csv.gz',delimiter=',').T
    return t,y,t[1:][np.diff(y)<-.02]


def measure():
    records=readrows(out/'Repeat.csv')
    tm,vm,me=matlab()
    measurements=[]
    comparisons=[]
    convergence=[]
    for hz in plan['rates_Hz']:
        with np.load(out/f'{hz}.npz') as raw:
            assert raw['columns'].tolist()==['tick','clock',*labels]
            data=raw['data']
            x=dict(zip(raw['columns'],data.T))
        trials=[r for r in records if int(r['Hz'])==hz]
        assert sorted(r['trial'] for r in trials)==['1','2']
        assert all(r['numeric_sha256']==hashlib.sha256(data.tobytes()).hexdigest() for r in trials)
        grid=(np.arange(len(data))+1)/hz
        assert np.allclose(x['clock'],grid-1/hz,rtol=0,atol=1e-10)
        front=grid[np.diff(x['pulse'],prepend=0)>.5]-1/hz
        assert np.allclose(front,onsets,atol=1e-12,rtol=0)
        assert np.sum(x['pulse'])==2*hz//1000
        current=x['current']
        mid=np.array([charge(t-.5/hz)[1] for t in grid])
        assert np.max(abs(current-mid))<1e-21
        equality=dict(C=1.,U0=0.,Upr=1/hz)
        strict,_=integrate(x['pulse'],hz,equality)
        alternate,_=integrate(x['pulse'],hz,equality,inclusive=True)
        assert np.array_equal(x['Equality'],strict) and not np.array_equal(alternate,strict)
        leak,times=integrate(current,hz,cells['Matched'],True,True)
        assert np.array_equal(leak,x['PulseLib']) and np.array_equal(times,grid[x['level']>0])
        _,roots=solution(grid)
        curves={'MATLAB':np.interp(grid,tm,vm),'PulseLib':leak,'NArticleNeuron':x['NArticleNeuron']}
        events={'MATLAB':me,'PulseLib':times,'NArticleNeuron':(grid-1/hz+x['offset'])[x['event']>0]}
        for k,c in cells.items():
            curves[k],events[k]=integrate(current,hz,c)
            assert np.array_equal(x[k],curves[k])
            also,ev=integrate(current,hz,c,inclusive=True)
            assert np.array_equal(also,curves[k]) and np.array_equal(ev,events[k])
            theory=exact(c)
            assert len(theory)==len(ev)
            convergence.append([hz,k,len(ev),sum(current)/hz,charge(plan['duration_s'])[0],
                                c['C']*(c['Upr']-c['U0']),max(abs(ev-theory)*1000,default=None),
                                ';'.join(map(str,theory))])
        assert max(abs(roots-me))<1e-6
        for k,y in curves.items():
            for n,start in enumerate(front):
                idx=round(start*hz)
                end=front[n+1] if n+1<len(front) else plan['duration_s']
                ev=events[k]
                latencies=(ev[(ev>=start)&(ev<end)]-start)*1000
                measurements.append([hz,k,n+1,start,y[idx-1],len(latencies),
                                     latencies[0] if len(latencies) else None,
                                     ';'.join(map(str,latencies)),y[round(end*hz)-1]])
        for i,k in enumerate(curves):
            for name in list(curves)[:i]:
                diff=abs(curves[k]-curves[name])
                first=np.flatnonzero(diff>.0005)
                e,f=events[k],events[name]
                delay=max(abs(e-f)*1000) if len(e)==len(f) and len(e) else None
                comparisons.append([hz,name,k,len(f),len(e),delay,diff.max(),np.sqrt(np.mean(diff**2)),
                                    grid[first[0]] if first.size else None,
                                    len(e)==len(f) and (delay is None or delay<=.25) and diff.max()<=.0005])
    return {'Measurements':('Hz model pulse front_s before_au count first_ms times_ms end_au',measurements),
            'Comparison':('Hz left right count_left count_right max_latency_ms max_au rms_au first_outside_s pass',comparisons),
            'Convergence':('Hz model count integral exact_integral threshold_integral max_error_ms exact_event_times_s',convergence)}


if __name__=='__main__':
    for name,(header,rows) in measure().items():
        table(folder+'/'+name,header,rows)
