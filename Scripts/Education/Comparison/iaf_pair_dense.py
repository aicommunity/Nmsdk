"""Replay current IaFMidpoint and compare both resets on two ode45 meshes."""
from coarse_gui import Path,execute,sys,samples,np,digest,shutil,table,out,prefix
from coarse_response import events,exact,threshold
import gzip

pair=out/'Sampling/Pair'
dest=pair/'Dense'
rates=(2000,4000,8000,16000,32000)

def replay(app,work):
    work.mkdir(parents=True)
    records=[]
    for hz in rates:
        prior=np.loadtxt(pair/f'Clock/{hz}.csv.gz',delimiter=',')
        for trial in (1,2):
            d=work/f'{hz}-{trial}'
            shutil.copytree(samples/'ModelComparison/IaFMidpoint',d)
            p=d/'project.ini'
            raw=p.read_bytes()
            tag=b'<MaxCalculationModelTime>'
            assert raw.count(tag)==1 and raw.count(b'>8000<')==2
            p.write_bytes(raw.replace(b'>8000<',f'>{hz}<'.encode()).replace(
                tag,b'<FractionalModelTime>1</FractionalModelTime>\n'+tag))
            execute(app,d,['-s','-t','0.4','-x'],d/'run.log')
            arrays=[]
            for key in ['PGenerator.Output','NIaF.LTZone.OutputPotential','NIaF.LTZone.Output','IaF.Output']:
                f,=d.rglob(key+'.txt')
                a=np.loadtxt(f)
                if arrays:assert np.array_equal(a[:,1],arrays[0][:,0])
                arrays.append(a[:,2:] if arrays else a[:,1:])
            x=np.column_stack(arrays)
            assert np.array_equal(prior,x),hz
            records.append([hz,trial,len(x),digest(pair/f'Clock/{hz}.csv.gz'),digest(app)])
    table(prefix+'Pair/Dense/Replay','Hz trial rows prior_sha256 console_sha256',records)

def solution(grid,forced=None):
    v,m,last=-.1,0.,0.
    segments=[]
    resets=[]
    for i,f in enumerate((.1,.3)):
        segments.append((last,v,m,0,.005))
        v,m=exact(v,m,0,.005,f-last)
        segments.append((f,v,m,1,.001))
        v,m=exact(v,m,1,.001,.001)
        segments.append((f+.001,v,m,0,.005))
        lo,hi=0.,.004
        assert v<threshold<exact(v,m,0,.005,hi)[0]
        for _ in range(60):
            q=(lo+hi)/2
            if exact(v,m,0,.005,q)[0]<threshold:lo=q
            else:hi=q
        last=f+.001+hi if forced is None else forced[i]
        resets.append(last)
        v,m=-.1,exact(v,m,0,.005,last-f-.001)[1]
    segments.append((last,v,m,0,.005))
    starts=[s[0] for s in segments]
    values=[]
    for t,k in zip(grid,np.searchsorted(starts,grid,side='right')-1):
        start,*args=segments[k]
        values.append(exact(*args,t-start)[0])
    return np.array(values),np.array(resets)

def analyse(folder):
    dest.mkdir(exist_ok=True)
    records=[]
    for name in ('Stimulus','IaF'):
        a,b=[folder/f'{name}-{r}.csv' for r in (1,2)]
        assert digest(a)==digest(b)
        x=np.loadtxt(a,delimiter=',')
        path=dest/f'{name}.csv.gz'
        with path.open('wb') as fp,gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as z:
            np.savetxt(z,x,fmt='%.17g',delimiter=',')
        assert np.array_equal(x,np.loadtxt(path,delimiter=','))
        records.append([name,len(x),digest(a),digest(b),digest(path)])
        if name=='Stimulus':
            assert np.allclose(events(*x.T),[.1,.3],rtol=0,atol=1e-10)
        else:t,v=x.T
    shutil.copyfile(folder/'settings.txt',dest/'settings.txt')
    table(prefix+'Pair/Dense/Simulink','signal rows run1_sha256 run2_sha256 stored_sha256',records)
    ts,vs=np.loadtxt(pair/'IaF.csv.gz',delimiter=',').T
    # Preserve both sides of each discontinuity on the original output mesh.
    old=ts[1:][np.diff(vs)<-.02]
    sampled,_=solution(ts,old)
    rows=[]
    for hz in rates:
        clock,u,n,en,r,er,offset=np.loadtxt(pair/f'Clock/{hz}.csv.gz',delimiter=',').T
        grid=np.arange(1,len(u)+1)/hz
        assert grid[-1]==.4 and np.max(abs(grid-1/hz-clock))<1e-9
        assert np.array_equal(u,((grid>.1)&(grid<=.101))|((grid>.3)&(grid<=.301)))
        analytical,roots=solution(grid)
        dense=np.interp(grid,t,v)
        sparse=np.interp(grid,ts,vs)
        def compare(label,signal,target,spikes):
            assert len(spikes)==2
            err=abs(signal-target)
            rows.append([hz,label,err.max(),np.sqrt(np.mean(err**2)),grid[err.argmax()],
                         *(1000*(spikes-roots)),int(err.max()<=.0005),int(max(abs(spikes-roots))<=.00025)])
        compare('mesh-exact',np.interp(grid,ts,sampled),analytical,old)
        compare('sparse-mesh',sparse,np.interp(grid,ts,sampled),old)
        compare('dense-exact',dense,analytical,t[1:][np.diff(v)<-.02])
        compare('sparse-exact',sparse,analytical,ts[1:][np.diff(vs)<-.02])
        for name,y,spikes in [('PulseLib',n,grid[en>.5]),('NArticleNeuron',r,(grid-1/hz+offset)[er>.5])]:
            for key,ref in [('exact',analytical),('dense',dense),('sparse',sparse),
                            ('forcedReset',solution(grid,spikes)[0])]:
                compare(name+'-'+key,y,ref,spikes)
        compare('PulseLib-NArticleNeuron',n,r,grid[en>.5])
    table(prefix+'Pair/Dense/Comparison','Hz pair max_au rms_au at_s first_minus_exact_ms second_minus_exact_ms waveform_pass latency_pass',rows)

if __name__=='__main__':
    analyse(Path(sys.argv[1]))
    if len(sys.argv)>2:replay(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
