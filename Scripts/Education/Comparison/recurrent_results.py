"""Compare measured N05 edges. No time-warping, fitting or phase adjustment."""
from campaign import csv,sys,Path,root,table,np,json
from matlab_results import digest,Run,events,compare
from inertia_results import assess
from inertia import checksum
from recurrent import out,protocol
import n02_frequency as freq

def read_rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def control(base,mode,period):
    old=Run(base/('baseline1' if mode=='A' else 'legacy1')/'016',mode,0) if period!=35 else None
    target=Run(base/'n05tol/016',mode+'_tol',0)
    # The 35 ms control derives from the 50 Hz experiment by changing P1.
    source=old or Run(base/'legacy1/016',mode.replace('T35','50'),0)
    assert source.model==target.model and source.ports==target.ports
    manifest=target.verify()
    assert len(manifest)==6 and all(q[-1] for q in manifest)
    settings=[]
    for rep,(a,t) in enumerate(zip(source.folders,target.folders),1):
        m1=read_rows(a/'masks.csv');m2=read_rows(t/'masks.csv')
        if old is not None:assert digest(a/'masks.csv')==digest(t/'masks.csv')
        else:
            assert len(m1)==len(m2)
            diff,=[(v,w) for v,w in zip(m1,m2) if v!=w]
            assert diff[0]['Mask']==diff[1]['Mask']=='P1' and float(diff[0]['Value'])==20
        period_row,=[r for r in m2 if r['Mask']=='P1']
        assert float(period_row['Value'])==period
        if mode.endswith('_open'):
            ret=[r for r in m2 if r['Mask']=='ksi']
            assert len(ret)==2 and all(r['Block'].endswith('/Synapse3') and float(r['Value'])==0 for r in ret)
        s,=read_rows(t/'settings.csv');q,=read_rows(a/'settings.csv')
        assert all(q[k]==s[k] for k in s if k not in ('Mode','RelTol'))
        assert float(s['RelTol'])==1.e-7 and float(q['RelTol'])==1.e-3
        meta=json.loads(s['Metadata'])
        assert meta['Type']=='Variable-Step' and meta['Solver']=='ode45'
        settings.append([target.key,rep,s['Version'],s['Solver'],meta['MaxStepSize'],s['RelTol'],period,
                         source.key,old is not None,digest(t/'masks.csv'),len(manifest)])
    variants=[old,target] if old else [target]
    if period==20:
        fine=Run(base/'n05fine/016',mode+'_fine',0)
        assert fine.model==target.model and fine.ports==target.ports
        sig=fine.verify()
        assert len(sig)==6 and all(q[-1] for q in sig)
        manifest+=sig
        for rep,(prior,d) in enumerate(zip(target.folders,fine.folders),1):
            assert digest(d/'masks.csv')==digest(prior/'masks.csv')
            before,=read_rows(prior/'settings.csv');after,=read_rows(d/'settings.csv')
            assert all(before[k]==after[k] for k in before if k not in ('Mode','Metadata'))
            info=json.loads(after['Metadata'])
            assert info==dict(json.loads(before['Metadata']),MaxStepSize=1/32000)
            settings.append([fine.key,rep,after['Version'],after['Solver'],info['MaxStepSize'],after['RelTol'],period,
                             target.key,True,digest(d/'masks.csv'),len(sig)])
        variants.append(fine)
    return variants,manifest,settings

def measured(t,v):
    assert set(np.unique(v))=={0.,1.}
    return events(t,v),t[1:][(v[:-1]>.5)&(v[1:]<=.5)]

def analyze(base):
    records=[];signals=[];settings=[];controls={};levels=[];arrivals=[];spikes=[];summary=[]
    pairs=read_rows(out/'Repeat.csv')
    hashes={(r['group'],r['cell'],int(r['Hz']),int(r['trial'])):r['numeric_sha256'] for r in pairs}
    assert len(hashes)==len(pairs)==132
    trains={}
    def add(period,k,method,hz,cell,ev):
        key=period,k,method,hz,cell
        assert key not in trains and np.all(np.diff(ev)>0)
        trains[key]=ev
        for i,s in enumerate(ev):spikes.append([*key,i+1,s*1000])
    for b in json.loads(protocol.read_text())['batches']:
        mode=b['mode'];name=b['group'];period=b['period_ms'];k=b['return_ksi']
        if mode not in controls:
            controls[mode],manifest,solver=control(base,mode,period)
            signals+=manifest;settings+=solver
        for r in controls[mode]:
            tx,u=r.read('Two-output Pulse Generator')
            on,off=measured(tx,u)
            on=on[on<1-1.e-10];off=off[off<1-1.e-10]
            assert np.allclose(on,np.arange(150,1000,period)*.001,rtol=0,atol=1.e-10)
            assert np.allclose(off-on,.001,rtol=0,atol=1.e-10)
            def clip(y):return y[(y>=on[0]-1.e-10)&(y<1-1.e-10)]-on[0]
            for uid,block in [('Motor','Size3 Cell'),('Renshaw','Simple Cell')]:
                a=clip(events(*r.read(block+('1' if k==1 else ''))))
                if not k:assert np.array_equal(a,clip(events(*r.read(block+'1'))))
                add(period,k,'ode45 fine' if '_fine' in r.mode else 'ode45 tight' if '_tol' in r.mode else 'ode45 default',0,uid,a)
                for hz in b['hz']:
                    with np.load(out/f'{name}-{uid}-{hz}.npz') as x:
                        assert hashes[name,uid,hz,1]==hashes[name,uid,hz,2]==checksum(x)
                        t=x['end_s'];fronts,ends=measured(t,x['input'])
                        err=max(max(abs(fronts-1/hz-on)),max(abs(ends-1/hz-off)))
                        assert err<1.e-10
                        if uid=='Motor':arrivals.append([r.key,name,hz,len(on),on[0],err])
                        for impl,flag,offset,lev in [('PulseLib',x['on_s']>=0,x['on_s'],x['level']),
                                                     ('NArticleNeuron',x['ref_event']>0,x['ref_offset_s'],x['ref_level'])]:
                            v=clip(t[flag]-1/hz+offset[flag])
                            raw=clip(events(t,lev))
                            records.append(assess(compare(r.key,name,uid,on[0],hz,impl,a,v)))
                            if '_tol' in r.mode:
                                add(period,k,impl,hz,uid,v)
                                levels.append([name,uid,hz,impl,len(v),len(raw),len(v)-len(raw)])
    for key,ev in trains.items():
        p,k,m,h,cell=key
        if cell!='Motor':continue
        other=trains[p,k,m,h,'Renshaw']
        n=len(np.arange(150,1000,p))
        baseline=trains[p,0,m,h,'Motor']
        summary.append([p,k,m,h,n,len(ev),len(other),len(ev)/n,len(ev)/len(baseline),
                        1000*ev[0] if len(ev) else None,1000*ev[-1] if len(ev) else None])
    assert (len(records),len(signals),len(settings))==(288,48,16)
    table('Results/Recurrent/Comparison',freq.header+' pass_events',records)
    table('Results/Recurrent/Levels','group cell Hz implementation localized level_rises difference',levels)
    table('Results/Recurrent/Inputs','series group Hz count start_s max_edge_error_s',arrivals)
    table('Results/Recurrent/Spikes','period_ms return_ksi method Hz cell index from_input_ms',spikes)
    table('Results/Recurrent/Summary','period_ms return_ksi method Hz inputs motor renshaw per_input relative_to_open first_ms last_ms',summary)
    table('MATLAB/Direct/N05-Repeat','series signal bytes first_sha256 second_sha256 identical',signals)
    table('MATLAB/Direct/N05-Solver','series repeat version solver max_step_s rel_tol period_ms baseline same_masks mask_sha256 signals',settings)
    print(len(records),'comparisons,',len(spikes),'events,',len(signals),'identical N05 signal pairs')
if __name__=='__main__':analyze(Path(sys.argv[1]))
