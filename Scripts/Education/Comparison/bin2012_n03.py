"""Apply the N03 input to the two 2012 SPNeuron instances without changing their scheduler."""
import csv,sys,os,json
from pathlib import Path
from copy import deepcopy
import numpy as np
from bin2012_core import configure,validate_project
from neu12_bin_replay import revs,read,save,setp,xml,capture,src
from n03_ratio import cpp,measured,interval,checksum
from inertia import protocol
out=src/'N03'
def settings():
    cfg=json.loads((out/'Protocol.json').read_text(encoding='utf-8'))
    original=next(b for b in json.loads(protocol.read_text())['batches'] if b['group']=='N03T300')
    assert all(cfg[k]==v for k,v in original.items())
    assert cfg['source_bin']==revs[-1] and cfg['repeat']==2
    return cfg

def table(name,head,rows):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])

def project(d,hz,gain):
    configure(d,revs[-1],True,False)
    ini=d/'Project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'TimeStep>2000<',b'TimeStep>%d<'%hz))
    for name in ('Model_00.xml','Parameters_00.xml'):
        t=read(d/name)
        comp=t.find('Model/Components')
        for c in ('Motoneuron','Motoneuron2'):comp.remove(comp.find(c))
        g=comp.find('PGenerator')
        start=deepcopy(g)
        start.tag='StartPattern'
        for node in [g,start]:node.set('Class','NPulseGeneratorGrid')
        setp(start,Frequency=.05,Delay=5.)
        setp(g,Frequency=0.,UsePatternOutput=True,PatternFrequency=1/.3,PatternDuration=2.)
        comp.insert(0,start)
        comp.set('Size',str(len(comp)))
        for c in ('SPNeuron','SPNeuron2'):
            setp(comp.find(c+'/Components/LTMembrane'),FeedbackGain=gain)
        links=t.find('Model/Links')
        if links is not None:
            for e in list(links):
                if e[0].text.startswith('Motoneuron'):
                    links.remove(e)
                    continue
                for x in e[1:]:
                    if x.text.startswith('Motoneuron'):e.remove(x)
            def connect(n,dst,prop):
                e=next((x for x in links if x[0].text==n and x[0].get('Name')=='Output'),None)
                if e is None:
                    e=xml.SubElement(links,'elem',Type='ULink')
                    xml.SubElement(e,'Item',Type='ULinkSide',Name='Output',Index='-1').text=n
                xml.SubElement(e,'Connector',Type='ULinkSide',Name=prop,Index='-1').text=dst
            connect('StartPattern','PGenerator','Input')
            for c in ('SPNeuron','SPNeuron2'):
                connect(c+'.PNeuronMembrane.InhChannel','Recorder','InputMatrixData')
            links.set('Size',str(len(links)))
        save(d/name,t)

def signals(d,hz,gain,exe):
    project(d,hz,gain)
    a=capture(exe,d,10*hz,in_memory=True)
    assert not (d/'console.log').read_bytes().strip()
    t=np.arange(10*hz)/hz
    v=a['PGenerator.Output'].ravel()
    on,off=measured(t,v)
    assert len(on)==7 and np.allclose(on,5+.3*np.arange(7),atol=1e-10,rtol=0),(on,off)
    assert np.allclose(off-on,.001,rtol=0,atol=1e-10)
    q={'t':t+1/hz,'input':v}
    for c in ['SPNeuron','SPNeuron2']:
        q[c+'_level']=a[c+'.LTZone.Output'].ravel()
        q[c+'_filter']=a[c+'.LTZone.OutputPotential'].ravel()
        q[c+'_g']=a[c+'.PNeuronMembrane.ExcChannel.SumSynapticInput'].ravel()
        q[c+'_v']=sum(a[c+'.PNeuronMembrane.'+tag+'Channel.Output'].ravel() for tag in ('Inh','Exc'))
    return q

def run(base,exe):
    validate_project(revs[-1])
    cfg=settings()
    assert cfg['interval_s']==.3 and cfg['active_s']==2 and cfg['stop_s']==10.
    assert all(c['properties']['FeedbackCoefficient']==1.7 for c in cfg['cases'])
    rows=[]
    for hz in cfg['console_Hz']:
        for gain in cfg['feedback']:
            for i in [1,2]:
                d=base/f'{hz}-{gain}-{i}'
                q=signals(d,hz,gain,exe)
                h=checksum(q)
                if i==1:
                    first=h
                    np.savez_compressed(base/f'{hz}-{gain}.npz',**q)
                assert first==h
                counts=[len(measured(q['t'],q[c+'_level'])[0]) for c in ['SPNeuron','SPNeuron2']]
                print(d.name,counts,flush=True)
                rows.append([hz,gain,i,*counts,h])
                table('Repeat','Hz feedback run fast slow sha256',rows)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(os.environ['NM_CONSOLE']).resolve())
