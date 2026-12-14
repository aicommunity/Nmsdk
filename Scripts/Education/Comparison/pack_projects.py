"""Compare declared kFast/AsymRm values with child properties on the current UNet host."""
from parallel_parents import read as rows,write,out
from campaign import assemble,read,setp,Path,sys,hashlib,np,xml,execute,json
from buffered import capture
from midpoint import store_pair
from copy import deepcopy

folder=out/'Packs'
special='NSPNeuronGenD005C25e11'
added='NSPNeuronGenPreinh2_5AsymRmD001C1e9'
ports=['Soma1.ExcSynapse1.Output','Soma1.InhSynapse1.Output','Soma1.ExcChannel.Output',
       'Soma1.InhChannel.Output','LTZone.OutputPotential','LTZone.Output']


def declared():
    result={}
    for table in ['Fast-Defaults','Asym-Registrations']:
        for r in rows(table):
            name=r['class']
            fast=table=='Fast-Defaults'
            pre='Preinh' in name
            fields={'LTZone.Threshold':.0117}
            for sign in ['Exc','Inh']:
                ch='Soma1.'+sign+'Channel.'
                sy='Soma1.'+sign+'Synapse1.'
                fields[ch+'Capacity']=float(r['declared_capacity_F' if fast else 'MembraneCapacity'])
                fields[ch+'Resistance']=1e7 if fast else float(r[sign+'MembraneResistance'])
                fields[ch+'RestingResistance']=fields[ch+'Resistance']
                fields[ch+'FBResistance']=1e7
                fields[sy+'DissociationTC']=float(r['dissociation_s' if fast else 'SynapseDissociationTC'])
                fields[sy+'SecretionTC']=.001 if fast else float(r['SynapseSecretionTC'])
                fields[sy+'Resistance']=8.6e7 if fast else float(r[sign+'SynapseResistance'])
                fields[sy+'InhibitionCoeff']=2.5 if pre else 0.
                fields[sy+'UsePresynapticInhibition']=pre
            assert result.setdefault(name,fields)==fields
    assert len(result)==17
    return result


def registration():
    expected=declared()
    seen=set()
    report=[]
    for row in rows('Pack-Registration'):
        name,mode,phase,p=row['profile'],int(row['mode']),row['phase'],row['property']
        target=expected[name][p]
        value=float(row['value'])
        key=name,mode,phase,p
        assert key not in seen
        seen.add(key)
        fast='AsymRm' not in name
        assigned=mode==3 or (not fast and (mode==1 or (mode==0 and name!=added)))
        if assigned:assert target==value,(key,target,value)
        if fast:
            if not p.endswith(('.Capacity','.DissociationTC')):continue
            if not assigned:assert value==(1e-9 if p.endswith('.Capacity') else .005)
        else:
            if p=='LTZone.Threshold' or p.endswith(('.FBResistance','.InhibitionCoeff','.UsePresynapticInhibition')):continue
        report.append(['Fast' if fast else 'Asym',name,['parent','parallel','current','selected'][mode],
                       phase,p,value,target,value==target])
    assert len(seen)==17*4*4*19
    return report


def profiles():
    data=declared()
    for key in ['NSPNeuronGen','NSPNeuronGenPreinh2_5']:
        data[key]={r['property']:float(r['value']) for r in rows('Pack-Registration')
                   if r['profile']==(added if 'Preinh' in key else special) and r['mode']=='2' and r['phase']=='reset'}
        assert len(data[key])==19
    alt=data[special].copy()
    for k in alt:
        if k.endswith('.Capacity'):alt[k]=2.5e-10
    data['Sensitivity250pF']=alt
    return data


def node(obj,p):
    *path,key=p.split('.')
    for child in path:obj=obj.find('Components/'+child)
    return obj,key


def setup(d,hz,kind):
    data=profiles()
    cases=[dict(id=f'P{i:02d}',Ns=1,Nd=0,Nsyn=1,Mode=0,Gain=1,stimulus=dict(start=.02,frequency=50))
           for i in range(len(data))]
    from projects import colors
    palette=colors[:]
    colors.extend(palette*20)
    try:assemble(d,'Profiles',hz,cases,'C0',detail=True,reference=False)
    finally:colors[:]=palette
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    links=doc.find('Model/Links')
    second=deepcopy(comp.find('PGenerator'))
    second.tag='Late'
    setp(second,Coord='4 170 0',Delay=.2 if kind=='quiet' else .025)
    comp.insert(1,second)
    comp.set('Size',str(len(comp)))
    src=next(x for x in links if x.findtext('Item')=='PGenerator')
    edge=deepcopy(src)
    edge.find('Item').text='Late'
    for dst in edge.findall('Connector'):
        dst.text=dst.text.replace('ExcSynapse1','InhSynapse1')
    links.insert(1,edge)
    for i,(name,settings) in enumerate(data.items()):
        tag=f'NP{i:02d}'
        n=comp.find(tag)
        suf='Preinh2_5' if 'Preinh' in name else ''
        n.set('Class','NSPNeuronGen'+suf)
        parts=n.find('Components')
        parts.find('LTZone').set('Class','NPulseLTZoneThreshold')
        soma=parts.find('Soma1')
        soma.set('Class','NPMembraneBio'+suf)
        for side in ['Pos','Neg']:
            parts.find(side+'Generator').set('Class','NPNeuron'+side+'CGenerator')
        for side in ['Exc','Inh']:
            syn=soma.find('Components/'+side+'Synapse1')
            syn.set('Class','NPSynapseBio'+suf)
            setp(syn,Type=1. if side=='Inh' and kind!='negative' else -1.)
        for p,value in settings.items():
            obj,key=node(n,p)
            setp(obj,**{key:bool(value) if key=='UsePresynapticInhibition' else value})
        link=next(x for x in links if x.findtext('Item')==tag+'.Soma1.InhSynapse1')
        xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(doc,d)
    ini=d/'project.ini'
    marker=b'<MaxCalculationModelTime>'
    buf=ini.read_bytes()
    assert buf.count(marker)==1 and b'FractionalModelTime' not in buf
    ini.write_bytes(buf.replace(marker,b'<FractionalModelTime>1</FractionalModelTime>'+marker))


def trace(exe,d,hz):
    raw=capture(exe,d,hz*2//25,in_memory=True)
    data={name:np.column_stack([raw[f'NP{i:02d}.'+p] for p in ports]) for i,name in enumerate(profiles())}
    data.update(clock=raw['clock'][:,0],early=raw['PGenerator.Output'][:,0],late=raw['Late.Output'][:,0])
    return data


def digest(a):
    h=hashlib.sha256()
    for k,v in sorted(a.items()):h.update(k.encode()+b'\0'+v.tobytes())
    return h.hexdigest()

def run(exe,release,work):
    work.mkdir()
    folder.mkdir(exist_ok=True)
    data=profiles()
    (folder/'Settings.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    write('Pack-Checks','family profile version phase property value expected pass',registration())
    records=[]
    saved=[]
    for hz in [8000,16000,32000]:
        for kind in ['paired','negative','quiet']:
            for trial in [1,2]:
                d=work/str(hz)/kind/str(trial)
                setup(d,hz,kind)
                a=trace(exe,d,hz)
                if trial==1:
                    first=digest(a)
                    np.savez_compressed(folder/f'{kind}-{hz}.npz',**a)
                else:assert first==digest(a)
                records.append([hz,kind,trial,len(a['clock']),first,hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,kind,trial,flush=True)
            if hz==32000:
                d=work/'reload'/kind
                setup(d,hz,kind)
                for cycle in [1,2,3]:
                    execute(release,d,['-s','-t','0.001','-S','-x'],d/f'save{cycle}.log')
                    for file in ['Model_00.xml','Parameters_00.xml']:
                        comp=read(d/file).find('Model/Components')
                        for i,(name,settings) in enumerate(data.items()):
                            n=comp.find(f'NP{i:02d}')
                            full=dict(settings)
                            full['Soma1.InhSynapse1.Type']=-1. if kind=='negative' else 1.
                            for p,value in full.items():
                                obj,key=node(n,p)
                                actual=float(obj.findtext('Parameters/'+key))
                                assert actual==value,(name,p,actual,value)
                            saved.append([kind,cycle,file,name,len(full),hashlib.sha256((d/file).read_bytes()).hexdigest()])
                after=trace(exe,d,hz)
                assert digest(after)==first,[k for k in after if not np.array_equal(after[k],a[k])]
                records.append([hz,kind,'reloaded',len(after['clock']),digest(after),hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(kind,'reloaded',flush=True)
    write('Pack-Repeats','Hz input trial samples sha256 console_sha256',records)
    write('Pack-XML','input cycle file profile checked file_sha256',saved)


if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
