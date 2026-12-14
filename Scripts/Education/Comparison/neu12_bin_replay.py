"""Replay only NeuronTimeConstnantsTest from the four 2012 Bin snapshots."""
from pathlib import Path
import csv, subprocess, sys, os, shutil, hashlib
from native import xml, read, save, samples, execute, setp
from buffered import capture
import numpy as np

repo='.lab/history/Nmsdk-Bin.git'
src=Path('Docs/Audit/Neuron-Models-Comparison/Results/NEU12/Bin2012')
out=src/'Replay'
cells=['SPNeuron','SPNeuron2','Motoneuron','Motoneuron2']
revs=['f519b9b78ec','e690e916db1','55f6363b573','faa0e68efd5']
def git(rev,name):
    return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch','show',rev+':NeuronTimeConstnantsTest/'+name])
def table(key,header,rows):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*rows])
def prepare(d,rev,mode,record=False):
    d.mkdir(parents=True)
    modern=mode not in ('Original','Classes')
    for name in ['Project.ini','Interface.xml','model.xml','Parameters.xml']:
        data=git(rev,name)
        (d/name).write_bytes(data)
    if mode=='Original':return
    if modern or record:
        ini=d/'Project.ini'
        ini.write_bytes(ini.read_bytes().replace(b'>model.xml<',b'>Model_00.xml<').replace(b'>Parameters.xml<',b'>Parameters_00.xml<'))
    for old,new in [('model.xml','Model_00.xml'),('Parameters.xml','Parameters_00.xml')]:
        t=read(d/old)
        comp=t.find('Model/Components')
        channels=[e for e in comp.iter() if e.get('Class')=='NPSynNeuronChannel']
        assert len(channels)==24
        for e in channels:
            pos=e.tag=='PosChannel'
            assert e.tag in ('PosChannel','NegChannel') and int(e.findtext('Parameters/Type'))==(-1 if pos else 1)
            lt=e.getparent().getparent().tag=='LTMembrane'
            e.set('Class','NP'+('LT' if lt else '')+'Syn'+('Exc' if pos else 'Inh')+'Channel')
            if modern:
                e.tag='ExcChannel' if pos else 'InhChannel'
                setp(e,SynapticInputMode=int(mode!='Default'))
                if mode!='FactoryR':setp(e,RestingResistance=float(e.findtext('Parameters/Resistance')))
        if not modern and not record:
            save(d/old,t)
            continue
        if record:
            comp.append(read(samples/'Article2022/Fig5'/new).find('Model/Components/Recorder'))
            comp.set('Size',str(len(comp)))
        links=t.find('Model/Links')
        if links is not None:
            for e in links:
                for x in e:
                    if not modern:continue
                    x.text=x.text.replace('.PosChannel','.ExcChannel').replace('.NegChannel','.InhChannel')
                    if x.tag=='Item':port='Output'
                    elif x.text.endswith('.LTZone'):port='Inputs'
                    elif x.text.endswith('.LTMembrane'):port='InputFeedbackSignal'
                    else:
                        assert x.text.endswith(('ExcChannel','InhChannel'))
                        port='ChannelInputs'
                    x.set('Name',port)
                    if mode in ('Indexed','Index1') and port=='ChannelInputs':
                        if mode=='Index1' and x.text=='SPNeuron2.PNeuronMembrane.ExcChannel' and e[0].text=='PGenerator':
                            x.set('Index','1')
                    else:x.set('Index','-1')
            if record:
                targets=[('PGenerator','Output')]
                for c in cells:
                    targets.extend([(c+'.LTZone','Output'),(c+'.LTZone','OutputPotential'),
                                    (c+'.PNeuronMembrane.ExcChannel','SumSynapticInput'),
                                    (c+'.PNeuronMembrane.ExcChannel','Output')])
                for n,port in targets:
                    if not modern:n=n.replace('.ExcChannel','.PosChannel')
                    link=next((x for x in links if x.findtext('Item')==n and x[0].get('Name')==port),None)
                    if link is None:
                        link=xml.SubElement(links,'elem',Type='ULink')
                        xml.SubElement(link,'Item',Type='ULinkSide',Name=port,Index='-1').text=n
                    xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
                links.set('Size',str(len(links)))
        save(d/new,t)

def probe(d,exe):
    dest=d/'probe.tsv'
    execute(exe,d,[],d/'console.log',dict(os.environ,NMSDK_EDUCATION_PROBE=str(dest),NMSDK_EDUCATION_HZ='2000'))
    return [line.split('\t') for line in dest.read_text('cp1251').splitlines() if '\tModel.' in line]

def edges(path):
    t=read(path)
    return [(e[0].text,e[0].get('Name'),x.text,x.get('Name'),x.get('Index'))
            for e in t.find('Model/Links') for x in e[1:] if x.text!='Recorder']

def run(base,exe):
    lifecycle=[];traces=[];metrics=[];stages=[]
    for rev in revs:
        ref={}
        for mode in ['Original','Classes','Default','FactoryR','Indexed','Index1','Modern']:
            d=base/rev/mode/'probe'
            prepare(d,rev,mode)
            file=d/('model.xml' if mode in ('Original','Classes') else 'Model_00.xml')
            before=edges(file)
            x=probe(d,exe)
            log=(d/'console.log').read_bytes().splitlines()
            assert len(log)==(24 if mode=='Original' else 0) and all(b'name not found: NPSynNeuronChannel' in v for v in log),log[:1]
            after=edges(file)
            for stage in ['loaded','reset','tick0']:
                values={(k[6:],prop):v for st,k,cls,prop,v in x if st==stage}
                channels=[k for k,p in values if p=='Capacity']
                assert len(channels)==(0 if mode=='Original' else 24)
                for k in channels:
                    props=[float(values[k,p]) for p in fields]
                    expected=1e-7 if k.split('.')[0].endswith('2') or '.LTMembrane.' in k else 1e-9
                    rest=1e6 if mode in ('Classes','FactoryR') and '.LTMembrane.' in k else 1e7
                    assert props==[expected,1e7,rest,1e8,1e8,.001,.01,0,2000],(rev,k,props)
                    lifecycle.append([rev,mode,stage,k,*props])
                stages.append([rev,mode,stage,len(log),len(channels),len(before),len(after),
                               next((idx for a,_,b,_,idx in before if a=='PGenerator' and b.startswith('SPNeuron2.')),''),
                               next((idx for a,_,b,_,idx in after if a=='PGenerator' and b.startswith('SPNeuron2.')),'')])
            print(rev,mode,len(before),len(after),flush=True)
            if mode=='Original':continue
            if mode!='Classes':assert len(before)==len(after)
            for repeat in range(1,6 if mode=='Modern' else 3):
                d=base/rev/mode/str(repeat)
                if repeat<=2:
                    prepare(d,rev,mode,True)
                else:
                    d.mkdir()
                    for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                        shutil.copyfile(d.parent/str(repeat-1)/name,d/name)
                data=capture(exe,d,4000,in_memory=True)
                assert not (d/'console.log').read_bytes().strip()
                assert np.array_equal(data['tick'].ravel(),np.arange(4000))
                assert len(edges(d/'Model_00.xml'))==len(after)
                digest=hashlib.sha256()
                for key in sorted(data):
                    digest.update(key.encode()+b'\0'+data[key].astype('<f8').tobytes())
                h=digest.hexdigest()
                label='independent' if repeat<=2 else 'reload'+str(repeat-2)
                traces.append([rev,mode,repeat,label,h,len(after)])
                table('Repeat','rev mode run source sha256 saved_connections',traces)
                if repeat>1:
                    assert ref[mode]==h,(mode,repeat)
                    continue
                ref[mode]=h
                y=data['PGenerator.Output'].ravel()
                rising=lambda z:np.flatnonzero(np.diff((z>.5).astype(int),prepend=0)>0)
                inp=rising(y)
                assert len(inp)>0
                for c in cells:
                    p=c+'.PNeuronMembrane.'+('PosChannel' if mode=='Classes' else 'ExcChannel')
                    g=data[p+'.SumSynapticInput'].ravel()
                    a=data[c+'.LTZone.OutputPotential'].ravel()
                    spikes=rising(data[c+'.LTZone.Output'].ravel())
                    metrics.append([rev,mode,c,len(inp),inp[0],float(g.max()),float(a.min()),float(a.max()),
                                    len(spikes),' '.join(str(i-inp[0]) for i in spikes)])
                table('Measurements','rev mode cell inputs first_input_tick max_g_S min_potential_au max_potential_au spikes relative_ticks',metrics)
            if mode in ['Index1','Modern']:assert ref[mode]==ref['Indexed']
        table('Lifecycle','rev mode stage channel '+' '.join(fields),lifecycle)
        table('Load','rev mode stage errors channels original_edges saved_edges initial_index saved_index',stages)
    print('complete',len(lifecycle),len(traces),len(metrics))

fields='Capacity Resistance RestingResistance FBResistance SynapseResistance SecretionTC DissociationTC InhibitionCoeff TimeStep'.split()

def verify(base,exe):
    from zipfile import ZipFile, ZIP_DEFLATED
    from collections import Counter
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as f:records=list(csv.DictReader(f))
    assert len(records)==60
    assert len({r['sha256'] for r in records if r['mode'] in ['Modern','Indexed','Index1']})==1
    assert len(list(base.glob('*/*/probe/probe.tsv')))==28
    rows=[]
    for rev in revs:
        source=xml.fromstring(git(rev,'model.xml'),xml.XMLParser(encoding='windows-1251'))
        def convert(n):
            return n.replace('.PosChannel','.ExcChannel').replace('.NegChannel','.InhChannel')
        expected=Counter((convert(e[0].text),convert(x.text)) for e in source.find('Model/Links') for x in e[1:])
        assert sum(expected.values())==48
        for r in records:
            if r['rev']!=rev:continue
            d=base/rev/r['mode']/r['run']
            actual=edges(d/'Model_00.xml')
            if r['mode']=='Classes':assert not actual
            else:
                assert Counter((a,b) for a,_,b,_,_ in actual)==expected
                assert all(port=='Output' and dest in ('Inputs','InputFeedbackSignal','ChannelInputs')
                           for _,port,_,dest,_ in actual)
            if r['mode']=='Modern':
                t=read(d/'Parameters_00.xml')
                chans=[n for n in t.iter() if n.tag in ('ExcChannel','InhChannel')]
                assert len(chans)==24
                for n in chans:
                    assert n.findtext('Parameters/SynapticInputMode')=='1'
                    assert float(n.findtext('Parameters/RestingResistance'))==1e7
            trace=d/'trace.tsv'
            rows.append([rev,r['mode'],r['run'],len(actual),hashlib.sha256(trace.read_bytes()).hexdigest()])
    table('Files','rev mode run saved_edges trace_sha256',rows)
    raw=base/'Bin2012-Replay.zip'
    with ZipFile(raw,'x',ZIP_DEFLATED) as z:
        for p in sorted(base.rglob('*')):
            if p.is_file() and p.name.lower() in ('trace.tsv','probe.tsv','console.log','project.ini','model_00.xml','parameters_00.xml','interface.xml'):
                z.write(p,p.relative_to(base).as_posix())
    with ZipFile(raw) as z:
        assert z.testzip() is None
        assert sum(n.endswith('/trace.tsv') for n in z.namelist())==60
    table('Archive','file sha256',[[p.name,hashlib.sha256(p.read_bytes()).hexdigest()] for p in (exe,raw)])
    print(raw,raw.stat().st_size)


def production(base,exe,release,threaded=False):
    results=[]
    for rev in revs:
        initial=(base/rev/'Modern/1/trace.tsv').read_bytes()
        d=base/rev/('multi' if threaded else 'single')
        prepare(d,rev,'Modern',True)
        if threaded:
            ini=d/'Project.ini'
            ini.write_bytes((base/rev/'Modern/1/Project.ini').read_bytes().replace(b'<EnginesMode>0',b'<EnginesMode>1'))
        for cycle in range(1,4):
            log=d/f'save{cycle}.log'
            execute(release,d,['-s','-t','0.01','-S','-x'],log)
            assert not any(x.startswith(b'E') for x in log.read_bytes().splitlines())
            assert len(edges(d/'Model_00.xml'))==48
            check=d/str(cycle)
            check.mkdir()
            for name in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                shutil.copyfile(d/name,check/name)
            capture(exe,check,4000,in_memory=True)
            assert not (check/'console.log').read_bytes().strip()
            trace=(check/'trace.tsv').read_bytes()
            def by_name(raw):
                rows=raw.splitlines()
                names=rows[0].split(b'\t')
                assert len(set(names))==len(names)==19 and len(rows)==4001
                return dict(zip(names,zip(*(r.split(b'\t') for r in rows[1:]),strict=True),strict=True))
            assert by_name(trace)==by_name(initial)
            results.append([rev,cycle,len(edges(check/'Model_00.xml')),hashlib.sha256(trace).hexdigest(),
                            hashlib.sha256(release.read_bytes()).hexdigest()])
            print(rev,cycle,flush=True)
    table('ProductionMulti' if threaded else 'ProductionSingle','rev cycle edges trace_sha256 release_sha256',results)

if __name__=='__main__':
    base=Path(sys.argv[1]).resolve()
    exe=Path(os.environ['NM_CONSOLE']).resolve()
    run(base,exe)
    verify(base,exe)
    production(base,exe,Path(sys.argv[2]).resolve())
    production(base,exe,Path(sys.argv[2]).resolve(),True)
