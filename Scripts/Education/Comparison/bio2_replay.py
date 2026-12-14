"""Independent recurrence for single-compartment Bio and Bio2 with a level relay."""
from bio2_factory import rates, grid, output, folder, np, settings, fields, paths, table, hashlib
import csv


def replay(hz, pulse, lag=2, passive=False):
    a,b=settings()
    c,r,rr,rf,gain,off=np.array([[float([a,b][int(bit)][paths(field)[0]]) for bit,field in zip(bits,fields)]
                                  for bits in grid]).T
    v=np.empty((len(pulse),len(grid),2))
    exc,inh=-np.ones(len(grid)),np.ones(len(grid))
    m=0.
    high=np.zeros(len(grid),bool)
    components=np.empty((len(pulse),len(grid),3)) if passive else None
    for k,u in enumerate(pulse.tolist()):
        m+=(u-m)/((.001 if u else .005)*hz)
        feedback=gain*v[k-lag,:,1] if k>=lag else 0.
        for channel,target,sign,conduct in [(exc,-1.,-1,m*(1/86e6)),(inh,.93,1,0.)]:
            drive=(target if k else 0.)-feedback
            resistance=np.where(feedback>.001,rf,np.where(sign*(drive-channel)>0,rr,r))
            tau=c/(conduct+1/resistance)
            channel+=(drive-channel*(1+conduct*resistance))/(tau*hz)
        y=exc+inh
        if passive:
            components[k,:,0]=exc
            components[k,:,1]=inh
            components[k,:,2]=m*(1/86e6)
        else:
            high=np.where(y>=-.055,True,np.where(y<off,False,high))
        v[k,:,0]=y
        v[k,:,1]=high
    return np.concatenate([v,components],axis=2) if passive else v


def verify():
    from bio2_passive import tags
    from midpoint_results import readrows
    factory={(int(r['Hz']),r['tag']):r for r in readrows(output/'Factory.csv')}
    controls={(int(r['Hz']),r['tag']):r for r in readrows(output/'Passive.csv')}
    assert len(factory)==330 and len(controls)==40
    metrics=[]
    contrasts=[]
    for hz in rates:
        with np.load(output/f'Factory-{hz}.npz') as data:
            pulse=data['input']
            expected=np.zeros(round(.4*hz))
            for k in (hz//10,3*hz//10):expected[k:k+hz//1000]=1.
            assert np.array_equal(pulse,expected)
            actual=np.stack([data['A'+bits] for bits in grid],axis=1)
            assert np.array_equal(actual,replay(hz,pulse))
            t=(np.arange(len(pulse))+1-hz//10)*1000/hz
            for tag in data.files:
                if tag=='input':continue
                r=factory.pop((hz,tag))
                assert hashlib.sha256(data[tag].tobytes()).hexdigest()==r['both_sha256']
                assert np.array_equal(data[tag],data['A'+tag[1:]])
                y,level=data[tag].T
                on=t[np.diff(level,prepend=0)>0]
                times=on[on>0]
                assert sum(on<=0)==int(r['pre'])==1
                assert len(times)==int(r['count'])
                assert np.array_equal(times,[float(s) for s in r['events_ms'].split(';') if s])
                assert (len(times)==0)==(tag[1]=='0' and tag[3]=='1')
                assert float(r['high_ms'])==level[t>0].sum()*1000/hz
            for lag in (1,2):
                v=actual if lag==2 else replay(hz,pulse,lag)
                for j,bits in enumerate(grid):
                    level=v[:,j,1]
                    events=t[np.diff(level,prepend=0)>0]
                    times=events[events>0]
                    metrics.append([hz,bits,lag,len(times),level[t>0].sum()*1000/hz,
                                    times[0] if times.size else None,abs(v[:,j,0]-actual[:,j,0]).max()])
            for j,field in enumerate(fields):
                for i,bits in enumerate(grid):
                    if bits[j]=='1':continue
                    other=bits[:j]+'1'+bits[j+1:]
                    pair=actual[:,[i,grid.index(other)],:]
                    post=pair[t>0]
                    counts=(np.diff(pair[:,:,1],axis=0,prepend=0)[t>0]>0).sum(axis=0)
                    contrasts.append([hz,field,bits,other,*counts,counts[1]-counts[0],
                                     (post[:,1,1]-post[:,0,1]).sum()*1000/hz,abs(post[:,1,0]-post[:,0,0]).max()])
        with np.load(output/f'Passive-{hz}.npz') as data:
            assert np.array_equal(data['input'],pulse[:hz//5])
            pred=replay(hz,data['input'],passive=True)
            for tag in tags:
                r=controls.pop((hz,tag))
                assert hashlib.sha256(data[tag].tobytes()).hexdigest()==r['both_sha256']
                assert np.array_equal(data[tag],pred[:,grid.index(tag[1:]),:])
                peak=data[tag][hz//10:,0].max()
                assert peak==float(r['peak_au'])
                assert (peak>=-.055)==bool(int(r['active_count']))
    assert not factory and not controls
    table(folder+'/Lag','Hz bits feedback_ticks count high_ms first_ms max_difference_au',metrics)
    table(folder+'/Effects','Hz parameter from_bits to_bits count_before count_after count_delta high_delta_ms max_delta_au',contrasts)
    print('All 330 factory and 40 passive traces verified')


if __name__=='__main__':
    verify()
