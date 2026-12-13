from pathlib import Path
import shutil,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import execute
from projects import samples
exe=Path(sys.argv[1]).resolve()
base=Path(sys.argv[2]).resolve()
import csv, gzip, hashlib
from copy import deepcopy
from projects import read
import numpy as np
out=Path('Docs/Audit/Neuron-Models-Comparison/Results/SlowComparison')
extra=[('Slow','GeneratorTrace')]+[('NSlow.Soma'+str(i)+'.'+channel+'Channel','Output')
                                 for i in [1,2] for channel in ['Exc','Inh']]
if sys.argv[3]=='cpp':
    for rep in range(1,5):
        d=base/str(rep)
        shutil.copytree(samples/'ModelComparison/SlowComparison',d)
        if rep>2:
            p=d/'Model_00.xml'
            tree=read(p)
            links=tree.find('Model/Links')
            src=next(x for x in links if len(x)==2 and x.findtext('Connector')=='Recorder')
            for name,signal in extra:
                x=deepcopy(src)
                x.find('Item').text=name
                x.find('Item').set('Name',signal)
                orig=next((v for v in links if v.findtext('Item')==name and v.find('Item').get('Name')==signal),None)
                if orig is None:
                    links.append(x)
                else:
                    orig.append(x.find('Connector'))
            links.set('Size',str(len(links)))
            from lxml import etree
            p.write_bytes(etree.tostring(tree,encoding='windows-1251',xml_declaration=False))
        execute(exe,d,['-s','-t','0.4','-x'],d/'console.log')
    sys.exit()

def get(rep,key):
    p,=(base/str(rep)).rglob(key+'.txt')
    a=np.loadtxt(p)
    assert len(a)==3200 and np.array_equal(a[:,0],np.arange(3200))
    assert np.max(abs(a[:,1]-a[:,0]/8000))<1e-14
    return a[:,2:]

def trace(key,probe=False):
    arr=[get(i,key) for i in range(3 if probe else 1,5)]
    assert all(np.array_equal(a,arr[0]) for a in arr)
    return arr[0][:,0]

u=trace('PGenerator.Output')
native=trace('NSlow.LTZone.OutputPotential')
ref=trace('Slow.Output')
assert not trace('NSlow.LTZone.Output').any()
gen,a,b,c,d=[trace('.'.join(pair),True) for pair in extra]
soma=(a+b+c+d)/2


assert sys.argv[3]=='compare' and np.all(get(1,'Slow.Output')[:,1]==0)
assert np.array_equal(u,((np.arange(3200)>=800)&((np.arange(3200)-800)%320<8)))
m=np.loadtxt(base/'control1.csv',delimiter=',')
assert np.array_equal(m,np.loadtxt(base/'control2.csv',delimiter=','))
assert np.max(abs(m[:,0]-np.arange(3201)/8000))<1e-12
t,rho,v,g=m[1:].T

def replay(delay):
    r=z=0.
    x,y=-1.,1.
    rows=[]
    for i,pulse in enumerate(u):
        r+=(pulse-r)/(8 if pulse else 40)
        k=r/2
        q=float(i>=delay)
        x+=(-q-(1+k)*x)*(1+k)/800
        y+=(q-y)/800
        z+=((x+y)/2-z)/40
        rows.append([x,y,z])
    return np.array(rows).T

x,y,z=replay(1)
assert np.max(abs(np.array([a,b,-c,d,native])-np.array([x,y,y,y,z])))<1e-13
ideal=replay(0)[2]
assert np.max(abs(v-ref))<2e-8 and np.max(abs(g-gen))<2e-8
out.mkdir(exist_ok=True)
with (out/'Comparison.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['comparison','max_abs_au','rms_au','peak_delta_au'])
    for name,p,q in [('native_body',soma,v),('reference_body',ref,v),('native_generator',native,g),
                     ('reference_generator',gen,g),('mixed_signals',native,ref),('startup',native,ideal),
                     ('sequential_euler',ideal,g),('replay',native,z)]:
        w.writerow([name,max(abs(p-q)),np.mean((p-q)**2)**.5,max(p)-max(q)])
with (out/'Trace.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
    np.savetxt(stream,np.column_stack((t,u,rho,v,g,soma,native,ref,gen,a,b,c,d,ideal)),delimiter=',',
               header='end_s,input,sim_rho,sim_body,sim_gen,native_body,native_gen,ref_body,ref_gen,exc1,inh1,exc2,inh2,euler_gen',comments='')
with (out/'Repeat.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['file','sha256'])
    for p in [exe,*sorted(base.glob('*/StatisticLog/*.txt')),*sorted(base.glob('control*.csv'))]:
        w.writerow([p.name if p==exe else p.relative_to(base).as_posix(),hashlib.sha256(p.read_bytes()).hexdigest()])
