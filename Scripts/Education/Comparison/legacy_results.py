"""Recompute paired metrics from saved numeric series. No alignment by fitting."""
from campaign import np,table,root,csv
def records(name):
    with (root/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def report():
    d='Results/Legacy-Networks/'
    rows=records(d+'Measurements.csv')
    paired=[];conv=[];first=[];prev={};series=None
    for a,b in zip(rows[::2],rows[1::2]):
        key=[a[q] for q in ['group','Hz','cell']]
        assert key==[b[q] for q in ['group','Hz','cell']]
        assert a['implementation']=='PulseLib' and b['implementation']=='NArticleNeuron'
        group,rate,cell=key
        if series!=(group,rate):
            series=group,rate
            sample=np.genfromtxt(root/(d+f'{group}-{rate}.csv.gz'),delimiter=',',names=True)
            t=sample['end_from_edge_s']
            assert (np.diff(t)>0).all()
        def gap(prop):
            if a[prop] and b[prop]:return float(a[prop])-float(b[prop])
        def values(name):return sample[cell+'_'+name]
        def delta(name):return values(name)-values('ref_'+name)
        diff=delta('body_au')[t>0]
        ev=[np.array([float(v) for v in m['events_ms'].split(';') if v]) for m in (a,b)]
        maximum=np.max(np.abs(ev[0]-ev[1])) if len(ev[0])==len(ev[1]) and len(ev[0]) else None
        freq=100*gap('ISI_Hz')/float(b['ISI_Hz']) if a['ISI_Hz'] and b['ISI_Hz'] else None
        ok=gap('count')==0 and abs(gap('peak_au'))<=.0005 and (not len(ev[0]) or abs(gap('first_ms'))<=.25) and (freq is None or abs(freq)<=1)
        paired.append(key+[gap('count'),gap('first_ms'),freq,gap('peak_au'),max(abs(diff)),np.sqrt(np.mean(diff**2)),maximum,ok])
        for node,limit in [('Exc_S',1.e-15),('Inh_S',1.e-15),('dendrite_au',.0005),('body_au',.0005),('relay',.5)]:
            if cell+'_'+node not in sample.dtype.names:continue
            u=delta(node) if node!='relay' else values('relay')-values('ref_level')
            hit=np.flatnonzero((t>0)&(abs(u)>limit))
            first.append(key+[node,limit,1000*t[hit[0]] if len(hit) else None,u[hit[0]] if len(hit) else None,max(abs(u[t>0]))])
        for r in [a,b]:
            k=(group,cell,r['implementation'])
            if k in prev:
                last=prev[k]
                conv.append(key+[k[2],last['Hz']]+[float(r[p])-float(last[p]) if r[p] and last[p] else None for p in ['count','first_ms','peak_au','ISI_Hz']])
            prev[k]=r
    table(d+'Comparison','group Hz cell delta_count delta_first_ms delta_ISI_pct delta_peak_au max_abs_au rms_au max_paired_event_ms pass',paired)
    table(d+'FirstDifference','group Hz cell state threshold first_exceedance_end_ms difference max_abs',first)
    table('Convergence/Legacy-Networks','group Hz cell implementation previous_Hz delta_count delta_first_ms delta_peak_au delta_ISI_Hz',conv)
    print(len(paired),sum(int(r[-1]) for r in paired))
    measures=records('Results/2015/Measurements.csv')
    effects=[]
    for a in measures:
        if a['group']!='SizeD3' or a['implementation']!='PulseLib':continue
        b=next(v for v in measures if v['group']=='SizeD3Clip' and all(v[k]==a[k] for k in ['Hz','case','implementation']))
        effects.append([a['case'],a['Hz'],a['spikes'],b['spikes'],float(b['first_ms'])-float(a['first_ms']),
                        float(b['peak_au'])-float(a['peak_au']),float(b['events_ms'].split(';')[-1])-float(a['events_ms'].split(';')[-1])])
    table('Results/2015/Clipping','case Hz stock_count clipped_count delta_first_ms delta_peak_au delta_last_ms',effects)
if __name__=='__main__':report()
