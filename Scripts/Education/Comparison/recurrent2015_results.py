"""Paired open and closed circuits in the actual 2015 revision."""
from recurrent2015 import folder,spec
from recurrent_results import read_rows,assess,compare,events,measured,checksum,table,Run,digest,freq,np,json,sys,Path,root
from matlab_results import discover

def analyze(base):
    signals=[];settings=[];observations={};sizes=[]
    for src in read_rows(root/'MATLAB/Sources2015.csv'):
        assert digest(base/'NeuroMatlab'/src['model'])==src['sha256']
    for run in discover(base):
        manifest=run.verify()
        assert all(r[-1] for r in manifest)
        signals.extend(manifest)
        for rep,d in enumerate(run.folders,1):
            params,=read_rows(d/'settings.csv')
            m=read_rows(d/'masks.csv')
            assert m==read_rows(run.folders[0]/'masks.csv')
            info=json.loads(params['Metadata'])
            assert info['Type']=='Variable-Step' and info['Solver']=='ode45'
            tol=run.mode.endswith('_tol')
            assert float(params['RelTol'])==(1.e-7 if tol else 1.e-3)
            p=next(float(r['Value']) for r in m if r['Mask']=='P1')
            settings.append([run.key,rep,params['Version'],params['Solver'],info['MaxStepSize'],
                             params['RelTol'],p,digest(d/'masks.csv'),len(manifest)])
        if run.base.name=='211':
            if run.mode=='A':continue
            k=int(run.mode[-1])
            front,=events(*run.read('Two-output Pulse Generator'+('2' if k<2 else ''),2-k%2))
            assert abs(front-.5)<1.e-10
            for n in [1,2,3,4,6]:
                cell='Size'+(str(n) if n>1 else '')+' Cell'
                ev=events(*run.read(cell,2))-front
                ev=ev[(ev>=0)&(ev<.25)]
                sizes.append([run.key,'SizeD'+str(k),'L'+str(n),len(ev),';'.join('%.11g'%q for q in ev*1000)])
            continue
        assert run.base.name=='216'
        assert p==(200 if run.mode=='A' else 35 if 'T35' in run.mode else 20)
        t,u=run.read('Two-output Pulse Generator')
        on,off=measured(t,u)
        assert np.allclose(on,np.arange(150,1000,p)*.001,rtol=0,atol=1.e-10)
        assert np.allclose(off-on,.001,rtol=0,atol=1.e-10)
        if 'open' in run.mode:
            ret=[r for r in m if r['Mask']=='ksi']
            assert len(ret)==2 and all(r['Block'].endswith('/Synapse3') and float(r['Value'])==0 for r in ret)
        for uid,block in [('Motor','Size3 Cell'),('Renshaw','Simple Cell')]:
            for k in [0,1]:
                a=events(*run.read(block+str(k or '')))
                assert np.all(a>=on[0])
                ev=a[a<1-1.e-10]-on[0]
                if 'open' in run.mode:
                    if k==0:first=ev
                    else:assert np.array_equal(first,ev)
                else:observations[int(p),k,tol,uid]=(ev,run.key,on,off)
    assert (len(signals),len(settings),len(sizes))==(99,24,20)
    table('MATLAB/Direct/CEUR-Repeat','series signal bytes first_sha256 second_sha256 identical',signals)
    table('MATLAB/Direct/CEUR-Solver','series repeat version solver max_step_s rel_tol period1_ms mask_sha256 signals',settings)
    table('Results/Recurrent2015/Sizes','series group cell count matlab_events_ms',sizes)
    rows=read_rows(folder/'Repeat.csv')
    hashes={(r['group'],r['cell'],int(r['Hz']),int(r['trial'])):r['numeric_sha256'] for r in rows}
    assert len(rows)==len(hashes)==48
    summary=[];spikes=[];records=[];levels=[];arrivals=[]
    def add(period,k,method,hz,uid,ev):
        for i,s in enumerate(ev):spikes.append([period,k,method,hz,uid,i+1,s*1000])
        summary.append([period,k,method,hz,uid,len(ev),ev[0]*1000,ev[-1]*1000])
    for b in json.loads(spec.read_text())['batches']:
        p=b['period_ms'];k=b['return_ksi'];name=b['group']
        for uid in ['Motor','Renshaw']:
            for tol in ([False,True] if p==20 else [p==35]):
                ev,key,on,off=observations[p,k,tol,uid]
                add(p,k,'2015 ode45 '+('tight' if tol else 'default'),0,uid,ev)
                for hz in b['hz']:
                    with np.load(folder/f'{name}-{uid}-{hz}.npz') as x:
                        assert hashes[name,uid,hz,1]==hashes[name,uid,hz,2]==checksum(x)
                        t=x['end_s'];a,z=measured(t,x['input'])
                        err=max(max(abs(a-1/hz-on)),max(abs(z-1/hz-off)))
                        assert err<1.e-10
                        if uid=='Motor':arrivals.append([key,name,hz,len(on),on[0],err])
                        for impl,flag,offset,lev in [('PulseLib',x['on_s']>=0,x['on_s'],x['level']),
                                                     ('NArticleNeuron',x['ref_event']>0,x['ref_offset_s'],x['ref_level'])]:
                            v=t[flag]-1/hz+offset[flag]
                            assert np.all(v>=on[0])
                            v=v[v<1-1.e-10]-on[0]
                            records.append(assess(compare(key,name,uid,on[0],hz,impl,ev,v)))
                            if tol or p==200:
                                add(p,k,'2015 '+impl,hz,uid,v)
                                levels.append([name,uid,hz,impl,len(v),len(events(t,lev))])
    assert len(records)==64
    table('Results/Recurrent2015/Comparison',freq.header+' pass_events',records)
    table('Results/Recurrent2015/Inputs','series group Hz count start_s max_edge_error_s',arrivals)
    table('Results/Recurrent2015/Spikes','period_ms return_ksi method Hz cell index from_input_ms',spikes)
    table('Results/Recurrent2015/Summary','period_ms return_ksi method Hz cell count first_ms last_ms',summary)
    table('Results/Recurrent2015/Levels','group cell Hz implementation localized level_rises',levels)
    print(len(records),'comparisons,',len(spikes),'events,',len(signals),'identical 2015 signal pairs')

if __name__=='__main__':analyze(Path(sys.argv[1]))
