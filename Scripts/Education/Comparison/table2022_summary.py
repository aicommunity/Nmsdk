"""Aggregate independent shape, spike and graph criteria by figure, method and profile."""
from table2022_results import rows,dest,cfg,table,result,np

def summarize():
    comparisons=rows(dest/'Comparison.csv')
    metrics=rows(dest/'Measurements.csv')
    graphs=rows(dest/'Graphs.csv')
    reports=[];deltas=[];counts=[];convergence=[]
    rates=cfg['rates_Hz']
    for profile in ['C2','C3']:
        for group in ('Fig5','Fig6','Fig7','Fig8'):
            records=[r for r in graphs if r['profile']==profile and r['group'].startswith(group)]
            assert len(records)=={'Fig5':2,'Fig6':16,'Fig7':10,'Fig8':8}[group]
            errors=[abs(float(r['delta'])) for r in records if r['delta']]
            assert len(errors)==len(records)
            reports.append([profile,group,records[0]['unit'],len(errors),max(errors),np.mean(errors),
                            sum(int(r['events']) for r in records)])
        for style in ['Euler','Midpoint']:
            for hz in rates:
                passed=[]
                for b in sorted({(r['group'],r['case']) for r in graphs if r['profile']==profile}):
                    methods=['IaF'] if b[1]=='IaF' else ['Bio','Bio2']
                    if style=='Midpoint':methods=[m+style for m in methods]
                    records=[r for r in comparisons if r['profile']==profile and int(r['Hz'])==hz and
                             (r['group'],r['case'])==b and r['right'] in ['Article',*methods] and
                             r['left'] in ['Article','MATLAB',*methods]]
                    assert len(records)==(3 if len(methods)==1 else 6)
                    a=all(r['response_pass']=='True' for r in records)
                    w=all(r['waveform_pass']=='True' for r in records)
                    passed.append([a,w,a and w])
                counts.append([profile,style,hz,len(passed),*np.sum(passed,axis=0)])
        for r in metrics:
            if r['profile']!=profile or r['implementation']=='MATLAB' or int(r['Hz'])==rates[0]:continue
            last=next(x for x in metrics if int(x['Hz'])*2==int(r['Hz']) and
                      all(x[k]==r[k] for k in ['profile','group','case','implementation']))
            def delta(key):return float(r[key])-float(last[key]) if r[key] and last[key] else None
            convergence.append([profile,r['group'],r['case'],r['implementation'],last['Hz'],r['Hz'],
                                delta('count'),delta('first_ms'),delta('frequency_Hz'),delta('peak_au')])
    for impl in ['MATLAB','Article','Bio','BioMidpoint','Bio2','Bio2Midpoint']:
        for hz in rates:
            records={r['profile']:r for r in metrics if r['case']=='CSNM' and r['implementation']==impl and int(r['Hz'])==hz}
            for factor,x,y in [('gain_off','C2','C2Swap'),('gain_on','C3Swap','C3'),
                               ('inhibition_0.3','C2','C3Swap'),('inhibition_1','C2Swap','C3')]:
                a,b=records[x],records[y]
                deltas.append([impl,hz,factor,x,y,a['count'],b['count'],a['first_ms'],b['first_ms'],
                               a['peak_au'],b['peak_au']])
    for stem,labels,data in [
        ('Summary','profile method Hz configurations response waveform both',counts),
        ('Factors','implementation Hz factor from to count_from count_to first_from_ms first_to_ms peak_from_au peak_to_au',deltas),
        ('ByFigure','profile figure unit configurations max_absolute mean_absolute total_events',reports),
        ('Convergence','profile group case implementation Hz1 Hz2 count_delta first_delta_ms frequency_delta_Hz peak_delta_au',convergence)]:
        table(result+'/'+stem,labels,data)
    for row in counts+reports:print(*row)

if __name__=='__main__':summarize()
