"""Compare profiles on common, unshifted end-of-step clocks. Include all pre-stimulus events."""
from table2022 import *
from matlab_results import events
from matlab2022 import published
import gzip,shutil,re

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def archive(source):
    mat=dest/'MATLAB'
    mat.mkdir(exist_ok=True,parents=True)
    for name in ['solver','masks','ports']:
        shutil.copyfile(source/(name+'.csv'),mat/(name+'.csv'))
    # get_param returns the configured automatic choice. Retain the actual solver from SimulationMetadata.
    log=source.with_suffix('.log').read_text(encoding='utf-8',errors='replace')
    reported=re.findall(r"Solver:\s+'([^']+)'\s+MaxStepSize:\s+([\de.+-]+)\s+Table2022 (on|off) (\d+)",log)
    assert len(reported)==4
    table(result+'/MATLAB/Applied','profile trial solver max_step_s',[[mode,trial,method,h] for method,h,mode,trial in reported])
    records=[]
    for mode in ['off','on']:
        for port in rows(mat/'ports.csv'):
            key=port['key']
            raw=[(source/f'{mode}-{t}-{key}.csv').read_bytes() for t in (1,2)]
            assert raw[0]==raw[1],(mode,key)
            (mat/f'{mode}-{key}.csv.gz').write_bytes(gzip.compress(raw[0],mtime=0))
            records.append([mode,key,len(raw[0].splitlines()),hashlib.sha256(raw[0]).hexdigest()])
    assert len(records)==152
    table(result+'/MATLAB/Repeat','profile key samples sha256',records)

def matlab():
    mat=dest/'MATLAB'
    masks=rows(mat/'masks.csv')
    off={r['block'] for r in masks if r['profile']=='off'}
    on={r['block'] for r in masks if r['profile']=='on'}
    assert off==on and len(off)*2==len(masks) and len(off)>=90
    assert all(r['profile']==r['UseKsi'] and float(r['ksi'])==cfg['ksi'] for r in masks)
    runs=rows(mat/'solver.csv')
    assert {(r['profile'],r['trial']) for r in runs}=={(s,str(t)) for s in ['on','off'] for t in (1,2)}
    for r in runs:
        assert r['solver']=='VariableStepAuto' and float(r['max_step_s'])==cfg['matlab_max_step_s']
        assert float(r['rel_tol'])==cfg['relative_tolerance']
    applied=rows(mat/'Applied.csv')
    assert [(r['profile'],r['trial']) for r in applied]==[(r['profile'],r['trial']) for r in runs]
    assert all(r['solver']=='ode45' and float(r['max_step_s'])==cfg['matlab_max_step_s'] for r in applied)
    params={r['key']:(r['block'].partition('/')[2],int(r['port'])) for r in rows(mat/'ports.csv')}
    data={}
    for r in rows(mat/'Repeat.csv'):
        mode=r['profile']
        key=r['key']
        raw=gzip.decompress((mat/f'{mode}-{key}.csv.gz').read_bytes())
        assert hashlib.sha256(raw).hexdigest()==r['sha256']
        time,v=np.loadtxt(raw.splitlines(),delimiter=',').T
        assert np.isfinite(v).all() and np.all(np.diff(time)>=0)
        data[(mode,*params[key])]=(time,v)
    assert len(data)==152
    return data

def sim_case(data,g,c,profile):
    flag='on' if profile.startswith('C3') else 'off'
    first=g=='Fig5'
    label=('IaF' if c['Mode']==2 else ('Zone1' if c['Gain']==.3 else 'Zone2')) if first else g.split('_')[0]+'_'+c['id']+'/CSNM LTZone'
    t,p=data[flag,'Stimulus' if first else 'Distal',1]
    edge,=events(t,p)
    assert abs(edge-c['stimulus']['start'])<1e-10
    assert abs(t[(t>edge)&(p<.5)][0]-edge-.001)<1e-10
    t,u=data[flag,label,1 if c['Mode']==2 else 2]
    assert np.max(np.diff(t))<=cfg['matlab_max_step_s']+1e-12
    if c['Mode']==2:spikes=t[1:][np.diff(u)<-.02]
    else:spikes=events(*data[flag,label,3])
    return ((t-edge)*1000,u,(spikes-edge)*1000)

def cpp_case(data,hz,c,profile):
    edge,=events(data['clock'][:,0],data['PGenerator.Output'][:,0])-1/hz
    assert abs(edge-c['stimulus']['start'])<1.e-10
    t=1000*(data['clock'][:,0]-edge)
    tag=profile+'_'+c['id']
    ref=data[tag+'.Output']
    fire=ref[:,1]>0
    yield 'Article',(t,ref[:,0],t[fire]+1000*(ref[fire,2]-1/hz))
    for k in 'NBMT':
        zone=k+tag+'.LTZone.'
        v=data[zone+'OutputPotential'][:,0]
        if k in 'MT' and c['Mode']!=2:
            offset=data[zone+'SwitchOffset'][:,0]
            fire=offset>=0
            ev=t[fire]+1000*(offset[fire]-1/hz)
        else:
            level=data[zone+'Output'][:,0]
            ev=events(t,level)
        if c['Mode']==2 and k in 'BT':
            prior='N' if k=='B' else 'M'
            for field in ['OutputPotential','Output']:
                assert np.array_equal(data[zone+field],data[prior+tag+'.LTZone.'+field])
            continue
        label=({'M':'IaFMidpoint','N':'IaF'} if c['Mode']==2 else
               {'M':'BioMidpoint','T':'Bio2Midpoint','N':'Bio','B':'Bio2'})[k]
        yield label,(t,v,ev)

def measure(g,signal):
    t,u,ev=signal
    pre=int(sum(ev< -1e-8))
    ev=ev[(ev>=-1.e-8)&(ev<=cfg['criteria']['window_ms']+1e-8)]
    a=cfg['criteria']['peak_start_fig5_ms'] if g=='Fig5' else 0
    scope=np.flatnonzero((t>=a-1e-8)&(t<=100+1e-8))
    i=scope[u[scope].argmax()]
    return [pre,len(ev),ev[0] if len(ev) else None,1000/np.diff(ev).mean() if len(ev)>1 else None,
            u[i],t[i],';'.join(f'{v:.13g}' for v in ev)]

def compare(a,b,x,y,hz):
    pre,n,delay,freq,peak,at,_=a
    pre2,n2,delay2,freq2,peak2,at2,_=b
    cut=(y[0]>1e-8)&(y[0]<=100+1e-8)
    t=y[0][cut]
    assert len(t)==hz//10 and t[-1]<=x[0][-1]+1.e-8
    delta=np.abs(y[1][cut]-np.interp(t,x[0],x[1]))
    lim=cfg['criteria']
    lag=delay2-delay if n and n2 else None
    df=100*(freq2/freq-1) if freq and freq2 else None
    fail=np.flatnonzero(delta>lim['waveform_au'])
    ok=(pre==pre2 and n==n2 and abs(peak2-peak)<=lim['peak_au'] and
        (not n or abs(lag)<=lim['first_ms']) and (n<2 or abs(df)<=lim['frequency_pct']))
    return [pre==pre2,n2-n,lag,df,peak2-peak,at2-at,np.max(delta),np.sqrt(np.mean(delta**2)),
            t[fail[0]] if len(fail) else None,ok,not len(fail)]
def graph_data(data):
    graphs=[]
    for b in batches:
        group=b['group']
        for profile,c in cases(b):
            case=c['id']
            delay=group.startswith('Fig8')
            signal=sim_case(data,group,c,profile)
            y=measure(group,signal)
            value=published(group,case,c['Ns'],c['Nd'],c['Nsyn'])/(1 if delay else 1000)
            observed=y[2] if delay else y[4]
            graphs.append([profile,group,case,'ms' if delay else 'au',value,observed,
                           observed-value if observed is not None else None,y[1]])
    assert len(graphs)==74
    table(result+'/Graphs','profile group case unit digitized simulated delta events',graphs)
    gate=[]
    for flag in ['off','on']:
        edge,=events(*data[flag,'Stimulus',1])
        time,current=data[flag,'Synapse',1]
        seconds=np.maximum(time-edge,0)
        rho=-np.expm1(-np.minimum(seconds,.001)/.001)*np.exp(-np.maximum(seconds-.001,0)/.005)
        g=(4*rho*(1-rho) if flag=='on' else rho)/2.e7
        gate.append([flag,len(current),max(current),max(abs(current/.07-g)),
                     (time[current.argmax()]-edge)*1000])
    table(result+'/Synapse','UseKsi samples peak_current_A max_error_S peak_ms',gate)


def synapse(g,c,profile,hz,a):
    tag=profile+'_'+c['id']
    prefix='Dendrite1_'+str(c['Nd']) if c['Nd'] else 'Soma1'
    def port(k):return a[k+tag+'.'+prefix+'.ExcSynapse1.Output'][:,0]
    start=np.flatnonzero(a['PGenerator.Output'][:,0]>0)[0]
    def analytic(t):
        t=np.maximum(t,0.)
        x=-np.expm1(-np.minimum(t,.001)/.001)*np.exp(-np.maximum(t-.001,0)/.005)
        return (4*x*(1-x) if profile.startswith('C3') else x)*c['Gain']/2.e7
    end=(np.arange(len(port('N')))+1-start)/hz
    midpoint=analytic(end-.5/hz)
    exact=analytic(end)
    assert np.array_equal(port('N'),port('B')) and np.array_equal(port('M'),port('T'))
    ref=a[tag+'.Conductance'][:,0]/c['Nsyn']
    return [max(abs(port('N')-exact)),max(abs(port('M')-midpoint)),max(abs(ref-exact)),
            max(abs(port('M')-exact)),max(port('N')),max(port('M')),max(ref)]

def gaps():
    data=matlab()
    results=[]
    for b in batches:
        group=b['group']
        if not (group.startswith('Fig8') or group=='Fig5'):continue
        for hz in cfg['rates_Hz']:
            with np.load(dest/'Cpp'/f'{group}-{hz}.npz') as raw:a=dict(raw)
            for profile,c in cases(b):
                if profile not in ('C2','C3'):continue
                t,u,e=sim_case(data,group,c,profile)
                e=e[e>=-1e-8]
                for impl,(s,v,f) in cpp_case(a,hz,c,profile):
                    if not impl.endswith('Midpoint'):continue
                    f=f[f>=-1e-8]
                    keep=(s>1.e-8)&(s<=100+1.e-8)
                    s,v=s[keep],v[keep]
                    delta=v-np.interp(s,t,u)
                    bad=np.flatnonzero(abs(delta)>cfg['criteria']['waveform_au'])
                    end=min(e[-1],f[-1]) if len(e) and len(f) else 100.
                    prior=abs(delta[s<end])
                    results.append([profile,group,c['id'],impl,hz,len(e),len(f),e[-1] if len(e) else None,
                                    f[-1] if len(f) else None,max(prior,default=0),len(bad),
                                    s[bad[0]] if len(bad) else None,max(abs(delta))])
    table(result+'/Gaps','profile group case implementation Hz matlab_count native_count matlab_last_ms native_last_ms max_before_last_au excess_samples first_excess_ms max_au',results)

def generate():
    data=matlab()
    runs=rows(dest/'CppRuns.csv')
    metrics=[];pairs=[];synapses=[];checks=[]
    for b in batches:
        group=b['group']
        for hz in cfg['rates_Hz']:
            logs=[r for r in runs if int(r['Hz'])==hz and r['group']==group]
            assert [r['trial'] for r in logs]==['1','2']
            with np.load(dest/'Cpp'/f'{group}-{hz}.npz') as raw:a=dict(raw)
            sha=digest(a)
            assert all(r['sha256']==sha for r in logs)
            for profile,c in cases(b):
                case=c['id']
                base=[profile,group,case,hz]
                synapses.append(base+synapse(group,c,profile,hz,a))
                signals={'MATLAB':sim_case(data,group,c,profile),**dict(cpp_case(a,hz,c,profile))}
                measurements={k:measure(group,s) for k,s in signals.items()}
                for impl,y in measurements.items():
                    metrics.append(base+[impl]+y)

                for i,x in enumerate(signals):
                    for y in list(signals)[i+1:]:
                        pairs.append(base+[x,y]+compare(measurements[x],measurements[y],signals[x],signals[y],hz))
                if profile=='C2':
                    old=np.loadtxt(root/f'Results/Midpoint/S4/{group}-{case}-{hz}.csv.gz',delimiter=',',skiprows=1)
                    method='BioMidpoint'
                    if case=='IaF':
                        method='IaFMidpoint'
                        old=np.loadtxt(root/f'Results/Midpoint/Sampling/Grid-midpoint-{hz}.csv.gz',delimiter=',',skiprows=1)
                    checks.append(base+[np.array_equal(old[:,3],signals[method][1]),
                                        np.array_equal(old[:,5],signals['Article'][1])])
    prefix='profile group case Hz '
    table(result+'/Measurements',prefix+'implementation pre_events count first_ms frequency_Hz peak_au peak_ms events_ms',metrics)
    table(result+'/Comparison',prefix+'left right pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au rms_au first_gap_ms response_pass waveform_pass',pairs)
    graph_data(data)
    table(result+'/Conductance',prefix+'Euler_error_S midpoint_error_S reference_error_S midpoint_vs_end_S Euler_peak_S midpoint_peak_S reference_peak_S',synapses)
    table(result+'/Replay',prefix+'pulse_equal reference_equal',checks)
    assert len(checks)==180
    print(len(metrics),len(pairs),sum(r[-1] for r in checks),sum(r[-2] for r in checks))
    print('Synapse errors',np.max(np.asarray([r[4:] for r in synapses]),axis=0))
    return metrics,pairs

if __name__=='__main__':
    if sys.argv[1:]:archive(Path(sys.argv[1]))
    generate()
    gaps()
