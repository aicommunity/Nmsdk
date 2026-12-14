"""Count and time errors for the N05 pairs and qualitative controls from Fig. 9."""
from recurrent_results import read_rows,table,np,root
from collections import defaultdict

def run():
    points=read_rows(root/'Results/2015/Raster-Positions.csv')
    checks=[];timing=[];counts=[];stats=defaultdict(list)
    for f in (20,50):
        def read(name):return np.array([float(r['x_px']) for r in points if r['figure']=='9' and r['trace']==f'{f}_{name}'])
        u=read('input')
        m=read('motor')
        span=(u[-1]-u[0])/(len(u)-1)
        ms=(m-u[0])/span*1000/f
        checks.append([f,len(u),len(m),span,ms[0],ms[-1],sum((ms>=0)&(ms<850)),*np.diff(ms)[:2],
                       np.median(np.diff(ms)[-4:]),';'.join('%.5g'%v for v in ms)])
    table('Results/2015/Figure9','frequency_Hz input_marks motor_marks pixel_period first_ms last_ms motor_first850ms first_gap_ms second_gap_ms median_last4_gaps_ms motor_marks_ms',checks)
    for sub in ['Recurrent','Recurrent2015']:
        data=read_rows(root/f'Results/{sub}/Comparison.csv')
        for r in data:
            t=np.fromstring(r['matlab_events_ms'],sep=';')
            u=np.fromstring(r['cpp_events_ms'],sep=';')
            m=min(len(t),len(u))
            err=np.abs(t[:m]-u[:m])
            # Diagnostic of by-index divergence. Do not realign later events.
            j=np.flatnonzero(err>.25)
            first=int(j[0]) if len(j) else m if len(t)!=len(u) else None
            timing.append([r['series'],r['group'],r['cell'],r['cpp_Hz'],r['implementation'],m,
                           None if first is None else first+1,t[first] if first is not None and first<len(t) else None,
                           u[first] if first is not None and first<len(u) else None,
                           'index drift' if len(j) else 'length' if len(t)!=len(u) else 'within 0.25 ms'])
            s=r['series']
            mode='fine' if 'fine' in s else 'tight' if 'tol' in s else 'default'
            key=(sub,r['group'].split('K')[0],mode,int(r['cpp_Hz']),r['implementation'])
            stats[key].append(r)
    for key,rs in sorted(stats.items()):
        def worst(k):return max(abs(float(r[k])) for r in rs if r[k])
        counts.append([*key,len(rs),sum(r['matlab_count']==r['cpp_count'] for r in rs),
                       sum(r['pass_events']=='True' for r in rs),worst('delta_first_ms'),worst('delta_frequency_pct')])
    table('Convergence/Recurrent','source group solver Hz method cases same_count pass_events max_first_ms max_frequency_pct',counts)
    table('Results/Recurrent/First-Divergence','series group cell Hz method comparable_indices first_outside_index matlab_ms cpp_ms reason',timing)
    print(len(timing),'paired traces',len(counts),'summaries')
if __name__=='__main__':run()
