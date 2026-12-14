"""Whole-cell control of explicit synapses on the ordinary and integrated channels."""
from campaign import assemble,read,setp,root,sys,Path,table,hashlib,np,json,xml,execute
from midpoint import store_pair
from buffered import capture

folder='Results/NewSyn'
out=root/folder
spec=json.loads((root/'Experiments/NewSyn.json').read_text())
models=spec['models']


def cases():
    for ns in [1,3]:
        for key,(profile,mode) in models.items():
            yield dict(id=key+str(ns),Ns=ns,Nd=0,Nsyn=1,Mode=1,Gain=1),profile,mode


def setup(d,hz,silent=False,control=False):
    selected=[(c,p,m) for c,p,m in cases() if not control or c['id'][:-1]=='External']
    from projects import colors
    palette=colors[:]
    colors.extend(palette*14)
    try:assemble(d,'NewSyn',hz,[c for c,_,_ in selected],'C0',detail=True,reference=control)
    finally:colors[:]=palette
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    if silent:setp(comp.find('PGenerator'),Delay=spec['input']['silent_control_onset_s'])
    links=doc.find('Model/Links')
    for c,profile,mode in selected:
        name='N'+c['id']
        n=comp.find(name)
        kind='Syn' if mode is not None else ''
        n.set('Class','NNew'+kind+('S' if c['Ns']==1 else 'L')+'PNeuron')
        parts=n.find('Components')
        zone=parts.find('LTZone')
        zone.set('Class','NPLTZone')
        if control:setp(zone,UseLTZIntegtation=False)
        for side in ['Pos','Neg']:
            parts.find(side+'Generator').set('Class','NPNeuron'+side+'CGenerator')
        if profile=='paper':
            setp(zone,Threshold=2.,ThresholdOff=-.1,UseAveragePotential=True)
            setp(parts.find('PosGenerator'),Amplitude=.93)
        for i in range(1,c['Ns']+1):
            soma=parts.find('Soma'+str(i))
            soma.set('Class','NPSynNeuronMembrane' if kind else 'NPMembrane')
            for side in ['Exc','Inh']:
                syn=soma.find('Components/'+side+'Synapse1')
                syn.set('Class','NPSynapse')
                ch=soma.find('Components/'+side+'Channel')
                ch.set('Class','NP'+kind+side+'Channel')
                if mode is not None and mode!=0:setp(ch,SynapticInputMode=mode)
                if profile=='paper':
                    setp(syn,UsePulseSignal=False,Resistance=2e7,SecretionTC=.001,DissociationTC=.005,
                         UsePresynapticInhibition=False)
                    setp(ch,Resistance=1e7,RestingResistance=1e7,FBResistance=1e7,Capacity=1e-9,
                         UseAverageSynapsis=False)
                edge=xml.SubElement(links,'elem',Type='ULink')
                xml.SubElement(edge,'Item',Type='ULinkSide',Name='SumSynapticInput',Index='-1').text=(
                    f'{name}.Soma{i}.{side}Channel')
                xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(doc,d)
    ini=d/'project.ini'
    buf=ini.read_bytes()
    marker=b'<MaxCalculationModelTime>'
    assert buf.count(marker)==1 and b'FractionalModelTime' not in buf
    ini.write_bytes(buf.replace(marker,b'<FractionalModelTime>1</FractionalModelTime>'+marker))

def readback(d,exe):
    setup(d,32000)
    execute(exe,d,['-s','-t','0.001','-S','-x'],d/'save.log')
    rows=[]
    for f in ['Model_00.xml','Parameters_00.xml']:
        comp=read(d/f).find('Model/Components')
        for c,profile,mode in cases():
            n=comp.find('N'+c['id'])
            assert int(n.findtext('Parameters/NumSomaMembraneParts'))==c['Ns']
            for node in n.iter():
                if node.get('Class') is None:continue
                path=node.tag
                parent=node
                while parent is not n:
                    parent=parent.getparent().getparent()
                    path=parent.tag+'.'+path
                if node.tag.endswith('Channel') and '.Soma' in path:
                    assert node.findtext('Parameters/SynapticInputMode')==(None if mode is None else str(mode))
                rows.append([f,path,node.get('Class'),'Class',node.get('Class')])
                for p in node.find('Parameters'):
                    if p.tag in spec['settings']:rows.append([f,path,node.get('Class'),p.tag,p.text])
    assert [r[1:] for r in rows if r[0]=='Model_00.xml']==[r[1:] for r in rows if r[0]=='Parameters_00.xml']
    table(folder+'/Readback','source path registration parameter value',rows)


def run(base,exe,release):
    base.mkdir()
    readback(base/'save',release)
    runs=[]
    for hz in spec['Hz']:
        for label in ('pulse','silent'):
            for trial in range(1,spec['repeat']+1):
                d=base/str(hz)/label/str(trial)
                setup(d,hz,label=='silent')
                arr=capture(exe,d,round(spec['duration_s']*hz),in_memory=True)
                assert all(x.shape[1]==1 for x in arr.values())
                data={k:v[:,0] for k,v in arr.items()}
                h=hashlib.sha256()
                for k,v in sorted(data.items()):
                    h.update(k.encode()+b'\0'+v.tobytes())
                if trial==1:
                    first=h.hexdigest()
                    np.savez_compressed(out/f'{label}-{hz}.npz',**data)
                else:assert first==h.hexdigest()
                runs.append([hz,label,trial,len(data),len(data['tick']),first,hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,label,trial,flush=True)
    table(folder+'/Repeat','Hz input trial signals samples sha256 console_sha256',runs)


if __name__=='__main__':
    run(*[Path(p).resolve() for p in sys.argv[1:]])
