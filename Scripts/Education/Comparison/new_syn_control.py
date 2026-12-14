"""Directly compare LTZone with its input by disabling only generator integration."""
from new_syn_results import matlab,events
from new_syn import setup,capture,out,spec,folder,table,np,Path,sys,hashlib


def run(exe,base):
    base.mkdir()
    rows=[]
    for hz in spec['unfiltered']['Hz']:
        for trial in range(1,spec['repeat']+1):
            d=base/str(hz)/str(trial)
            setup(d,hz,control=True)
            data=capture(exe,d,round(hz*spec['duration_s']),in_memory=True)
            saved={k:v[:,0] for k,v in data.items() if not k.startswith('External') or k.endswith('.Output')}
            h=hashlib.sha256()
            for k,v in sorted(saved.items()):h.update(k.encode()+b'\0'+v.tobytes())
            if trial==1:
                first=h.hexdigest()
                np.savez_compressed(out/f'control-{hz}.npz',**saved)
            else:assert h.hexdigest()==first
            rows.append([hz,trial,len(saved),len(saved['tick']),first,hashlib.sha256(exe.read_bytes()).hexdigest()])
            print(hz,trial,flush=True)
    table(folder+'/Control-Runs','Hz trial signals samples sha256 console_sha256',rows)


def check():
    rows=[]
    start,=events(*matlab('Distal',1))
    for hz in spec['unfiltered']['Hz']:
        a=dict(np.load(out/f'control-{hz}.npz'))
        idx=np.flatnonzero(a['PGenerator.Output'])
        assert np.array_equal(idx,np.arange(hz//10,hz//10+hz//1000))
        baseline=dict(np.load(out/f'pulse-{hz}.npz')) if hz in spec['Hz'] else None
        for ns in [1,3]:
            prefix=f'NExternal{ns}.'
            u=a[prefix+'LTZone.OutputPotential']
            v=sum(a[prefix+f'Soma{i}.{s}Channel.Output'] for i in range(1,ns+1) for s in ['Exc','Inh'])/ns
            assert np.max(abs(u-v))<1e-14
            if baseline:
                for k,x in a.items():
                    if k.startswith(prefix+'Soma'):assert np.array_equal(x,baseline[k])
            t,y=matlab(f'Fig6_S{ns}D0/CSNM LTZone',2)
            offset=np.arange(1,hz//10+1)/hz
            z=u[idx[0]:]
            ref=a[f'External{ns}.Output'][idx[0]:]
            m=np.interp(offset,t-start,y)
            for pair,x,r in [('native-MATLAB',z,m),('native-reference',z,ref),('reference-MATLAB',ref,m)]:
                diff=abs(x-r)
                rows.append([hz,ns,pair,x.max(),r.max(),1000*offset[x.argmax()],1000*offset[r.argmax()],
                             diff.max(),np.sqrt(np.mean(diff**2)),diff.max()<=.0005])
    return rows


if __name__=='__main__':
    if sys.argv[1:]:run(*[Path(p).resolve() for p in sys.argv[1:]])
    table(folder+'/Control','Hz Ns pair peak_au ref_peak_au time_ms ref_time_ms max_au rms_au pass',check())
