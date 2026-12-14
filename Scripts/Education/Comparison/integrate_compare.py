"""Paired and isolated pulse comparison with the same Simulink solver settings."""
from integrate_replay import (readrows,out,pair,np,hashlib,plan,table,folder,integrate,cells,
                              labels,charge,exact)
from pathlib import Path
import gzip,sys


def archive(paired,single):
    records=[]
    for mode,d in [('pair',paired),('single',single)]:
        path=out/mode
        path.mkdir(exist_ok=True)
        for signal in ('Stimulus','Synapse','IaF'):
            a,b=[(d/f'{signal}-{i}.csv').read_bytes() for i in [1,2]]
            assert a==b
            x=np.loadtxt(a.splitlines(),delimiter=',')
            assert x.shape[1]==2 and np.isfinite(x).all()
            if mode=='pair' and signal!='Synapse':
                old=np.loadtxt(pair/f'Dense/{signal}.csv.gz',delimiter=',')
                assert np.array_equal(old,x)
            (path/f'{signal}.csv.gz').write_bytes(gzip.compress(a,mtime=0))
            records.append([mode,signal,len(x),hashlib.sha256(a).hexdigest()])
        settings=(d/'settings.txt').read_text(encoding='utf-8')
        original=(pair/'Dense/settings.txt').read_text(encoding='utf-8')
        assert settings==original.replace('PhaseDelay=100','PhaseDelay=300' if mode=='single' else 'PhaseDelay=100')
        (path/'settings.txt').write_bytes(settings.encode())
    table(folder+'/Matlab-Runs','pattern signal samples both_sha256',records)


def load(mode):
    series={}
    for r in readrows(out/'Matlab-Runs.csv'):
        if r['pattern']!=mode:continue
        raw=gzip.decompress((out/mode/(r['signal']+'.csv.gz')).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==r['both_sha256']
        x=np.loadtxt(raw.splitlines(),delimiter=',')
        assert x.shape==(int(r['samples']),2)
        series[r['signal']]=x.T
    assert len(series)==3
    return series


def compare():
    runs=readrows(out/'Isolation-Runs.csv')
    records=[]
    response=[]
    synapses=[]
    for hz in [32000,64000,128000]:
        grid=np.arange(1,round(.4*hz)+1)/hz
        for mode in ('pair','single'):
            with np.load(out/f'Isolation-{hz}.npz') as raw:
                assert raw['columns'].tolist()==labels
                a=raw[mode]
                x=dict(zip(labels,a.T))
            matches=[r for r in runs if int(r['Hz'])==hz and r['pattern']==mode]
            assert sorted(r['trial'] for r in matches)==['1','2']
            assert all(hashlib.sha256(a.tobytes()).hexdigest()==r['numeric_sha256'] for r in matches)
            target=load(mode)
            ts,u=target['Stimulus']
            on=ts[1:][np.diff(u)>.5]
            edges=grid[np.diff(x['pulse'],prepend=0)>.5]-1/hz
            starts=[.1,.3] if mode=='pair' else [.3]
            assert len(edges)==len(on)==len(starts)
            assert np.allclose(edges,starts,rtol=0,atol=1e-12) and np.allclose(on,edges,rtol=0,atol=1e-12)
            assert sum(x['pulse'])==len(starts)*hz//1000 and sum(u)==len(starts)
            current=x['current']
            tsyn,im=target['Synapse']
            theory=np.array([charge(t,starts)[1] for t in tsyn])
            mid=grid-.5/hz
            assumed=np.array([charge(t,starts)[1] for t in mid])
            assert max(abs(assumed-current))<1e-21 and max(abs(im-theory))<1e-18
            assert np.array_equal(x['conductance']*plan['input']['SynapticInputCoeff'],current)
            # Sample by time without displacing either waveform.
            diff=np.interp(mid,tsyn,im)-current
            synapses.append([hz,mode,max(abs(im-theory)),max(abs(current-assumed)),
                             max(abs(diff)),np.sqrt(np.mean(diff**2)),sum(current)/hz,charge(.4,starts)[0]])
            t,v=target['IaF']
            levels={'MATLAB':np.interp(grid,t,v),'PulseLib':x['PulseLib'],'NArticleNeuron':x['NArticleNeuron']}
            spikes={'MATLAB':t[1:][np.diff(v)<-.02],'PulseLib':grid[x['level']>0],
                    'NArticleNeuron':(grid-1/hz+x['offset'])[x['event']>0]}
            assert all(len(e)==len(starts) for e in spikes.values())
            vgrid,_=integrate(x['current'],hz,cells['Matched'],True,True)
            assert np.array_equal(vgrid,x['PulseLib'])
            for k,c in cells.items():
                levels[k],spikes[k]=integrate(x['current'],hz,c)
                assert np.array_equal(levels[k],x[k])
            for k,y in levels.items():
                ev=spikes[k]
                late=ev[ev>=.3]
                theory=None
                if k in cells and mode=='pair' and len(ev):
                    theory=max(abs(ev-exact(cells[k])))*1000
                response.append([hz,mode,k,y[3*hz//10-1],len(ev),len(late),
                                 (late[0]-.3)*1000 if len(late) else None,theory,
                                 ';'.join(map(str,ev))])
            for k in ('PulseLib','NArticleNeuron','Matched','Rest'):
                y=levels[k]
                ref=levels['MATLAB']
                diff=abs(y-ref)
                e,f=spikes[k],spikes['MATLAB']
                delay=max(abs(e-f))*1000 if len(e)==len(f) else None
                records.append([hz,mode,k,len(f),len(e),delay,max(diff),np.sqrt(np.mean(diff**2))])
    return {'Current':('Hz pattern matlab_exact_max cpp_exact_max interpolated_max interpolated_rms cpp_integral exact_integral',synapses),
            'Isolation':('Hz pattern model before_300ms_au count_total count_late first_late_ms max_error_exact_ms events_s',response),
            'Isolation-MATLAB':('Hz pattern model count_matlab count_model max_delay_ms max_au rms_au',records)}


if __name__=='__main__':
    if len(sys.argv)>1:archive(*map(Path,sys.argv[1:]))
    for name,(header,rows) in compare().items():
        table(folder+'/'+name,header,rows)
