"""Decompose S4 errors without shifting events or changing response criteria."""
from midpoint_results import Stored,readrows,events,out,table,np,hashlib
from matlab2022 import mapping,peak
from math import exp

prefix='Results/Midpoint/Sampling/'
rates=(32000,16000,8000,4000,2000)

def source(group,case,hz,hashes):
    path=out/'S4'/f'{group}-{case}-{hz}.csv.gz'
    x=np.loadtxt(path,delimiter=',',skiprows=1)
    digest=hashlib.sha256(x.tobytes()).hexdigest()
    for trial in (1,2):assert digest==hashes[group,case,hz,trial],path
    assert np.allclose(np.diff(x[:,1]),1000/hz,rtol=0,atol=1.e-9)
    active=x[x[:,2]>.5,1]
    assert len(active)==hz//1000 and abs(active[0]-1000/hz)<1.e-8 and abs(active[-1]-1)<1.e-8
    return x

def compare():
    run=Stored()
    hashes={(r['group'],r['case'],int(r['Hz']),int(r['trial'])):r['sha256_numeric']
            for r in readrows(out/'Repeat.csv') if r['stage']=='4'}
    old={(r['group'],r['case'],int(r['cpp_Hz']),r['implementation']):r
         for r in readrows(out/'Comparison.csv') if r['stage']=='4'}
    rows=[];fails=[];inputs={}
    for group,case,name,port,signal,variant in mapping(True):
        if variant!='paper':continue
        ts,pulse=run.read(signal)
        front=events(ts,pulse)[0]
        t,u=run.read(name,port)
        t=(t-front)*1000
        start=5 if group=='Fig5' else 0
        matlab,tm=peak(t,u,start)
        for hz in rates:
            x=source(group,case,hz,hashes)
            if hz==rates[0]:fine=x
            if case=='IaF':inputs[hz]=x
            time=x[:,1]
            mask=(time>=start-1e-8)&(time<=100+1.e-8)
            grid=time[mask]
            # Lookup on the finest C++ grid, without interpolation.
            indices=np.rint((grid-fine[0,1])*32).astype(int)
            assert np.max(abs(fine[indices,1]-grid))<1.e-8
            observed,to=peak(grid,np.interp(grid,t,u),start)
            for impl,col in [('PulseLib',3),('NArticleNeuron',5)]:
                r=old[group,case,hz,impl]
                cpp,tc=peak(time,x[:,col],start)
                high,th=peak(fine[:,1],fine[:,col],start)
                sampled,tsamp=peak(grid,fine[indices,col],start)
                assert abs(cpp-matlab-float(r['delta_peak_au']))<1e-13
                d1=cpp-sampled
                d2=sampled-high
                d3=high-matlab
                assert abs(d1+d2+d3-(cpp-matlab))<1e-14 and d2<=0
                row=[group,case,hz,impl,matlab,tm,cpp,tc,high,th,sampled,tsamp,d1,d2,d3,cpp-matlab,
                     observed,to,observed-matlab,cpp-observed,r['delta_first_ms'],r['response_pass']]
                rows.append(row)
                if r['response_pass']=='False':fails.append(row)
    assert len(rows)==len(old)==360 and len(fails)==10
    header=('group case Hz implementation matlab_au matlab_ms cpp_au cpp_ms fine_au fine_ms sampled_au '
            'sampled_ms integration_au observation_au fine_vs_matlab_au total_au matlab_sampled_au '
            'matlab_sampled_ms matlab_observation_au cpp_vs_matlab_sampled_au first_error_ms original_response_pass')
    table(prefix+'All',header,rows)
    table(prefix+'Exceptions',header,fails)
    for r in fails:print(r[1:4],*[round(v,8) for v in r[12:16]+r[18:20]])
    return inputs,old

# Before its first reset the IaF cell is a cascade of two linear systems.
# All times below are in seconds, potentials in model units.
rest,threshold,tm,drive=-.07,-.055,.01,.07/(2e7*250e-12)

def exact(v,m,a,tau,h):
    u=exp(-h/tm)
    w=exp(-h/tau)
    integral=a*tm*(1-u)+(m-a)*(w-u)/(1/tm-1/tau)
    return rest+(v-rest)*u+drive*integral,a+(m-a)*w

def threshold_time(initial):
    v,m=exact(initial,0,1,.001,.001)
    lo,hi=0.,.004
    assert v<threshold<exact(v,m,0,.005,hi)[0]
    for _ in range(60):
        q=(lo+hi)/2
        if exact(v,m,0,.005,q)[0]<threshold:lo=q
        else:hi=q
    return 1000*(.001+hi)

def iaf(inputs,old):
    times=[];profiles=[]
    truth=threshold_time(rest)
    article_start=rest+(-.1-rest)*exp(-.1/tm)
    warm=threshold_time(article_start)
    for hz,x in inputs.items():
        h=1/hz
        native=old['Fig5','IaF',hz,'PulseLib']
        reference=old['Fig5','IaF',hz,'NArticleNeuron']
        mat=float(native['matlab_first_ms'])
        assert abs(warm-mat)<.0001
        onset=x[abs(x[:,1])<1e-8]
        assert len(onset)==1 and abs(onset[0,3]-rest)<1e-12 and abs(onset[0,5]-article_start)<1e-10
        for method in ('sequential','exact_m','mid_m','mid_m_exp_v','exact'):
            v,m=rest,0.
            errors=[]
            for j,row in enumerate(x[x[:,1]>1.e-8],1):
                a=row[2]
                tau=.001 if a else .005
                prior=v
                end,med=exact(v,m,a,tau,h)
                if method=='exact':
                    v=end
                else:
                    if method=='sequential':med=m+(a-m)*h/tau
                    source=med if method in ('sequential','exact_m') else a+(m-a)*exp(-h/(2*tau))
                    if method=='mid_m_exp_v':
                        fixed=rest+tm*drive*source
                        v=fixed+(v-fixed)*exp(-h/tm)
                    else:v+=h*((rest-v)/tm+drive*source)
                m=med
                t=j*h*1000
                assert abs(row[1]-t)<1e-8
                if method=='sequential':errors.append(abs(row[3]-v))
                profiles.append([hz,method,t,a,m,v,row[3],row[4]])
                if v>=threshold:
                    linear=t-1000*h*(v-threshold)/(v-prior)
                    break
            else:raise ValueError(method)
            if method=='sequential':
                assert max(errors)<1.e-12 and abs(t-float(native['cpp_first_ms']))<1e-8
            if method=='exact':assert t-1000*h<=truth<=t+1.e-10
            times.append([hz,method,mat,truth,float(reference['cpp_first_ms']),t,linear,
                          t-mat,linear-truth,t-linear,truth-warm,warm-mat,warm,max(errors) if errors else None])
    table(prefix+'IaF','Hz method matlab_ms analytic_ms article_ms end_ms linear_ms end_vs_matlab_ms '
          'linear_vs_analytic_ms end_vs_linear_ms start_effect_ms warm_vs_matlab_ms warm_ms max_native_residual_au',times)
    table(prefix+'IaF-Steps','Hz method end_ms input transmitter potential_au pulseLib_au pulseLib_level',profiles)
    for r in times:
        if r[0]<=4000:print(*r[:2],*[round(v,7) for v in r[2:10]])

if __name__=='__main__':
    iaf(*compare())
