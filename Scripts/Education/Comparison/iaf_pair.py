"""Compare both resets against the repeated iaf_pair.m runs, with no phase adjustment."""
from coarse_gui import Path,execute,inspect,sys,samples,np,digest,shutil,table,out,prefix
from coarse_response import events,peak,exact,threshold
import gzip

def run(folder,app,dest):
    dest.mkdir(parents=True)
    target=out/'Sampling/Pair'
    target.mkdir(exist_ok=True)
    files=[]
    def series(label,a,trial):
        path=target/f'{label}.csv.gz'
        if trial==1:
            with path.open('wb') as fp,gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as z:
                np.savetxt(z,a,fmt='%.17g',delimiter=',')
        assert np.array_equal(a,np.loadtxt(path,delimiter=','))
        files.append([label,trial,len(a),digest(path)])
    shutil.copyfile(folder/'settings.txt',target/'settings.txt')
    for trial in (1,2):
        for name in ('Stimulus','IaF'):
            a=np.loadtxt(folder/f'{name}-{trial}.csv',delimiter=',')
            series(name,a,trial)
            if name=='Stimulus':front=events(*a.T)
            else:t,v=a.T
    assert np.allclose(front,[.1,.3],rtol=0,atol=1e-10)
    spikes=t[1:][np.diff(v)<-.02]
    assert len(spikes)==2
    controls=[]
    v0,m0=-.1,0.
    last=0.
    for j,f in enumerate(front):
        u,m=exact(v0,m0,0,.005,f-last)
        u,m=exact(u,m,1,.001,.001)
        lo,hi=0.,.004
        assert u<threshold<exact(u,m,0,.005,hi)[0]
        for _ in range(60):
            q=(lo+hi)/2
            if exact(u,m,0,.005,q)[0]<threshold:lo=q
            else:hi=q
        last=f+.001+hi
        m0=exact(u,m,0,.005,hi)[1]
        controls.append([j+1,f,(spikes[j]-f)*1000,(.001+hi)*1000,(spikes[j]-last)*1000])
    table(prefix+'Pair/Analytic','pulse input_s matlab_ms exact_ms error_ms',controls)
    clocks=[]
    rows=[]
    for hz in [2000,4000,8000,16000,32000]:
        for trial in (1,2):
            d=dest/f'{hz}-{trial}'
            shutil.copytree(samples/'ModelComparison/IaFMidpoint',d)
            p=d/'project.ini'
            assert p.read_bytes().count(b'>8000<')==2
            p.write_bytes(p.read_bytes().replace(b'>8000<',f'>{hz}<'.encode()))
            inspect(d)
            execute(app,d,['-s','-t','0.4','-x'],d/'run.log')
            def signal(key):
                file,=d.rglob(key+'.txt')
                return np.loadtxt(file)[:,2:]
            x=np.column_stack([signal(k) for k in ['PGenerator.Output','NIaF.LTZone.OutputPotential','NIaF.LTZone.Output','IaF.Output']])
            clock=np.loadtxt(next(d.rglob('PGenerator.Output.txt')))[:,1]
            tick=(1000000//hz)*1e-6
            assert np.allclose(clock,np.arange(len(x))*tick,atol=1.e-10,rtol=0)
            assert clock[-1]<.4<=clock[-1]+tick+1.e-10
            series(str(hz),x,trial)
        starts=np.flatnonzero(np.diff(x[:,0],prepend=0)>.5)
        assert len(starts)==2 and starts[1]-starts[0]==hz//5
        assert starts[1]+hz//10<=len(x)
        clocks.append([hz,len(x),tick,*starts,*clock[starts],*(starts/hz)])
        assert x[:,0].sum()==2*hz//1000
        for impl,col in [('PulseLib',1),('NArticleNeuron',3)]:
            indices=np.flatnonzero(np.diff(x[:,2],prepend=0)>.5) if col==1 else np.flatnonzero(x[:,4])
            assert len(indices)==2
            for j,i in enumerate(starts):
                ms=(t-front[j])*1000
                m,mt=peak(ms,v,5)
                clk=(np.arange(len(x))+1-i)*1000/hz
                c,ct=peak(clk,x[:,col],5)
                lag=(indices[j]-i)*1000/hz+(1000/hz if col==1 else x[indices[j],5]*1000)
                ref=(spikes[j]-front[j])*1000
                assert 0<lag<100 and 0<ref<100
                diff=x[:,col]-np.interp(clk,ms,v)
                diff=diff[(clk>0)&(clk<=100)]
                rows.append([hz,impl,j+1,ref,lag,lag-ref,m,c,c-m,mt,ct,np.max(abs(diff)),np.sqrt(np.mean(diff**2)),abs(lag-ref)<=.25 and abs(c-m)<=.0005])
    table(prefix+'Pair/Clock','Hz samples clock_tick_s tick1 tick2 clock1_s clock2_s integration1_s integration2_s',clocks)
    table(prefix+'Pair/Comparison','Hz model pulse matlab_ms cpp_ms error_ms matlab_peak_au cpp_peak_au error_au matlab_peak_ms cpp_peak_ms max_abs_au rms_au response_pass',rows)
    table(prefix+'Pair/Repeat','signal trial samples canonical_gzip_sha256',files)
    print(sum(r[-1] for r in rows),len(rows),max(abs(r[5]) for r in rows),max(abs(r[8]) for r in rows),digest(app))

if __name__=='__main__':run(*(Path(p).resolve() for p in sys.argv[1:]))
