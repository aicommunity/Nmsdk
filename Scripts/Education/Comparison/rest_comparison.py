"""Compare both switching edges with a continuous Simulink control."""
import csv,gzip,hashlib,shutil,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import execute

base=Path(sys.argv[1]).resolve()
source=Path(sys.argv[2]).resolve()
out=Path('Docs/Audit/Branch-History/RestMidpoint/Control')
rates=(8000,2000,4000,16000,32000)
rest=(5,10,20)
def original(r):
    return source/'feedback'/f'NPulseChannelRestMidpoint-{r}'

if sys.argv[3]=='run':
    exe=Path(sys.argv[4]).resolve(strict=True)
    (base/'cpp').mkdir()
    for hz in rates:
        for r in rest:
            for rep in (1,2):
                d=base/'cpp'/str(hz)/str(r)/str(rep)
                d.mkdir(parents=True)
                for n in ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md'):
                    shutil.copyfile(original(r)/n,d/n)
                p=d/'project.ini'
                raw=p.read_bytes()
                assert raw.count(b'>8000<')==2
                raw=raw.replace(b'>8000<',f'>{hz}<'.encode())
                if hz>8000:
                    tag=b'<MaxCalculationModelTime>'
                    assert raw.count(tag)==1
                    raw=raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>\n\t\t\t'+tag)
                p.write_bytes(raw)
                execute(exe,d,['-s','-t','0.2','-x'],d/'console.log')
                f=d/'StatisticLog/NSlow.LTZone.SwitchOffset.txt'
                if hz==8000:assert f.read_bytes()==(original(r)/'StatisticLog'/f.name).read_bytes()
                if rep==2:assert f.read_bytes()==(d.parent/'1/StatisticLog'/f.name).read_bytes()
                print(hz,r,rep,flush=True)
    sys.exit()
assert sys.argv[3]=='compare'
out.mkdir(parents=True,exist_ok=True)
events=[]
summary=[]
repeat=[]
stim=np.array([.1,.101,.14,.141,.18,.181])


def paired(paths):
    a,b=paths
    assert a.read_bytes()==b.read_bytes()
    repeat.append([a.relative_to(base).as_posix(),b.relative_to(base).as_posix(),
                   hashlib.sha256(a.read_bytes()).hexdigest()])
    return np.loadtxt(a,delimiter=',' if a.suffix=='.csv' else None)


def save(name,arr,fields):
    with (out/(name+'.csv.gz')).open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
        np.savetxt(stream,arr,delimiter=',',header=fields,comments='')


def fronts(a,col):
    return a[np.diff(a[:,col],prepend=0)!=0,0]


for r in rest:
    sim={}
    for tol in (8,10):
        a=paired([base/f'R{r}-T{tol}-{i}.csv' for i in (1,2)])
        assert np.all(np.diff(a[:,0])>=0) and np.allclose(fronts(a,1),stim,atol=1e-12,rtol=0)
        assert np.array_equal(np.unique(a[:,8]),[0.,2.])
        sim[tol]=fronts(a,8)
        crossings=a[np.diff(a[:,8],prepend=0)!=0,7]
        assert np.allclose(crossings,np.tile([.003,0],len(crossings)//2),rtol=0,atol=1e-9)
        save(f'Simulink-{r}-{tol}',a,'time_s,input,rho,exc1,inh1,exc2,inh2,generator,feedback')
    s=sim[10]
    assert len(s)==len(sim[8]) and len(s)%2==0
    for hz in sorted(rates):
        d=base/'cpp'/str(hz)/str(r)
        traces={}
        for p in (d/'1/StatisticLog').glob('*.txt'):
            z=paired([p,d/'2/StatisticLog'/p.name])
            assert len(z)==hz//5 and np.array_equal(z[:,0],np.arange(len(z)))
            assert np.max(abs(z[:,1]-z[:,0]/hz))<1e-12
            traces[p.stem]=z[:,2:]
        assert len(traces)==10
        t=np.arange(hz//5)/hz
        u=traces['PGenerator.Output'][:,0]
        assert np.allclose(t[np.diff(u,prepend=0)!=0],stim,atol=1e-12,rtol=0)
        off=traces['NSlow.LTZone.SwitchOffset']
        edge=[]
        for j,c in enumerate(off.T):
            idx=np.flatnonzero(c>=0)
            assert np.all(c[idx]<=1/hz)
            edge.extend((t[i]+c[i],j) for i in idx)
        edge.sort()
        assert [j for _,j in edge]==[0,1]*(len(edge)//2)
        times=np.array([time for time,j in edge])
        y=traces['NSlow.LTZone.OutputPotential'][:,0]
        ch=[traces[f'NSlow.Soma{i}.{name}Channel.Output'][:,0] for i in (1,2) for name in ('Exc','Inh')]
        end=t+1/hz
        save(f'PulseLib-{r}-{hz}',np.column_stack((end,u,*ch,y,off)),
             'end_s,input,exc1,inh1,exc2,inh2,generator,on_offset_s,off_offset_s')
        for k in range(max(len(times),len(s))):
            cpp=times[k] if k<len(times) else None
            matlab=s[k] if k<len(s) else None
            events.append([r,hz,k//2+1,'off' if k%2 else 'on',matlab,cpp,
                           (cpp-matlab)*1000 if k<min(len(times),len(s)) else None,
                           (s[k]-sim[8][k])*1000 if k<len(s) else None])
        delta=(times-s)*1000 if len(times)==len(s) else None
        row=[r,hz,len(s)//2,len(times)//2,max(abs(delta)) if delta is not None else None,
             max(abs(np.diff(delta)[::2])) if delta is not None else None]
        for x,ref in [(sum(ch)/2,a[:,3:7].sum(axis=1)/2),(y,a[:,7])]:
            samples=np.interp(end,a[:,0],ref)
            err=x-samples
            row.extend([max(abs(err)),np.sqrt(np.mean(err**2)),max(x)-max(samples)])
        isi_sim=np.diff(s[::2])
        isi_cpp=np.diff(times[::2])
        freq=lambda x:1/np.mean(x) if len(x) else None
        row.extend([freq(isi_sim),freq(isi_cpp),
                    100*(freq(isi_cpp)/freq(isi_sim)-1) if len(isi_cpp) and len(isi_sim) else None])
        summary.append(row)
        print(*row[:5],row[6],row[9])
for name,columns,rows in [
    ('Events','rest_MOhm Hz pulse edge sim_s cpp_s delta_ms sim_tolerance_delta_ms',events),
    ('Summary','rest_MOhm Hz sim_count cpp_count max_edge_ms max_width_ms body_max body_rms body_peak_delta generator_max generator_rms generator_peak_delta sim_isi_hz cpp_isi_hz freq_delta_pct',summary),
    ('Repeat','first second sha256',repeat)]:
    with (out/(name+'.csv')).open('w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([columns.split(),*rows])
assert len(repeat)==156 and len(summary)==15
