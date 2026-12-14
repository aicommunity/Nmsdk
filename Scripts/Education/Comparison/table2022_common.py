"""One fixed C++ clock for both 2022 protocols, all 36 cells and both gain controls."""
from table2022_results import (dest,result,batches,cases,record,digest,rows,matlab,sim_case,
                               cpp_case,measure,compare,table,Path,np,hashlib,sys,cfg)
from itertools import combinations
from reference import published

# Scale in the raster used by reference.published, with dimensionless potential.
pixels={'Fig5':5580.,'Fig6':6496.,'Fig7':2710.,'Fig8':20.16}

target=result+'/Common64'
folder=dest/'Common64'
hz=64000

def collect(exe,work):
    folder.mkdir(exist_ok=True)
    records=[]
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    for b in batches:
        group=b['group']
        for trial in [1,2]:
            d=work/group/str(trial)
            a=record(d,b,hz,exe)
            row=[group,hz,trial,version,digest(a),len(a),len(a['clock'])]
            if trial==1:
                first=row
                np.savez_compressed(folder/(group+'.npz'),**a)
            else:
                if row[3:]!=first[3:]:raise ValueError((first,row))
            records.append(row)
            print(group,trial,len(a),flush=True)
    table(target+'/Runs','group Hz trial exe_sha256 sha256 signals samples',records)

def selected(c):
    return ['MATLAB','Article']+(['IaFMidpoint'] if c['Mode']==2 else ['BioMidpoint','Bio2Midpoint'])

def verify_runs(group,a,log):
    checks=[r for r in log if r['group']==group and int(r['Hz'])==hz]
    assert [r['trial'] for r in checks]==['1','2']
    assert all(r['sha256']==digest(a) and int(r['signals'])==len(a) and
               int(r['samples'])==len(a['clock']) for r in checks)
    return checks[0]['sha256']

def analyze():
    data=matlab()
    logs=rows(folder/'Runs.csv')
    curves=rows(dest/'Graphs.csv')
    assert len(logs)==18 and len(set(r['exe_sha256'] for r in logs))==1
    metrics=[];pairs=[];summary=[];checks=[];legacy=[];control=[]
    with np.load(dest/'Independent.npz') as raw:active=dict(raw)
    with np.load(dest/'Passive.npz') as raw:passive=dict(raw)
    ticks=np.arange(1,3201)/32.

    for b in batches:
        group=b['group']
        with np.load(folder/(group+'.npz')) as raw:a=dict(raw)
        sha=verify_runs(group,a,logs)
        old=dest/'Refinement'/f'{group}-{hz}.npz'
        if old.exists():
            with np.load(old) as raw:earlier=dict(raw)
            prior=verify_runs(group,earlier,rows(old.parent/'Runs.csv'))
            for k,v in earlier.items():np.testing.assert_array_equal(a[k],v)
            checks.append([group,len(earlier),prior,sha])
        for profile,c in cases(b):
            tag=[profile,group,c['id']]
            (line,graph),=[(i,r) for i,r in enumerate(curves,2) if [r[k] for k in ('profile','group','case')]==tag]
            signals={'MATLAB':sim_case(data,group,c,profile),**dict(cpp_case(a,hz,c,profile))}
            m={k:measure(group,v) for k,v in signals.items()}
            value=2 if graph['unit']=='ms' else 4
            assert float(graph['simulated'])==m['MATLAB'][value] and int(graph['events'])==m['MATLAB'][1]
            names=selected(c)
            unit=graph['unit']
            digitized=published(group,c['id'],c['Ns'],c['Nd'],c['Nsyn'])/(1 if unit=='ms' else 1000)
            assert digitized==float(graph['digitized'])
            for name in signals:
                v=m[name]
                delta=None if v[value] is None else v[value]-digitized
                offset=None if delta is None else delta*pixels[group[:4]]
                metrics.append(tag+[hz,name]+v+[unit,digitized,v[value],delta,offset,name in names])
                if name not in names:
                    cmp=compare(m['MATLAB'],v,signals['MATLAB'],signals[name],hz)
                    legacy.append(tag+[hz,'MATLAB',name]+cmp)
            key=group+'_'+profile+'_'+c['id']
            if group[:4] in ['Fig6','Fig7']:
                py,events=passive[key],np.array([])
            else:
                py,events=active[key+'_potential'],active[key+'_events_ms']
            for name in names:
                t,v,ev=signals[name]
                if name=='MATLAB':
                    sample=np.interp(ticks,t,v)
                else:
                    # Each Python timestamp coincides with every second C++ end time.
                    j=np.flatnonzero((t>1.e-8)&(t<=100+1.e-8))[1::2]
                    np.testing.assert_allclose(t[j],ticks,atol=1.e-8,rtol=0.)
                    sample=v[j]
                response=ev[(ev>=-1.e-8)&(ev<=100+1.e-8)]
                gap=max(abs(events-response),default=None) if len(events)==len(response) else None
                delta=sample-py
                control.append(tag+[name,len(events),len(response),gap,max(abs(delta)),np.sqrt(np.mean(delta**2))])
            start=len(pairs)+2
            for x,y in combinations(names,2):
                cmp=compare(m[x],m[y],signals[x],signals[y],hz)
                ev=[[float(t) for t in m[k][-1].split(';') if t] for k in [x,y]]
                gap=max((abs(t-u) for t,u in zip(*ev,strict=True)),default=None) if cmp[1]==0 else None
                pairs.append(tag+[hz,x,y]+cmp+[gap,cmp[-2] and (gap is None or gap<=cfg['criteria']['first_ms'])])
            sub=pairs[start-2:]
            maximum=max(r[12] for r in sub)
            event=max((r[-2] for r in sub if r[-2] is not None),default=None)
            summary.append(tag+[hz,c['Gain'],profile.startswith('C3'),m['MATLAB'][1],m['MATLAB'][2],
                          graph['unit'],graph['digitized'],graph['simulated'],graph['delta'],maximum,event,
                          all(r[-1] for r in sub),all(r[-3] for r in sub),line,start,len(pairs)+1])
    assert len(summary)==74 and len(checks)==3
    return metrics,pairs,summary,checks,legacy,control

def contrast(metrics):
    index={(r[0],r[1],r[2],r[4]):(i,r) for i,r in enumerate(metrics,2) if r[-1]}
    comparison=[]
    for (profile,g,uid,name),(i,a) in index.items():
        if profile!='C2':continue
        j,b=index['C3',g,uid,name]
        unit,target=a[12:14]
        assert [unit,target]==b[12:14]
        difference=abs(b[15])-abs(a[15])
        # Moving the digitized marker to the midpoint makes the two absolute errors equal.
        margin=abs((a[14]+b[14])/2-target)*pixels[g[:4]] if a[14]!=b[14] else 0
        comparison.append([g,uid,name,unit,target,a[14],b[14],a[15],b[15],difference,margin,i,j])
    assert len(comparison)==143
    return comparison

def report():
    fields='profile group case Hz '
    tables=[('Measurements',fields+'implementation pre_events count first_ms frequency_Hz peak_au peak_ms events_ms unit digitized measured delta delta_pixels selected'),
            ('Pairs',fields+'left right pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au rms_au first_gap_ms response_pass waveform_pass all_events_ms timing_response_pass'),
            ('Summary',fields+'Gain UseKsi matlab_count matlab_first_ms unit digitized simulated delta max_curve_au max_event_ms response_pass curve_pass graph_row pair_start pair_end'),
            ('Replay','group signals archived_subset_sha256 full_sha256'),
            ('Legacy',fields+'left right pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au rms_au first_gap_ms response_pass waveform_pass'),
            ('Control','profile group case implementation count_python count_other max_event_ms maximum_au rms_au')]
    for (name,header),items in zip(tables,analyze(),strict=True):
        assert all(len(r)==len(header.split()) for r in items)
        table(target+'/'+name,header,items)
        print(name,len(items))
        if name=='Measurements':
            table(target+'/Markers','group case implementation unit digitized C2 C3 delta_C2 delta_C3 advantage_C2 margin_pixels row_C2 row_C3',contrast(items))
        if name=='Summary':
            for p in ['C2','C3','C2Swap','C3Swap']:
                rec=[r for r in items if r[0]==p]
                print(p,len(rec),sum(r[14] for r in rec),sum(r[15] for r in rec),
                      max(r[12] for r in rec),max(r[13] or 0 for r in rec))

if __name__=='__main__':
    if len(sys.argv) not in (1,3):raise SystemExit('Expected no arguments or a console and new work directory')
    if len(sys.argv)==3:collect(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
    report()
