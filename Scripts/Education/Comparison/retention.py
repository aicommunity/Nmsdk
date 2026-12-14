"""Independent test of the conserved coordinate of N02 Multistate Membrane."""
import csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np

root=Path('Docs/Audit/Neuron-Models-Comparison')
src=root/'Results/Multistate'
out=src/'Retention'

def read(file):
    with file.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def save(name,header,rows):
    out.mkdir(exist_ok=True)
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*rows])

def conductance(t,fronts):
    # Analytic response to each rectangular pulse, retaining previous transmitter.
    rho=np.zeros_like(t)
    residual=last=0.
    for start in fronts:
        prior=residual*math.exp(-(start-last)/.01)
        last=start+.001
        residual=1+(prior-1)*math.exp(-1.)
        k,l=np.searchsorted(t,[start,last])
        rho[k:l]=1+(prior-1)*np.exp(-(t[k:l]-start)/.001)
        rho[l:]=residual*np.exp(-(t[l:]-last)/.01)
    return np.maximum(0.,.8*rho*(1-2*rho)),rho[-1]

def solve(exc,inh,end,tau,hz):
    # Coordinates are A-, B- + 1, A+, B+ - 1. No soma or generator here.
    t=np.arange(2*round(end*hz)+1)/(2*hz)
    ge,re=conductance(t,exc)
    gi,ri=conductance(t,inh)
    h=1/(hz*tau)
    def rate(a,b,c,d,e,i):
        return d-a,(1+e)*(a-b+e*(1-b)),b-c,(1+i)*(c-d-i*(1+d))
    a,b,c,d=0.,1.,0.,-1.
    values=np.empty((len(t)//2+1,4))
    values[0]=a,b,c,d
    for j in range(1,len(values)):
        k=j*2
        e,i=float(ge[k-1]),float(gi[k-1])
        u,v,w,x=rate(a,b,c,d,float(ge[k-2]),float(gi[k-2]))
        f,g,l,m=rate(a+h*u/2,b+h*v/2,c+h*w/2,d+h*x/2,e,i)
        p,q,r,s=rate(a+h*f/2,b+h*g/2,c+h*l/2,d+h*m/2,e,i)
        y,z,o,n=rate(a+h*p,b+h*q,c+h*r,d+h*s,float(ge[k]),float(gi[k]))
        a+=h*(u+2*f+2*p+y)/6
        b+=h*(v+2*g+2*q+z)/6
        c+=h*(w+2*l+2*r+o)/6
        d+=h*(x+2*m+2*s+n)/6
        values[j]=a,b,c,d
    # |x|<=1, |(P-I)x|<=2, 0<=g<=0.1, g<=0.8*rho after clipping.
    bound=.5*(2+1.1*2)*.8*.01*(re+ri)/tau
    return t[::2],values,ge[::2],bound

def discrete(label,hz,t,x,exc,inh):
    # NPulseChannelMidpoint, A uses previous B, B uses new A.
    prev=np.vstack([[0.,1.,0.,-1.],x[:-1]])
    h=100/hz
    start=t-.5/hz
    g=np.zeros_like(prev)
    g[:,1]=conductance(start,exc)[0]
    g[:,3]=conductance(start,inh)[0]
    target=prev[:,[3,0,1,2]].copy()
    f=-np.expm1(-h*(1+g)**2)
    def advance():
        return prev+f*((target+g*[0,1,0,-1])/(1+g)-prev)
    parallel=advance()
    target[:,[1,3]]=parallel[:,[0,2]]
    sequential=advance()
    residual=np.max(abs(x-sequential))
    assert residual<1e-13,residual
    k=round(.15*hz)
    u=100*t[:k]
    z=np.exp((-1+1j)*u)
    exact=np.column_stack([-z.imag,z.real,z.imag,-z.real])
    initial=np.max(abs(x[:k]-exact))
    return [label,hz,len(t),residual,np.max(abs(x-parallel)),initial]

def main(folder,raw):
    raw.mkdir(parents=True)
    known={(r['mode'],r['file']):r['sha256_both'] for r in read(src/'Signals.csv')}
    reports=[]
    internals=[]
    snapshots=[]
    evolution=[]
    spikes=[]
    used=set()
    def signal(name,port):
        r,=[r for r in ports if r['block'].split('/',1)[1]==name and int(r['port'])==port]
        fn=r['key']+'.csv'
        pair=[d/f'{mode}_0_{rep}'/fn for rep in (1,2)]
        for file in pair:
            assert hashlib.sha256(file.read_bytes()).hexdigest()==known[mode,fn]
        used.add((mode,fn,known[mode,fn]))
        return np.loadtxt(pair[0],delimiter=',').T
    def verify(port,events):
        t,y=signal('Two-output Pulse Generator',port)
        assert np.all((y==0)|(y==1))
        for sign,offset in [(1,0),(-1,.001)]:
            np.testing.assert_allclose(t[1:][np.diff(y)==sign],np.array(events)+offset,atol=1e-10,rtol=0)
    def assess(label,impl,t,q,x=None):
        target=np.interp(t,grid,mean)
        delta=q-target
        err=''
        if x is not None:
            np.testing.assert_allclose(q,x.sum(axis=1)/2,atol=2e-13,rtol=0)
            err=max(np.max(abs(x[:,j]-np.interp(t,grid,v[:,j]))) for j in range(4))
            internals.append([label,impl,*x[-1],np.ptp(x[-1]),err])
        reports.append([label,impl,len(q),q[-1],mean[-1],bound,np.max(abs(delta)),np.sqrt(np.mean(delta**2)),err])
    spec=json.loads((root/'Experiments/Multistate.json').read_text())
    for batch in spec['batches']+[None]:
        if batch:
            mode=batch['mode']
            d=folder/'ms03reset/014'
            exc,inh,end=batch['exc'],batch['inh'],batch['stop_s']
            groups={1:['Multistate Membrane Cell']}
        else:
            d=folder/'ms01MS_grid/015'
            mode='MS_grid_tol'
            exc,inh,end=[5+.3*k for k in range(7)],[],10.
            groups={1:['MS_Linked','MS_Body100'],10:['MS_Both10'],100:['MS_Both100','MS_Dend100']}
        ports=read(d/'ports.csv')
        verify(1,exc)
        if batch:verify(2,inh)
        for capacity,blocks in groups.items():
            label=batch['group'] if batch else f'N03_C{capacity}'
            coarse=solve(exc,inh,end,capacity*.01,40000)[1]
            grid,v,g,bound=solve(exc,inh,end,capacity*.01,80000)
            mean=v.sum(axis=1)/2
            assess(label,'Python40k',grid[::2],coarse.sum(axis=1)/2,coarse)
            np.savez_compressed(raw/(label+'.npz'),t_s=grid,x=v,exc_Rm_G=g,coarse_x=coarse)
            for block in blocks:
                t,q=signal(block,3)
                assert t[0]==0 and t[-1]==end
                x=None
                if block.startswith('MS_') and block!='MS_Linked':
                    prefix=block+'/Multistate Membrane/'
                    parts=[]
                    for port in [2,1]:
                        for suffix in ['','1']:
                            times,y=signal(prefix+'Simple Membrane'+suffix,port)
                            assert np.array_equal(times,t)
                            parts.append(y)
                    x=np.column_stack(parts)+[0,1,0,-1]
                    times,syn=signal(prefix+'Excitatory Synapse',1)
                    assert np.array_equal(times,t)
                    snapshots.append([block,capacity,np.max(abs(syn*1e7-conductance(t,exc)[0])),np.ptp(q[t>=7.5]),q[-1]])
                assess(label,'MATLAB_'+block,t,q,x)
            if batch:
                tm,relay=signal(block,2)
                events=tm[1:][np.diff((relay>.5).astype(int))>0]
                for hz in batch['hz']+[64000]:
                    folder_cpp=out if hz==64000 else src
                    with np.load(folder_cpp/f'{label}-Multi-{hz}.npz') as data:
                        sha=hashlib.sha256()
                        for key in sorted(data):
                            sha.update(key.encode())
                            sha.update(data[key].tobytes())
                        assert [row['numeric_sha256'] for row in read(folder_cpp/'Repeat.csv')
                                if row['group']==label and int(row['Hz'])==hz]==[sha.hexdigest()]*2
                        for pre,model in [('','PulseLib'),('ref_','NArticleNeuron')]:
                            active=data['ref_event']>0 if pre else data['on_s']>=0
                            offsets=data['ref_offset_s'] if pre else data['on_s']
                            times=data['end_s'][active]-1/hz+offsets[active]
                            assert len(events)==len(times)
                            err=1000*np.max(abs(events-times))
                            freq=100*(np.mean(np.diff(events))/np.mean(np.diff(times))-1)
                            peak=data[pre+'distal_au'].max()-q.max()
                            assert err<=.25 and abs(freq)<=1 and abs(peak)<=.0005
                            spikes.append([label,model,hz,len(events),len(times),err,freq,peak])
                            x=data[pre+'channels'][:,[0,1,3,4]]+[0,1,0,-1]
                            if not pre:
                                evolution.append(discrete(label,hz,data['end_s'],x,exc,inh))
                            assess(label,model+str(hz),data['end_s'],data[pre+'distal_au'],x)
            print(label,mean[-1],bound,flush=True)
    assert len(evolution)==12 and len(reports)==38 and len(snapshots)==4
    assert all(r[6]<.0005 for r in reports)
    assert all(r[2]<1e-8 and r[3]<1e-12 for r in snapshots),snapshots
    save('Spikes','case model hz matlab_count cpp_count worst_ms freq_pct peak_error',spikes)
    save('Ordering','case hz steps sequential_residual previous_only_residual initial_error',evolution)
    save('Agreement','case implementation samples final_Q python80_Q tail_bound max_error rms_error max_channel_error',reports)
    save('Coordinates','case implementation A_minus B_minus_plus1 A_plus B_plus_minus1 spread_end max_channel_error',internals)
    save('Internal','block C_nF max_RmG_error range_Q_after_7_5s final_Q',snapshots)
    save('Sources','mode file sha256_both',sorted(used))

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
