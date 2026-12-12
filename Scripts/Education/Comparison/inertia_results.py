"""Pair measured fronts with separate named Simulink runs, including tolerance controls."""
from inertia import out,protocol,json,sys,Path,Run,events,csv,np,table,digest,compare,freq,checksum

def verify(old,tight,signals,settings):
    assert old.model==tight.model and old.ports==tight.ports
    obs=tight.verify()
    assert all(r[-1] for r in obs)
    signals.extend(obs)
    for rep,(a,t) in enumerate(zip(old.folders,tight.folders),1):
        assert digest(a/'masks.csv')==digest(t/'masks.csv')
        def params(d):
            with (d/'settings.csv').open(encoding='utf-8-sig') as f:
                row,=list(csv.DictReader(f))
            return row
        before=params(a);after=params(t)
        assert all(before[k]==after[k] for k in before if k not in ('Mode','RelTol'))
        assert float(before['RelTol'])==1e-3 and float(after['RelTol'])==1e-7
        solver=json.loads(after['Metadata'])
        assert solver['Solver']=='ode45' and solver['Type']=='Variable-Step'
        settings.append([tight.key,tight.model,rep,after['Version'],solver['Solver'],solver['MaxStepSize'],
                         before['RelTol'],after['RelTol'],digest(t/'masks.csv'),len(obs)])

def assess(row):
    d=row[10];pct=row[13]
    return row+[row[6]==row[7] and (d is None or abs(d)<=.25) and (pct is None or abs(pct)<=1)]

def analyze(base):
    records=[];signals=[];settings=[];effect=[];levels=[];wave=[];inputs=[]
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as f:
        hashes={(r['group'],r['cell'],int(r['Hz']),int(r['trial'])):r['numeric_sha256'] for r in csv.DictReader(f)}
    for b in json.loads(protocol.read_text())['batches']:
        group=b['group'];kind=b['kind'];model=b['source'];mode=b['mode']
        old=Run(base/('baseline1' if mode=='A' else 'legacy1')/model,mode,0)
        variants=[old]
        if kind!='size':
            tight=Run(base/('n03tol' if kind=='capacity' else 'n02tol')/model,mode+'_tol',0)
            variants.append(tight)
            if kind=='capacity':verify(old,tight,signals,settings)
        gen='Two-output Pulse Generator'+('2' if group in ['SizeD0','SizeD1'] else '')
        cellport=2 if kind=='size' else 1
        for r in variants:
            tx,amp=r.read(gen,b['port'])
            assert set(np.unique(amp))=={0.,1.},(group,amp.min(),amp.max())
            on=events(tx,amp)
            off=tx[1:][(amp[:-1]>.5)&(amp[1:]<=.5)]
            stop=b['stop_s']
            on=on[on<stop-1.e-10];off=off[off<stop-1.e-10]
            assert len(on) and np.allclose(off-on,.001,rtol=0,atol=1.e-10),(group,len(on),on[:3],off[:3])
            start=on[0]
            def within(y):return y[(y>=start)&(y<stop)]-start
            for c in b['cases']:
                uid=c['id'];cell=c['cell']
                ev=within(events(*r.read(cell,cellport)))
                if r!=old:
                    prev=within(events(*old.read(cell,cellport)))
                    effect.append(compare(r.key,group,cell,start,0,'ode45 tight',prev,ev))
                if kind=='capacity':u,w=r.read(cell,3)
                for hz in b['hz']:
                    with np.load(out/f'{group}-{uid}-{hz}.npz') as x:
                        assert hashes[group,uid,hz,1]==hashes[group,uid,hz,2]==checksum(x)
                        t=x['end_s'];a=x['input']
                        assert set(np.unique(a))=={0.,1.}
                        fronts=events(t,a)-1/hz
                        ends=t[1:][(a[:-1]>.5)&(a[1:]<=.5)]-1/hz
                        assert len(fronts)==len(on) and len(ends)==len(off),(group,hz,fronts,on)
                        delta=max(max(abs(fronts-on)),max(abs(ends-off)))
                        assert delta<1.e-10,(group,hz,delta,fronts,on)
                        if c==b['cases'][0]:inputs.append([r.key,group,hz,len(on),start,delta])
                        onflag=x['on_s']>=0;ref=x['ref_event']>0
                        native=within(t[onflag]-1/hz+x['on_s'][onflag])
                        reference=within(t[ref]-1/hz+x['ref_offset_s'][ref])
                        for impl,y in [('PulseLib',native),('NArticleNeuron',reference)]:
                            row=assess(compare(r.key,group,uid,start,hz,impl,ev,y))
                            records.append(row)
                            if kind=='capacity':
                                part=(t>=start)&(t<stop)
                                calc=x['dendrite_au' if impl=='PulseLib' else 'ref_dendrite_au'][part]
                                obs=np.interp(t[part],u,w)
                                error=abs(calc-obs);peak=abs(calc.max()-obs.max())
                                wave.append([r.key,group,uid,hz,impl,obs.max(),calc.max(),peak,error.max(),
                                             np.sqrt(np.mean(error**2)),peak<=.0005,row[-1] and peak<=.0005])
                        if r==old:
                            levels.append([group,uid,hz,len(native),len(within(events(t,x['level']))),len(reference)])
    assert (len(records),len(hashes),len(wave),len(signals))==(304,192,96,30)
    table('Results/Inertia/Comparison',freq.header+' pass_events',records)
    table('Results/Inertia/Inputs','series group Hz count start_s max_edge_error_s',inputs)
    table('Results/Inertia/Levels','group cell Hz localized level_rises reference',levels)
    table('Results/Inertia/Dendrite','series group cell Hz implementation matlab_peak_au cpp_peak_au peak_error_au max_error_au rmse_au pass_peak pass_combined',wave)
    table('Results/Inertia/Solver-Effect',freq.header.replace('cpp_','control_').replace('control_Hz','fixed_Hz'),effect)
    table('MATLAB/Direct/N03-Repeat','series signal bytes first_sha256 second_sha256 identical',signals)
    table('MATLAB/Direct/N03-Solver','series file repeat version solver max_step_s original_rel_tol control_rel_tol matching_mask_sha256 signals',settings)
    from collections import defaultdict
    groups=defaultdict(list)
    for row in records:
        name='N02-size' if row[1].startswith('Size') else 'N02-frequency' if row[1].startswith('FF') else 'N03'
        groups[name,1.e-7 if 'tol' in row[0] else 1.e-3,row[4],row[5]].append(row)
    summary=[]
    for key,rows in sorted(groups.items()):
        def worst(i):return max(abs(q[i]) for q in rows if q[i] is not None)
        summary.append([*key,len(rows),sum(q[6]==q[7] for q in rows),sum(q[-1] for q in rows),
                        worst(10),worst(13),worst(14),sum(q[14] is not None for q in rows)])
    table('Convergence/Inertia','model reltol cpp_Hz implementation cases same_count pass_events max_first_ms max_frequency_pct max_event_delta_ms matched_nonempty_trains',summary)
    print(len(records),'comparisons,',len(effect),'solver controls,',len(signals),'identical N03 signal pairs')
if __name__=='__main__':analyze(Path(sys.argv[1]))
