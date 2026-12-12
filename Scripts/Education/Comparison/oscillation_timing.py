"""Measure the first transmitted interval and compare at actual ode45 timestamps."""
from oscillation_results import *
from contextlib import ExitStack

def first_pulse(t,v):
    start=events(t,v)[0]
    stop=t[1:][np.diff((v>.5).astype(int))<0][0]
    return start,stop

def report(base):
    b=json.loads(protocol.read_text())['batches'][0]
    model=Run(base/'n02special/012','A_tol',0)
    cases={c['id']:c for c in b['cases']}
    transfer=[];summary=[];curves=[]
    for hz in b['hz']:
        with ExitStack() as stack:
            data={uid:stack.enter_context(np.load(out/f'Pairs-{uid}-{hz}.npz')) for uid in cases}
            t=data['SixA']['end_s']
            for uid,c in cases.items():
                x=data[uid]
                tm,_=model.read(c['cell'])
                tm2,body=model.read(c['cell'],3)
                assert np.array_equal(tm,tm2)
                body/=c['Ns']
                m=events(tm,relay)
                for impl,v,k in [('PulseLib',relay_events(x,hz)[0],''),('NArticleNeuron',relay_events(x,hz)[1],'ref_')]:
                    y=x[k+'body_au']
                    delta=np.interp(tm,np.r_[0,t],np.r_[0,y])-body
                    # Count phase disagreement and peak discrepancy independently.
                    n=min(len(m),len(v))
                    err=1000*(v[:n]-m[:n])
                    curves.append([uid,hz,impl,len(m),len(v),len(err),max(abs(err)),sum(abs(err)>.25),
                                   max(abs(delta)),np.sqrt(np.mean(delta**2)),1000*tm[np.argmax(abs(delta))]])
                    for j,(src,site) in enumerate(zip(c['sources'],c['sites'])):
                        if src=='PGenerator':continue
                        ms,mv=model.read(cases[src]['cell'])
                        a,z=first_pulse(ms,mv)
                        prev=data[src]
                        pulse=prev[k+'level']
                        onset=relay_events(prev,hz)[int(bool(k))][0]
                        # Input sampled at the beginning of each receiver tick.
                        # With zero initial synaptic concentration, nonzero
                        # midpoint conductance identifies the first active step.
                        if k:
                            sampled=x['ref_inputs'][:,j]
                            first,end=first_pulse(t-1/hz,sampled)
                        else:
                            g=x['conductance_'+str(site)]
                            index=int(np.flatnonzero(g>0)[0])
                            first=t[index]-1/hz
                            # Infer duration from connected source level and verify
                            # the response with the actual half-step conductance.
                            shifted=np.r_[0,pulse[:-1]] if src.endswith('B') else pulse
                            u,end=first_pulse(t-1/hz,shifted)
                            assert abs(first-u)<1.e-12
                            p=c['properties']
                            rho=0.
                            for index2 in range(index,round(end*hz)+1):
                                value=shifted[index2]
                                tc=p['SecretionTC'] if value else p['DissociationTC']
                                r=value+(rho-value)*np.exp(-.5/hz/tc)
                                arg=p['InhibitionCoeff']*r
                                expected=max(0.,4*arg*(1-arg))/p['SynapseResistance']
                                assert abs(expected-g[index2])<1e-18,(uid,site,index2,g[index2],expected)
                                rho=value+(rho-value)*np.exp(-1/hz/tc)
                        transfer.append([src,uid,site,hz,impl,a*1000,onset*1000,first*1000,(first-onset)*hz,
                                         (z-a)*1000,(end-first)*1000,(end-first-z+a)*1000])
    table('Results/Oscillation/Transfer','from to signed_site Hz implementation matlab_on_ms source_event_ms first_tick_start_ms relative_ticks matlab_duration_ms applied_duration_ms delta_duration_ms',transfer)
    table('Results/Oscillation/Timing','id Hz implementation matlab_count cpp_count common_events max_event_error_ms beyond_quarter_ms max_abs_au rms_au time_max_ms',curves)
    for hz in b['hz']:
        part=[r for r in curves if r[1]==hz]
        link=[r for r in transfer if r[3]==hz]
        summary.append([hz,1000/hz,sum(r[3]==r[4] for r in part),max(r[6] for r in part),
                        sum(r[7] for r in part),max(r[8] for r in part),max(abs(r[-1]) for r in link)])
    table('Convergence/Oscillation','Hz step_ms same_count_of_8 worst_common_event_ms beyond_quarter_ms worst_potential_au worst_first_duration_ms',summary)
    print(*summary,sep='\n')

if __name__=='__main__':report(Path(sys.argv[1]))
