"""Audit solver changes and compare autonomous timing and the visible filter."""
from pacemaker import *
import inertia
from matlab_results import store,dest

def controls(base,tighter):
    manifest=[];settings=[];models={}
    for mid in ['006','012','013','014']:
        f=Run(tighter/mid,'A_tol',0)
        old=Run(base/mid,'A',0)
        assert f.ports==old.ports and f.model==old.model
        for model in (old,f):
            sig=model.verify()
            assert all(r[-1] for r in sig)
            if model is f:manifest.extend(sig)
            for _,key,*_ in sig:
                path=model.folders[0]/(key+'.csv')
                data=np.loadtxt(path,delimiter=',',ndmin=2)
                assert np.isfinite(data).all() and np.all(np.diff(data[:,0])>=0)
                store(path,dest/'Signals'/model.key/(path.name+'.gz'))
        for rep,d in enumerate(f.folders):
            assert digest(d/'masks.csv')==digest(old.folders[rep]/'masks.csv')
            def params(p):
                row,=list(csv.DictReader((p/'settings.csv').open(encoding='utf-8-sig')))
                return row
            s=params(d);prev=params(old.folders[rep])
            assert all(s[k]==prev[k] for k in s if k not in ('Mode','RelTol'))
            assert s['Mode']=='A_tol' and float(s['RelTol'])==1e-7 and float(prev['RelTol'])==1e-3
            info=json.loads(s['Metadata'])
            assert info['Solver']=='ode45' and info['Type']=='Variable-Step'
            settings.append([f.key,f.model,rep+1,s['Version'],info['Solver'],info['MaxStepSize'],prev['RelTol'],s['RelTol'],digest(d/'masks.csv'),len(sig)])
        models[mid]=old,f
    table('MATLAB/Direct/Special-Repeat','series signal bytes first_sha256 second_sha256 identical',manifest)
    table('MATLAB/Direct/Special-Solver','series file repeat version solver max_step_s original_rel_tol control_rel_tol matching_mask_sha256 signals',settings)
    print(len(manifest),'pairs of repeated control signals')
    return models

def relay_events(data,hz):
    t=data['end_s']
    mask=data['on_s']>=0
    ref=data['ref_event']>0
    return (t[mask]-1/hz+data['on_s'][mask],t[ref]-1/hz+data['ref_offset_s'][ref])

def solver_effect(models):
    rows=[]
    for mid,(original,tight) in models.items():
        for p in original.ports:
            cell=p['block'].partition('/')[2].strip()
            port=int(p['port'])
            if 'Cell' not in cell or port!=(2 if mid in ['013','014'] else 1):continue
            if not (original.folders[0]/(p['key']+'.csv')).exists():continue
            t,v=original.read(cell,port)
            y,w=tight.read(cell,port)
            assert t[-1]==y[-1] and np.all(v[v>.5]==1) and np.all(w[w>.5]==1)
            rows.append(compare(tight.key,Path(original.model).stem,cell,0,0,'ode45 tight',events(t,v),events(y,w)))
    table('MATLAB/Direct/Special-Effect',freq.header.replace('matlab_front_s','origin_s').replace('cpp_','control_').replace('control_Hz','fixed_Hz'),rows)
    assert len(rows)==18,len(rows)

def check_traces():
    for folder in [out,out/'Automatic',out/'Additive']:
        rows=list(csv.DictReader((folder/'Repeat.csv').open(encoding='utf-8-sig')))
        assert len(rows)==(24 if folder.name=='Additive' else 54)
        keys=set()
        for row in rows:
            name='{}-{}-{}.npz'.format(row['group'],row['cell'],row['Hz'])
            assert (name,row['trial']) not in keys
            keys.add((name,row['trial']))
            with np.load(folder/name) as data:
                assert inertia.checksum(data)==row['numeric_sha256']
        assert all((name,trial) in keys for name,_ in keys for trial in ['1','2'])

def metrics(models):
    solver_effect(models)
    check_traces()
    summed=[]
    records=[];channels=[];low=[];auto=[]
    for model in models['013']:
        for g in ['Two-output Pulse Generator','Two-output Pulse Generator1']:
            for port in [1,2]:
                t,x=model.read(g,port)
                assert not x.any() and t[0]==0 and t[-1]==.5
        for b in json.loads(protocol.read_text())['batches']:
            for c in b['cases']:
                uid=c['id']
                tm,v=model.read(c['cell'],2)
                mat=events(tm,v)
                assert tm[0]==0 and tm[-1]==b['stop_s'] and np.all(v[v>.5]==1)
                for hz in b['hz']:
                    name=f"{b['group']}-{uid}-{hz}.npz"
                    with np.load(out/name) as data:
                        t=data['end_s']
                        a,r=relay_events(data,hz)
                        if model.mode=='A':
                            err=np.abs(data['ref_channels']-data['channels'])
                            channels.append([uid,hz,err.max(),np.sqrt(np.mean(err**2)),1000*max(abs(a-r)) if len(a)==len(r) else None])
                            if c['Ns']>1:
                                with np.load(out/'Automatic'/name) as z:
                                    f,q=relay_events(z,hz)
                                    assert np.array_equal(q,r)
                                    k=-np.expm1(-1/(hz*.01))
                                    auto.append([uid,hz,z['channels'][0,4]/k,data['channels'][0,4]/k,
                                                 f[0]*1000,a[0]*1000,r[0]*1000,len(f),len(a),len(r)])
                        if c['Ns']>1:
                            with np.load(out/'Additive'/name) as z:
                                add,q=relay_events(z,hz)
                                assert np.array_equal(q,r)
                                expected=-np.expm1(-1/(hz*.01))
                                assert abs(z['channels'][0,4]/expected+1)<1e-12
                                row=compare(model.key,b['group'],c['cell'],0,hz,'PulseLib sum',mat,add)
                                assert row[6]==row[7] and abs(row[10])<=.25 and abs(row[13])<=1
                                summed.append(row+[np.max(abs(z['ref_channels']-z['channels'])),max(abs(add-r))*1000])
                        # Compare at native Simulink observation times. Do not interpolate
                        # across either side of a discontinuity of the visual port.
                        indices=np.searchsorted(t,tm)
                        inside=(indices>0)&(indices<t.size)&(v<.5)
                        for i,impl,ev,key in [(0,'PulseLib',a,''),(1,'NArticleNeuron',r,'ref_')]:
                            row=compare(model.key,b['group'],c['cell'],0,hz,impl,mat,ev)
                            passed=row[6]==row[7] and abs(row[10])<=.25 and abs(row[13])<=1
                            records.append(row+[passed])
                            j=indices[inside]
                            off=(data[key+'level'][j]==0)&(data[key+'level'][j-1]==0)
                            j=j[off]
                            ti=tm[inside][off]
                            y=data[key+'filter_au']
                            delta=np.interp(ti,t,y)-v[inside][off]
                            low.append([model.key,uid,hz,impl,len(tm),len(j),max(abs(delta)),np.sqrt(np.mean(delta**2)),
                                        ti[np.argmax(abs(delta))]])
    table('Results/Pacemaker/Comparison',freq.header.replace('matlab_front_s','origin_s')+' timing_pass',records)
    table('Results/Pacemaker/Filter','series cell Hz implementation visual_samples comparable_samples max_abs_au rms_au time_max_s',low)
    table('Results/Pacemaker/Channels','cell Hz max_channel_abs_au rms_channels_au max_onset_difference_ms',channels)
    table('Results/Pacemaker/AdditiveComparison',freq.header.replace('matlab_front_s','origin_s')+' max_channel_vs_ref_au max_onset_vs_ref_ms',summed)
    table('Results/Pacemaker/Structure','cell Hz inferred_auto_source inferred_manual_source auto_first_ms manual_first_ms reference_first_ms auto_count manual_count reference_count',auto)
    for model in models['013']:
        for hz in (8000,16000,32000):
            rows=[r for r in records if r[0]==model.key and r[4]==hz]
            print(model.key,hz,sum(r[-1] for r in rows),len(rows),max(abs(r[10]) for r in rows),max(abs(r[13]) for r in rows))
    assert len(records)==108 and len(channels)==27 and len(auto)==9
    assert all(r[-1] for r in records if r[4]==32000 and r[0]=='013-A_tol-0')

if __name__=='__main__':
    base=Path(sys.argv[1])
    metrics(controls(base/'baseline1',base/'n02special'))
