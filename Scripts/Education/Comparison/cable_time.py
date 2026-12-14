"""Cable impulse control using registered components and the measured boundary drive."""
import json
from campaign import assemble,read,setp,xml,Path,np,hashlib,table,root,sys,deepcopy,samples
from buffered import capture
from midpoint import store_pair

target='Results/Cable'
design=json.loads((root/'Experiments/Cable.json').read_text(encoding='utf-8'))
names=design['cells']
def steps(hz):return round(design['stop_s']*hz)
chan='.Soma1.ExcChannel'
fields=design['record']
props=['D','dx','dt','ModelMaxLength','Cm','Rm','Ri','TauM','EL','ModelMaxTime']

def setup(d,hz,length,continuous):
    assemble(d,'CableTime',hz,[dict(id='Trial',Ns=1,Nd=0,Nsyn=1,Mode=0,Gain=1,
             stimulus=design['stimulus'])],'C0',reference=False)
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    comp.remove(comp.find('NTrial'))
    source=read(Path(design['source'])).find('Model')
    links=doc.find('Model/Links')
    del links[:]
    def link(item,port,dest,prop):
        row=next((x for x in links if x.findtext('Item')==item and x.find('Item').get('Name')==port),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=port,Index='-1').text=item
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=prop,Index='-1').text=dest
    link('PGenerator','Output','Recorder','InputMatrixData')
    for name,kind in zip(names,design['classes'],strict=True):
        cell=deepcopy(source.find('Components/'+name))
        assert cell.get('Class')==kind
        comp.insert(len(comp)-1,cell)
        channel=cell.find('Components/Soma1/Components/ExcChannel')
        for k,v in dict(design['channel'],EL=design['initial']['EL']).items():
            assert float(channel.findtext('Parameters/'+k))==v
        setp(channel,ModelMaxLength=length)
        if continuous:setp(channel,ContinuousCable=True)
        setp(cell.find('Components/LTZone'),Threshold=float(design['threshold']))
        link('PGenerator','Output',name+'.Soma1.ExcSynapse1','Input')
        for x in source.find('Links'):
            if x.findtext('Item').startswith(name+'.'):
                for dst in x.findall('Connector'):
                    if dst.text.startswith(name+'.'):
                        link(x.findtext('Item'),x.find('Item').get('Name'),dst.text,dst.get('Name'))
        for key in fields:
            item,port=(name+key).rsplit('.',1)
            link(item,port,'Recorder','InputMatrixData')
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    store_pair(doc,d)
    ini=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    ini.write_bytes(ini.read_bytes().replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))

rates=design['rates_Hz']
lengths=design['lengths_m']
def run(exe,work,version):
    import os
    from unittest.mock import patch
    assert version in design['variants'] and design['trials']==2
    work.mkdir()
    folder=root/target
    folder.mkdir(exist_ok=True,parents=True)
    records=[]
    for hz in rates:
        for length in lengths:
            ident=f'{version}-{hz}-{length:g}'
            for i in [1,2]:
                d=work/ident/str(i)
                setup(d,hz,length,version=='continuous')
                with patch.dict(os.environ,NMSDK_EDUCATION_CABLE_STATE='1'):
                    a=capture(exe,d,steps(hz),in_memory=True)
                assert a['clock'].shape==(steps(hz),1)
                h=hashlib.sha256((d/'trace.tsv').read_bytes()).hexdigest()
                if i==1:
                    previous=h
                    np.savez_compressed(folder/(ident+'.npz'),**a)
                assert h==previous
                records.append([hz,length,i,h,hashlib.sha256(exe.read_bytes()).hexdigest()])
    table(target+'/'+version+'-Runs','Hz length_m trial trace_sha256 exe_sha256',records)

def reload_checks(release,diagnostic,work):
    from native import execute
    from unittest.mock import patch
    import os
    records=[]
    work.mkdir()
    for version in ['reset','continuous']:
        for length in lengths:
            hz=32000
            ident=f'{version}-{hz}-{length:g}'
            d=work/ident
            setup(d,hz,length,version=='continuous')
            for cycle in [1,2,3]:
                execute(release,d,['-s','-t','0.001','-S','-x'],d/f'save{cycle}.log')
                for file in ['Model_00.xml','Parameters_00.xml']:
                    comp=read(d/file).find('Model/Components')
                    for name in names:
                        params=comp.find(name+'/Components/Soma1/Components/ExcChannel/Parameters')
                        assert float(params.findtext('ModelMaxLength'))==length
                        assert float(params.findtext('D'))==2e-5
                        assert int(params.findtext('ContinuousCable'))==int(version=='continuous')
                        records.append([version,length,cycle,file,name,hashlib.sha256((d/file).read_bytes()).hexdigest()])
            with patch.dict(os.environ,NMSDK_EDUCATION_CABLE_STATE='1'):
                data=capture(diagnostic,d,steps(hz),in_memory=True)
            with np.load(root/target/(ident+'.npz')) as ref:
                assert set(data)==set(ref)
                for k,v in data.items():assert np.array_equal(v,ref[k]),(ident,k)
    table(target+'/Reload','variant length_m cycle file cell xml_sha256',records)

if __name__=='__main__':
    exe,work=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
    if sys.argv[3]=='reload':reload_checks(Path(sys.argv[4]).resolve(),exe,work)
    else:run(exe,work,sys.argv[3])
