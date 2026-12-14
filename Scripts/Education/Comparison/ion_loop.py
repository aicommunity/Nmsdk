"""Estimate feedback latency in the full native two-segment neuron."""
from pathlib import Path
import csv,gzip,sys,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import read,save
from run import execute

base=Path(sys.argv[2]).resolve()
rates=(2000,4000,8000,16000,32000)
if sys.argv[1]=='run':
    src=Path(sys.argv[3])/'NPulseChannelZeroStart-10/1'
    exe=Path(sys.argv[4]).resolve(strict=True)
    base.mkdir(parents=True)
    for hz in rates:
        for i in (1,2):
            d=base/str(hz)/str(i)
            d.mkdir(parents=True)
            for name in ('Model_00.xml','Parameters_00.xml','project.ini','README.md','Interface.xml'):
                shutil.copyfile(src/name,d/name)
            p=d/'project.ini'
            raw=p.read_bytes()
            assert raw.count(b'>8000<')==2
            raw=raw.replace(b'>8000<',f'>{hz}<'.encode())
            if hz>8000:
                tag=b'<MaxCalculationModelTime>'
                assert raw.count(tag)==1
                raw=raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>\n\t\t\t'+tag)
            p.write_bytes(raw)
            for name in ('Model_00.xml','Parameters_00.xml'):
                p=d/name
                tree=read(p)
                n=tree.find('Model/Components/NSlow/Components')
                n.find('LTZone/Parameters/Threshold').text='0.003'
                save(p,tree)
            execute(exe,d,['-s','-t','0.4','-x'],d/'console.log')
            print(hz,i,flush=True)
    sys.exit()

assert sys.argv[1]=='compare'
def replay(hz,u,lag):
    a=b=c=d=z=rho=0.
    high=False
    history=[False]*lag
    rows=[]
    for level in u:
        half=np.exp(-.5/(hz*(.001 if level else .005)))
        mid=level+(rho-level)*half
        rho=level+(mid-level)*half
        k=1+mid/2
        f=2*history[-lag]
        a+=(-1-f-a*k)*k/(hz*.1)
        b+=(1-f-b)/(hz*.1)
        c+=(-1-f-c)/(hz*.1)
        d+=(1-f-d)/(hz*.1)
        z+=((a+b+c+d)/2-z)/(hz*.005)
        high=z>=.003 or (high and z>=0)
        history.append(high)
        rows.append((a,b,c,d,z,high))
    return np.array(rows)

out=Path('Docs/Audit/Neuron-Models-Comparison/Results/IonLibrary')
summary=[]
traces=[]
for hz in rates:
    def load(name):
        p,q=[base/str(hz)/str(i)/'StatisticLog'/(name+'.txt') for i in (1,2)]
        assert p.read_bytes()==q.read_bytes()
        k,s,y=np.loadtxt(p).T
        assert np.array_equal(k,np.arange(hz*2//5)) and max(abs(s-k/hz))<1e-14
        return y
    u=load('PGenerator.Output')
    assert np.array_equal(u,(np.arange(len(u))>=hz//10)&((np.arange(len(u))-hz//10)%(hz//25)<hz//1000))
    actual=np.column_stack([load(f'NSlow.Soma{i}.{kind}Channel.Output') for i in [1,2] for kind in ('Exc','Inh')]+
                           [load('NSlow.LTZone.OutputPotential'),load('NSlow.LTZone.Output')])
    # Passive positive channel: b[k] - b[k-1] = (1 - f[k] - b[k-1]) / (0.1 hz).
    b=actual[:,1]
    prev=np.r_[0.,b[:-1]]
    inferred=1-prev-(b-prev)*(.1*hz)
    assert max(abs(inferred-2*np.r_[0.,0.,actual[:-2,5]]))<1e-11
    models=[replay(hz,u,lag) for lag in (1,2,3)]
    errors=[np.max(abs(m[:,:5]-actual[:,:5])) for m in models]
    print(hz,errors,flush=True)
    assert errors[1]<1e-12 and min(errors[0],errors[2])>1e-6
    assert np.array_equal(models[1][:,5],actual[:,5])
    def events(m):
        return [np.flatnonzero(np.diff(m[:,5])==edge)+1 for edge in (1,-1)]
    on,off=events(actual)
    alt,alt_off=events(models[0])
    assert len(on) and len(alt) and on[0]==alt[0]
    first=np.flatnonzero(np.max(abs(actual[:,:4]-models[0][:,:4]),axis=1)>1e-12)[0]
    assert first==on[0]+1
    summary.append([hz,*errors,len(on),len(alt),(on[0]+1)/hz,(first+1)/hz,
                    (off[0]-on[0])/hz,(alt_off[0]-alt[0])/hz,max(abs(actual[:,4]-models[0][:,4]))])
    traces.append(np.column_stack((np.full(len(u),hz),np.arange(1,len(u)+1)/hz,u,actual,models[0],inferred)))
with (out/'Loop.csv').open('w',newline='') as fp:
    csv.writer(fp,lineterminator='\n').writerows([('hz err1 err2 err3 native_count alt_count first_on_s '
        'first_diff_s first_width_s alt_width_s delta_z').split(),*summary])
with (out/'LoopTraces.csv.gz').open('wb') as fp,gzip.GzipFile(fileobj=fp,mode='wb',mtime=0) as stream:
    np.savetxt(stream,np.vstack(traces),delimiter=',',comments='',
        header='hz,end_s,u,a,b,c,d,z,pulse,alt_a,alt_b,alt_c,alt_d,alt_z,alt_pulse,inferred_feedback')
