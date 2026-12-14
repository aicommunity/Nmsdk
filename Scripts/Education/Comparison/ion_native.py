"""Drive three real PulseLib membranes with constant E, G and feedback."""
from pathlib import Path
from copy import deepcopy
import csv,sys,shutil,gzip
from lxml import etree
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import samples,read,save
from run import execute

out=Path('Docs/Audit/Neuron-Models-Comparison/Results/IonLibrary')
classes=['NPulseChannelZeroStart','NPulseChannelMidpoint','NPulseChannelRestMidpoint']
base=Path(sys.argv[2]).resolve()
with (out/'Selection.csv').open() as f:
    cases=list(csv.DictReader(f))

def build(d,r):
    shutil.copytree(samples/'ModelComparison/SlowComparison',d)
    for name in ['Model_00.xml','Parameters_00.xml']:
        p=d/name
        tree=read(p)
        m=tree.find('Model')
        parts=m.find('Components')
        n=parts.find('NSlow/Components')
        rec=parts.find('Recorder')
        parts[:]=[]
        for key,value in [('E','-1'),('G',r['conductance']),('F',r['feedback'])]:
            source=deepcopy(n.find('NegGenerator'))
            source.tag=key
            source.set('Class','NPulseRestSource')
            source.find('Parameters/Amplitude').text=value
            parts.append(source)
        links=m.find('Links')
        if links is not None:links[:]=[]
        def link(src,*targets):
            if links is None:return
            a=etree.SubElement(links,'elem',Type='ULink')
            for i,t in enumerate((src,*targets)):
                path,prop=t.rsplit('.',1)
                etree.SubElement(a,'Connector' if i else 'Item',Type='ULinkSide',Index='-1',Name=prop).text=path
        for key,target in [('E','.ExcChannel.ChannelInputs'),('G','.ExcChannel.SynapticInputs'),('F','.InputFeedbackSignal')]:
            link(key+'.Output',*[c+target for c in classes],'Recorder.InputMatrixData')
        for cls in classes:
            s=deepcopy(n.find('Soma1'))
            s.tag=cls
            s.find('Parameters/FeedbackGain').text='1'
            s.find('Parameters/ExcChannelClassName').text=cls
            c=s.find('Components/ExcChannel')
            c.set('Class',cls)
            c.find('Parameters/FBResistance').text='3000000'
            c.find('Parameters/Capacity').text='1e-9'
            parts.append(s)
            link(cls+'.ExcChannel.Output','Recorder.InputMatrixData')
        parts.append(rec)
        parts.set('Size',str(len(parts)))
        if links is not None:links.set('Size',str(len(links)))
        save(p,tree)

if sys.argv[1]=='run':
    exe=Path(sys.argv[3]).resolve(strict=True)
    base.mkdir(parents=True)
    for r in cases:
        for i in [1,2]:
            d=base/r['id']/str(i)
            build(d,r)
            execute(exe,d,['-s','-t','0.02','-x'],d/'console.log')
        print(r['id'],flush=True)
    sys.exit()

assert sys.argv[1]=='compare'
dt=1/8000
t=np.arange(1,161)*dt
rows=[]
traces=[]
for r in cases:
    def load(name):
        a,b=[base/r['id']/str(i)/'StatisticLog'/(name+'.Output.txt') for i in [1,2]]
        assert a.read_bytes()==b.read_bytes()
        k,s,y=np.loadtxt(a).T
        assert np.array_equal(k,np.arange(160)) and max(abs(s-k*dt))<1e-14
        return y
    g,f=float(r['conductance']),float(r['feedback'])
    for name,value in [('G',g),('F',f),('E',-1)]:
        assert np.all(load(name)==value)
    def exact(res):
        scale=1+g*res
        return (1+f)*np.expm1(-scale**2*t/(res*1e-9))/scale
    def euler(res,lag):
        x=0.
        for k in range(160):
            v,R=(0.,1e7) if lag and k==0 else (f,res)
            x+=dt*(-1-v-x*(1+g*R))*(g+1/R)/1e-9
            yield x
    ref=exact(float(r['inferred_R']))
    for cls in classes:
        y=load(cls+'.ExcChannel')
        mid=cls==classes[1]
        R=float(r['midpoint_rule_R' if mid else 'native_rule_R'])
        same=exact(R)
        direct=np.array(list(euler(R,False))) if cls==classes[0] else same
        expected=np.array(list(euler(R,True))) if cls==classes[0] else same
        err=max(abs(y-expected))
        assert err<1e-12,(r['id'],cls,err,y[:2],expected[:2])
        rows.append([r['id'],cls,g,f,R,r['inferred_R'],y[0],err,max(abs(y-direct)),
                     max(abs(direct-same)),max(abs(same-ref)),max(abs(y-ref)),np.sqrt(np.mean((y-ref)**2))])
        traces.extend([r['id'],cls,*x] for x in zip(t,y,expected,direct,same,ref))
assert len(rows)==66 and len(traces)==10560
with (out/'Native.csv').open('w',newline='',encoding='utf8') as fp:
    writer=csv.writer(fp,lineterminator='\n')
    writer.writerow('id class g feedback R_cpp R_mdl_rule first_au residual lag_error integration_error selection_error max_error rmse'.split())
    writer.writerows(rows)
data='id,class,end_s,cpp,expected,no_lag,exact_cpp_R,exact_library_R\n'
data+=''.join(','.join(map(str,row))+'\n' for row in traces)
(out/'NativeTraces.csv.gz').write_bytes(gzip.compress(data.encode(),mtime=0))
