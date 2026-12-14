"""Validate fractional model time, saved settings and both responses of IaFMidpoint."""
from coarse_gui import Path,execute,inspect,sys,samples,np,digest,shutil,table,out,prefix
from coarse_response import peak
import gzip

def run(base,app):
    base.mkdir(parents=True)
    pair=out/'Sampling/Pair'
    dest=pair/'Clock'
    dest.mkdir(exist_ok=True)
    t,v=np.loadtxt(pair/'IaF.csv.gz',delimiter=',').T
    spikes=t[1:][np.diff(v)<-.02]
    assert len(spikes)==2
    checks=[];results=[]
    flag=b'<FractionalModelTime>'
    for hz in [16000,32000,8000,4000,2000]:
        prior=np.loadtxt(pair/f'{hz}.csv.gz',delimiter=',')
        for precise in [True,False]:
            key='fractional' if precise else 'legacy'
            for trial in (1,2):
                d=base/f'{hz}-{key}-{trial}'
                shutil.copytree(samples/'ModelComparison/IaFMidpoint',d)
                p=d/'project.ini'
                raw=p.read_bytes().replace(b'>8000<',f'>{hz}<'.encode())
                if precise:
                    tag=b'<MaxCalculationModelTime>'
                    assert raw.count(tag)==1
                    raw=raw.replace(tag,flag+b'1</FractionalModelTime>\n\t\t\t'+tag)
                p.write_bytes(raw)
                if trial==2:
                    execute(app,d,['-s','-t','0.001','-S','-x'],d/'save.log')
                    inspect(d)
                    assert (flag in p.read_bytes())==precise
                    for f in d.rglob('*.txt'):
                        if f.name.endswith(('.Output.txt','.OutputPotential.txt')):f.rename(f.with_suffix('.initial'))
                execute(app,d,['-s','-t','0.4','-x'],d/'run.log')
                def signal(k):
                    file,=d.rglob(k+'.txt')
                    return np.loadtxt(file)
                a=signal('PGenerator.Output')
                clock=a[:,1]
                x=np.column_stack([signal(k)[:,2:] for k in ['PGenerator.Output','NIaF.LTZone.OutputPotential','NIaF.LTZone.Output','IaF.Output']])
                step=1/hz if precise else (1000000//hz)*1e-6
                err=np.max(abs(clock-np.arange(len(clock))*step))
                starts=np.flatnonzero(np.diff(x[:,0],prepend=0)>.5)
                print(hz,key,trial,len(clock),err,starts,flush=True)
                assert err<1.e-9 and len(starts)==2 and x[:,0].sum()==hz//500
                if precise:
                    assert len(clock)==round(.4*hz)
                    assert np.array_equal(starts,[hz//10,3*hz//10])
                if not precise or hz<=8000:assert np.array_equal(x,prior)
                data=np.column_stack([clock,x])
                if trial==1:first=data
                else:assert np.array_equal(data,first)
                checks.append([hz,key,trial,len(clock),err,*clock[starts],digest(app)])
            if not precise:continue
            f=dest/f'{hz}.csv.gz'
            with f.open('wb') as fp,gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as z:
                np.savetxt(z,data,fmt='%.17g',delimiter=',')
            assert np.array_equal(np.loadtxt(f,delimiter=','),data)
            for impl,col in [('PulseLib',1),('NArticleNeuron',3)]:
                idx=np.flatnonzero(np.diff(x[:,2],prepend=0)>.5) if col==1 else np.flatnonzero(x[:,4])
                assert len(idx)==2
                for j,i in enumerate(starts):
                    m,_=peak((t-clock[i])*1000,v,5)
                    c,_=peak((clock+step-clock[i])*1000,x[:,col],5)
                    event=clock[idx[j]]+(step if col==1 else x[idx[j],5])
                    delta=(event-spikes[j])*1000
                    results.append([hz,impl,j+1,clock[i],event,spikes[j],delta,c,m,c-m,abs(delta)<=.25 and abs(c-m)<=.0005])
    table(prefix+'Pair/Clock/Runs','Hz clock trial samples max_clock_error_s first_s second_s exe_sha256',checks)
    table(prefix+'Pair/Clock/Response','Hz model pulse input_s cpp_s matlab_s error_ms cpp_peak_au matlab_peak_au error_au passed',results)
    assert len(results)==20 and all(r[-1] for r in results)

if __name__=='__main__':run(*(Path(p).resolve() for p in sys.argv[1:]))
