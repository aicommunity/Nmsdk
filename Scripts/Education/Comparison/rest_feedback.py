"""Check substep feedback with the two midpoint channels on identical input."""
import sys,csv,shutil,hashlib
from pathlib import Path
import numpy as np
from lxml import etree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import read,save
from run import execute

base=Path(sys.argv[1]).resolve()
exe=Path(sys.argv[2]).resolve()
out=Path('Docs/Audit/Branch-History/RestMidpoint')
out.mkdir(exist_ok=True)
def replay(traces,r):
    switch=traces['NSlow.LTZone.SwitchOffset.txt'][:,2:]
    u=traces['PGenerator.Output.txt'][:,2]
    targets=(-1.,1.,-1.,1.)
    state=np.zeros(4)
    rho=fb=0.
    result=[]
    dt=1/8000
    for level,offset in zip(u,switch):
        half=np.exp(-.5/(8 if level else 40))
        mid=level+(rho-level)*half
        rho=level+(mid-level)*half
        start=0.
        events=sorted((time,force) for time,force in zip(offset,(2.,0.)) if time>=0)
        for end,next_fb in events+[(dt,None)]:
            for i,source in enumerate(targets):
                g=mid/2e7 if i==0 else 0.
                resistance=1e7 if fb or state[i]*source>=1 else r*1e6
                target=(source-fb)/(1+g*resistance)
                rate=(1+g*resistance)**2/(resistance*1e-8)
                state[i]=target+(state[i]-target)*np.exp(-(end-start)*rate)
            if next_fb is not None:fb=next_fb
            start=end
        result.append(state.copy())
    actual=np.column_stack([traces[f'NSlow.Soma{i}.{kind}Channel.Output.txt'][:,2]
                           for i in [1,2] for kind in ('Exc','Inh')])
    return np.max(abs(actual-result))

rows=[]
baseline={}
for cls,r in [('NPulseChannelMidpoint',10),('NPulseChannelRestMidpoint',10),
              ('NPulseChannelRestMidpoint',5),('NPulseChannelRestMidpoint',20)]:
    src=base/f'{cls}-{r}'/'1'
    d=base/'feedback'/src.parent.name
    if '--reuse' not in sys.argv:
        d.mkdir(parents=True)
        for name in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md']:
            p=d/name
            shutil.copyfile(src/name,p)
            if name not in ('Model_00.xml','Parameters_00.xml'):continue
            tree=read(p)
            n=tree.find('Model/Components/NSlow')
            n.find('Parameters/LTZoneClassName').text='NPulseLTZoneMidpoint'
            zone=n.find('Components/LTZone')
            zone.set('Class','NPulseLTZoneMidpoint')
            params=zone.find('Parameters')
            for field in ('UseSpikeStabilizer','UseLTZIntegtation'):
                if params.find(field) is not None:params.remove(params.find(field))
            params.find('Threshold').text='0.003'
            if name=='Model_00.xml':
                links=tree.find('Model/Links')
                link=etree.SubElement(links,'elem',Type='ULink')
                etree.SubElement(link,'Item',Type='ULinkSide',Name='SwitchOffset',Index='-1').text='NSlow.LTZone'
                etree.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
                links.set('Size',str(len(links)))
            save(p,tree)
        execute(exe,d,['-s','-t','0.2','-x'],d/'console.log')
    traces={p.name:np.loadtxt(p) for p in (d/'StatisticLog').glob('*.txt')}
    assert len(traces)==10 and all(len(x)==1600 and np.isfinite(x).all() for x in traces.values())
    if not baseline:baseline=traces
    if r==10:assert all(np.array_equal(x,baseline[k]) for k,x in traces.items())
    switch=traces['NSlow.LTZone.SwitchOffset.txt'][:,2:]
    counts=[]
    for col in switch.T:
        active=col[col>=0]
        assert len(active)>0 and np.all(active<=1/8000)
        counts.append(len(active))
    error=replay(traces,r)
    assert error<1e-12
    rows.append([cls,r,*counts,error,hashlib.sha256(switch.tobytes()).hexdigest()])
    print(rows[-1],flush=True)

with (out/'Feedback.csv').open('w',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows([['class','rest_MOhm','on','off','replay_max','switch_sha256'],*rows])
