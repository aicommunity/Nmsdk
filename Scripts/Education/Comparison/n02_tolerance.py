"""Sensitivity of the N02 comparisons to just one Simulink solver option."""
from campaign import sys,csv,json,Path,np,table
from matlab_results import digest,Run,events,compare
import n02_dendrites as dend
import n02_frequency as freq

def run(base,tighter):
    manifest=[];settings=[];models={}
    for mid in ['007','008','009','010']:
        f=Run(tighter/mid,'A_tol',0)
        old=Run(base/mid,'A',0)
        assert f.ports==old.ports and f.model==old.model
        sig=f.verify()
        assert all(r[-1] for r in sig)
        manifest.extend(sig)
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
    table('MATLAB/Direct/N02-Repeat','series signal bytes first_sha256 second_sha256 identical',manifest)
    table('MATLAB/Direct/N02-Solver','series file repeat version solver max_step_s original_rel_tol control_rel_tol matching_mask_sha256 signals',settings)
    rows=[];shift=[]
    for b in json.loads(freq.description.read_text())['batches']:
        old,f=models[b['source']]
        t,p=f.read('Two-output Pulse Generator',b['port'])
        on=events(t,p);off=events(t,-p,-.5)
        assert np.allclose(off-on,.001,rtol=0,atol=1.e-10)
        for c in b['cases']:
            ev=events(*f.read(c['cell']))
            a=events(*old.read(c['cell']))
            ev=ev[ev<1];a=a[a<1]
            shift.append(compare(f.key,b['group'],c['cell'],on[0],0,'ode45 tight',a,ev))
            for hz in b['hz']:
                path=freq.out/f"{b['group']}-{c['id']}-{hz}.csv.gz"
                x=np.loadtxt(path,delimiter=',',skiprows=1)
                t=x[:,0]
                assert np.allclose(events(t,x[:,1])-1/hz,on,rtol=0,atol=1.e-10)
                assert np.allclose(events(t,-x[:,1],-.5)-1/hz,off,rtol=0,atol=1.e-10)
                flag=x[:,5]>0
                for impl,v in [('PulseLib',events(t,x[:,3])),('NArticleNeuron',t[flag]-1/hz+x[flag,6])]:
                    rows.append(compare(f.key,b['group'],c['cell'],on[0],hz,impl,ev,v[v<1]))
    table('Results/N02-frequency/Tolerance',freq.header,rows)
    table('Results/N02-frequency/Solver-Effect',freq.header.replace('cpp_','control_').replace('control_Hz','fixed_Hz'),shift)
    records=[]
    for b in json.loads(dend.spec.read_text())['batches']:
        old,f=models[b['source']]
        for c in b['cases']:
            dend.validate_inputs(f,c)
            for hz in b['hz']:
                path=dend.out/f"{b['group']}-{c['id']}-{hz}.csv.gz"
                x=np.loadtxt(path,delimiter=',',skiprows=1)
                records.extend(dend.compared(f.key,c,hz,x,f.read(c['cell'],3)))
    table('Results/N02-dendrites/Tolerance',dend.header,records)
    print('verified',len(manifest),'pairs of signals,',len(rows),'frequency and',len(records),'potential comparisons')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
