"""Paired SLX and publication controls with identical registered components."""
from campaign import assemble,root,sys,read,np,Path,xml,setp,hashlib,json,table,deepcopy,csv
from buffered import capture
from midpoint import configure,store_pair
from projects import colors

cfg=json.loads((root/'Experiments/Table2022.json').read_text())
batches=json.loads((root/'Experiments'/cfg['base']).read_text())['batches']
result='Results/Table2022'
dest=root/result

def cases(batch):
    for k in batch.get('profiles',['C2','C3']):
        for c in batch['cases']:
            if c['id']=='CSNM':
                for i,g in enumerate(cfg['gains']):
                    name=(k if i==int(k=='C3') else k+'Swap')
                    yield name,dict(c,Gain=g)
            else:yield k,c

def settings(batch):
    for profile,c in cases(batch):
        props=dict(c['properties'],UsePresynapticInhibition=profile.startswith('C3'),InhibitionCoeff=cfg['ksi'])
        yield dict(c,id=profile+'_'+c['id'],properties=props,clipped=True)

def setup(d,b,hz):
    palette=colors[:]
    try:
        colors.extend(palette)
        create(d,b,hz)
    finally:colors[:]=palette

def create(d,b,hz):
    experiments=list(settings(b))
    assemble(d,b['group'],hz,experiments,'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    def include(alt,prefix):
        for cell in alt.find('Model/Components'):
            if cell.tag.startswith('N'):
                item=deepcopy(cell)
                item.tag=prefix+item.tag[1:]
                comp.insert(len(comp)-1,item)
        for link in alt.find('Model/Links'):
            src=link.findtext('Item')
            if src=='PGenerator':
                original=next(x for x in links if x.findtext('Item')==src)
                for pin in link.findall('Connector'):
                    if pin.text.startswith('N'):
                        copy=deepcopy(pin)
                        copy.text=prefix+copy.text[1:]
                        original.append(copy)
            elif src.startswith('N'):
                edge=deepcopy(link)
                for pin in edge:
                    if pin.text!='Recorder':
                        assert pin.text.startswith('N')
                        pin.text=prefix+pin.text[1:]
                links.append(edge)
    for bio2 in [False,True]:
        if bio2:
            folder=d/'bio2'
            assemble(folder,b['group'],hz,experiments,'C2',bio2=True,reference=False)
            alt=read(folder/'Model_00.xml')
            include(alt,'B')
        else:alt=deepcopy(tree)
        configure(alt,dict(b,cases=experiments),hz,4)
        for c in experiments:
            if c['Mode']!=2:continue
            cell=alt.find('Model/Components/N'+c['id'])
            soma=cell.find('Components/Soma1')
            setp(cell,LTZoneClassName='NPulseLTZoneIaFGrid')
            cell.find('Components/LTZone').set('Class','NPulseLTZoneIaFGrid')
            setp(soma,ExcChannelClassName='NPulseChannelIaFGrid',SynapseClassName='NPulseSynapseMidpoint')
            soma.find('Components/ExcSynapse1').set('Class','NPulseSynapseMidpoint')
            channel=soma.find('Components/ExcChannel')
            channel.set('Class','NPulseChannelIaFGrid')
            setp(channel,SpikeThreshold=-.055,UseMidpointCurrent=True)
        include(alt,'T' if bio2 else 'M')
    def record_port(name,port):
        edge=next((x for x in links if x.findtext('Item')==name and x.find('Item').get('Name')==port),None)
        if edge is None:
            edge=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(edge,'Item',Type='ULinkSide',Name=port,Index='-1').text=name
        xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    for c in experiments:
        tag=c['id']
        record_port(tag,'Conductance')
        for prefix in 'NBMT':
            uid=prefix+tag
            if c['Mode']==1:setp(comp.find(uid+'/Components/LTZone'),Threshold=10.)
            part='Dendrite1_'+str(c['Nd']) if c['Nd'] else 'Soma1'
            record_port(uid+'.'+part+'.ExcSynapse1','Output')
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    store_pair(tree,d)
    f=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    buf=f.read_bytes()
    assert buf.count(tag)==1 and b'FractionalModelTime' not in buf
    f.write_bytes(buf.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))

def record(d,b,hz,exe):
    setup(d,b,hz)
    n=round(hz*b['stop_s'])
    a=capture(exe,d,n,in_memory=True)
    t=a['clock'][:,0]
    assert np.max(abs(t-(np.arange(n)+1)/hz))<1e-10
    front=round(hz*b['cases'][0]['stimulus']['start'])
    expected=np.zeros(n)
    expected[front:front+hz//1000]=1
    assert np.array_equal(a['PGenerator.Output'][:,0],expected)
    for c in settings(b):
        tag=c['id']
        assert a[tag+'.Output'].shape[1]>=3
        for prefix in 'NBMT':
            key=prefix+tag+'.LTZone.'
            assert a[key+'OutputPotential'].shape==(n,1)
            level=a[key+'Output'][:,0]
            if prefix in 'MT' and c['Mode']!=2:
                off=a[key+'SwitchOffset']
                assert np.array_equal((off[:,0]>=0).astype(int)-(off[:,1]>=0).astype(int),np.diff(level,prepend=0))
    return a

def digest(a):
    h=hashlib.sha256()
    for k in sorted(a):
        h.update(k.encode())
        h.update(a[k].tobytes())
    return h.hexdigest()

def run(exe,work):
    folder=dest/'Cpp'
    folder.mkdir(exist_ok=True,parents=True)
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    results=[]
    for hz in cfg['rates_Hz']:
        for b in batches:
            group=b['group']
            name=f'{group}-{hz}'
            for trial in range(1,cfg['repeat']+1):
                d=work/name/str(trial)
                marker=d/'done.json'
                if marker.exists():
                    row=json.loads(marker.read_text())
                    assert row[0:4]==[group,hz,trial,version]
                else:
                    a=record(d,b,hz,exe)
                    row=[group,hz,trial,version,digest(a),len(a),len(a['clock'])]
                    if trial==1:np.savez_compressed(folder/(name+'.npz'),**a)
                    marker.write_text(json.dumps(row))
                if trial==1:first=row
                else:assert first[3:]==row[3:]
                results.append(row)
            print(name,flush=True)
            table(result+'/CppRuns','group Hz trial exe_sha256 sha256 signals samples',results)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
