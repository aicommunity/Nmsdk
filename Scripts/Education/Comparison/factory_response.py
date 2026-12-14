"""Compare registered whole neurons with the historical sparse C0 registrations."""
from pathlib import Path
import sys
import hashlib
from copy import deepcopy
import numpy as np
from registry_lifecycle import make,observe,exe,trace,read,table,root
from native import xml,setp
from midpoint import store_pair
from buffered import capture
from project_controls import plan,prepare,flatten
import new_syn

names={'IaF':'NPulseNeuronIaF','Bio':'NSPNeuronBio','Bio2':'NSPNeuronBio2',
       'Ord1':'NNewSPNeuron','Ord3':'NNewLPNeuron','Legacy1':'NNewSynSPNeuron','Legacy3':'NNewSynLPNeuron'}
folder='Results/ProjectControls/Factory'
out=root/folder


def export(base):
    for uid,name in names.items():
        d=base/uid
        make(d)
        observe(d,name,NMSDK_EDUCATION_EXPORT=str(d/'factory.xml'))
        obj=read(d/'factory.xml')[0]
        assert obj.get('Class')==name
        print(uid,[x.tag for x in obj.find('Components')],len(obj.find('Links')),flush=True)


def templates(base):
    for f in plan['families']:
        prepare(base/f['name']/'old',f,8000)
    new_syn.setup(base/'New',8000)


def sparse(base,uid):
    legacy=uid not in ('IaF','Bio','Bio2')
    src='New' if legacy else uid+'/old'
    tree=read(base/src/'Model_00.xml')
    label='N'+uid if legacy else 'C0'
    obj=tree.find('Model/Components/'+label)
    assert obj.get('Class')==names[uid]
    links=xml.Element('Links')
    for edge in tree.find('Model/Links'):
        if not edge.findtext('Item').startswith(label+'.'):
            continue
        copy=deepcopy(edge)
        for pin in copy.findall('Connector'):
            if pin.text=='Recorder':
                copy.remove(pin)
        if len(copy)<2:
            continue
        for pin in copy:
            assert pin.text.startswith(label+'.')
            pin.text=pin.text[len(label)+1:]
        links.append(copy)
    obj.append(links)
    return obj


def source(base,uid,variant):
    if variant in ('Full','Bypass'):
        obj=read(base/uid/'factory.xml')[0]
        if variant=='Bypass':
            parts=obj.find('Components')
            parts.remove(parts.find('LTMembrane'))
            parts.set('Size',str(len(parts)))
            obj.remove(obj.find('Links'))
            obj.append(sparse(base,uid).find('Links'))
        return obj
    obj=sparse(base,uid)
    if variant=='Type':
        for syn in obj.findall('.//InhSynapse1'):
            setp(syn,Type=1)
    return obj


def variants(uid):
    return ['Full','Sparse']+(['Type'] if uid!='IaF' else [])+(
        ['Bypass'] if uid not in ('IaF','Bio','Bio2') else [])


def setup(base,d,hz,paired):
    make(d)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    for obj in list(comp):
        if obj.tag not in ('PGenerator','Recorder'):
            comp.remove(obj)
    gen=comp.find('PGenerator')
    setp(gen,Delay=.1,Frequency=5.,PulseLength=.001,Amplitude=1.)
    late=deepcopy(gen)
    late.tag='Late'
    setp(late,Delay=.105 if paired else .5)
    comp.insert(1,late)
    links=tree.find('Model/Links')
    del links[:]
    def edge(obj,port):
        node=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(node,'Item',Type='ULinkSide',Name=port,Index='-1').text=obj
        return node
    def connect(node,obj,port):
        xml.SubElement(node,'Connector',Type='ULinkSide',Name=port,Index='-1').text=obj
    early,second=edge('PGenerator','Output'),edge('Late','Output')
    for e in [early,second]:
        connect(e,'Recorder','InputMatrixData')
    for uid in names:
        for variant in variants(uid):
            obj=source(base,uid,variant)
            obj.tag=tag=uid+variant
            internal=obj.find('Links')
            obj.remove(internal)
            for e in list(internal):
                for pin in e:
                    pin.text=tag+'.'+pin.text
                links.append(e)
            comp.insert(len(comp)-1,obj)
            connect(early,tag+'.Soma1.ExcSynapse1','Input')
            if uid!='IaF':
                connect(second,tag+'.Soma1.InhSynapse1','Input')
            ports=['LTZone.OutputPotential','LTZone.Output','ActivePosInputs','ActiveNegInputs',
                   'Soma1.ExcSynapse1.Output']
            if uid!='IaF':ports.append('Soma1.InhSynapse1.Output')
            for path in ports:
                src,port=(tag+'.'+path).rsplit('.',1)
                item=next((e for e in links if e.findtext('Item')==src and e.find('Item').get('Name')==port),None)
                if item is None:item=edge(src,port)
                connect(item,'Recorder','InputMatrixData')
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    store_pair(tree,d)
    ini=d/'project.ini'
    buf=ini.read_bytes()
    for k in [b'DefaultTimeStep',b'GlobalTimeStep']:
        tag=b'<'+k+b'>2000<'
        assert buf.count(tag)==1
        buf=buf.replace(tag,b'<'+k+b'>'+str(hz).encode()+b'<')
    ini.write_bytes(buf.replace(b'<MaxCalculationModelTime>',b'<FractionalModelTime>1</FractionalModelTime><MaxCalculationModelTime>'))


def record(base,d,hz,paired):
    setup(base,d,hz,paired)
    raw=capture(exe,d,round(.4*hz),in_memory=True)
    assert not (d/'console.log').read_bytes().strip(),d
    return raw


rates=[2000,4000,8000,16000,32000,64000]


def digest(raw):
    h=hashlib.sha256()
    for k in sorted(raw):
        h.update(k.encode()+b'\0'+raw[k].tobytes())
    return h.hexdigest()


def run(work):
    out.mkdir(exist_ok=True)
    export(work)
    templates(work)
    log=[]
    binary=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in rates:
        for mode in ('exc','both'):
            for trial in (1,2):
                d=work/f'{mode}-{hz}'/str(trial)
                raw=record(work,d,hz,mode=='both')
                assert len(raw)==146 and all(x.shape==(round(.4*hz),1) for x in raw.values())
                sha=digest(raw)
                if trial==1:
                    np.savez_compressed(out/f'{mode}-{hz}.npz',**raw)
                else:
                    assert log[-1][-1]==sha
                log.append([hz,mode,trial,len(raw),len(raw['clock']),binary,sha])
                print(hz,mode,trial,flush=True)
    table(folder+'/Repeat','Hz input trial signals samples console_sha256 numeric_sha256',log)


def readback(base,release):
    from native import execute
    from project_controls import links
    d=base/'readback'
    setup(base,d,8000,True)
    execute(release,d,['-s','-t','0.001','-S','-x'],d/'run.log')
    assert not (d/'run.log').read_bytes().strip()
    model,params=[read(d/name) for name in ('Model_00.xml','Parameters_00.xml')]
    records=[]
    connections=[]
    for uid,name in names.items():
        reference=flatten(source(base,uid,'Full'))
        for v in variants(uid):
            tag=uid+v
            first,second=[flatten(doc.find('Model/Components/'+tag)) for doc in (model,params)]
            assert first==second,(uid,v)
            for key in sorted(first.keys()|reference.keys()):
                records.append([uid,name,v,key,reference.get(key),first.get(key),
                                key in first and first.get(key)==reference.get(key)])
            for a,b,c,e in links(model,tag):
                connections.append([uid,v,a,b,c,e])
    table(folder+'/Readback','id registration variant property factory loaded equal',records)
    table(folder+'/Connections','id variant source output target input',connections)
    print(len(records),len(connections))


def proof(base,release):
    from table2022_results import rows
    import gzip,json
    report=[]
    archive={}
    saved=rows(out/'Readback.csv')
    wiring=rows(out/'Connections.csv')
    for uid,name in names.items():
        d=base/uid
        stages=trace(d/'trace.tsv')
        assert set(stages)=={'prototype','TakeObject','Build','Reset'}
        assert all(t==stages['prototype'] for t in stages.values())
        whole=source(base,uid,'Full')
        prototype=flatten(whole)
        actual={r['property']:r['loaded'] for r in saved if r['id']==uid and r['variant']=='Full'}
        assert actual==prototype
        expected=sorted(('cell.'+e.findtext('Item'),e.find('Item').get('Name'),'cell.'+x.text,x.get('Name'))
                        for e in whole.find('Links') for x in e.findall('Connector'))
        links=sorted(tuple(r[k] for k in ('source','output','target','input')) for r in wiring
                     if r['id']==uid and r['variant']=='Full' and r['source'].startswith('cell.'))
        assert links==expected,(uid,links,expected)
        for file in ['factory.xml','trace.tsv']:
            archive[uid+'/'+file]=(d/file).read_bytes().decode('cp1251')
        report.append([uid,name,len(stages['Reset']),len(actual),len(links),
                       hashlib.sha256((d/'factory.xml').read_bytes()).hexdigest(),
                       hashlib.sha256(release.read_bytes()).hexdigest()])
    for file in ['Model_00.xml','Parameters_00.xml']:
        archive['readback/'+file]=(base/'readback'/file).read_bytes().decode('cp1251')
    (out/'Factory.json.gz').write_bytes(gzip.compress(json.dumps(archive,ensure_ascii=False).encode(),mtime=0))
    table(folder+'/Prototypes','id registration fields_per_stage xml_fields links factory_sha256 release_sha256',report)
    print(sum(r[2] for r in report),sum(r[3] for r in report),sum(r[4] for r in report))


def analyze():
    from table2022_results import rows
    records=rows(out/'Repeat.csv')
    assert len(records)==24 and len({r['console_sha256'] for r in records})==1
    summary=[]
    changes=[]
    prior=[]
    for hz in rates:
        for mode in ('exc','both'):
            with np.load(out/f'{mode}-{hz}.npz') as raw:
                data=dict(raw)
            trials=[r for r in records if int(r['Hz'])==hz and r['input']==mode]
            assert [r['trial'] for r in trials]==['1','2']
            assert [r['numeric_sha256'] for r in trials]==[digest(data)]*2
            n=round(.4*hz)
            assert np.allclose(data['clock'][:,0],np.arange(1,n+1)/hz,rtol=0,atol=1.e-10)
            for name,start in [('PGenerator.Output',.1),('Late.Output',.105)]:
                expected=np.zeros(n)
                if start==.1 or mode=='both':
                    for pulse in (0,.2):
                        pos=round(hz*(start+pulse))
                        expected[pos:pos+hz//1000]=1.
                np.testing.assert_array_equal(data[name][:,0],expected,err_msg=(hz,mode,name).__str__())
            for uid in names:
                def get(v,p):
                    return data[uid+v+'.'+p][:,0]
                def zone(v):
                    return np.column_stack([get(v,'LTZone.'+slot) for slot in ('OutputPotential','Output')])
                for v in variants(uid):
                    y,level=zone(v).T
                    starts=np.flatnonzero(np.diff(level,prepend=0)>0)
                    driven=starts[starts>=hz//10]
                    summary.append([uid,hz,mode,v,len(starts)-len(driven),len(driven),
                                    (driven[0]+1-hz//10)*1000/hz if len(driven) else None,
                                    y[hz//10:].max(),get(v,'ActivePosInputs').sum(),
                                    get(v,'ActiveNegInputs').sum()])
                for a,b in [('Full','Sparse')]+([('Sparse','Type'),('Full','Type')] if uid!='IaF' else [])+(
                        [('Full','Bypass'),('Bypass','Type')] if 'Bypass' in variants(uid) else []):
                    delta=np.abs(zone(a)-zone(b))
                    idx=np.flatnonzero(delta[:,0])
                    counters=[np.count_nonzero(get(a,p)!=get(b,p)) for p in ('ActivePosInputs','ActiveNegInputs')]
                    changes.append([uid,hz,mode,a,b,delta[:,0].max(),len(idx),idx[0] if len(idx) else None,
                                    np.count_nonzero(delta[:,1]),*counters])
                if mode!='exc':continue
                if uid in ('IaF','Bio','Bio2'):
                    if hz>8000:continue
                    with np.load(out.parent/f'{uid}-{hz}.npz') as old:
                        previous=old['C0']
                        stimulus=old['pulse'][:,2]
                else:
                    with np.load(new_syn.out/f'pulse-{hz}.npz') as old:
                        previous=np.column_stack([old['N'+uid+'.LTZone.'+p] for p in ('OutputPotential','Output')])
                        stimulus=old['PGenerator.Output']
                m=len(stimulus)
                assert np.array_equal(stimulus,data['PGenerator.Output'][:m,0])
                for v in variants(uid):
                    delta=np.abs(previous-zone(v)[:m])
                    prior.append([uid,hz,v,m,delta[:,0].max(),np.count_nonzero(delta[:,1]),not delta.any()])
    return [('Response','id Hz input variant before count first_end_ms peak_au sum_positive sum_negative',summary),
            ('Changes','id Hz input left right max_gap_au potential_ticks first_tick level_ticks pos_ticks neg_ticks',changes),
            ('Replay','id Hz variant samples max_gap_au level_ticks identical',prior)]


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    if len(sys.argv)>1:
        work=Path(sys.argv[1]).resolve()
        run(work)
        release=Path(sys.argv[2]).resolve()
        readback(work,release)
        proof(work,release)
    for name,fields,data in analyze():
        table(folder+'/'+name,fields,data)
        print(name,len(data))
