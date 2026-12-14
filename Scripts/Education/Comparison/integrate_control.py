"""One measured input current for the original IF component and the 2022 LIF control."""
import shutil
from campaign import read,save,root,xml,np,execute,hashlib,json,sys,Path,table,setp,load
from native import samples
from midpoint_results import readrows

spec=root/'Experiments/IntegrateControl.json'
plan=json.loads(spec.read_text(encoding='utf-8'))
pair=(spec.parent/plan['matlab']).resolve().parent
folder='Results/IntegrateControl'
out=root/folder
current=plan['source_current']
cells=plan['cells']
labels=['pulse','current','conductance','PulseLib','level','NArticleNeuron','event','offset',*cells,'Equality']


def setup(d,hz):
    shutil.copytree(samples/plan['source_project'],d)
    p=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    buf=p.read_bytes()
    assert buf.count(tag)==1 and buf.count(b'>8000<')==2 and b'FractionalModelTime' not in buf
    p.write_bytes(buf.replace(b'>8000<',f'>{hz}<'.encode()).replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))
    for file in ('Model_00.xml','Parameters_00.xml'):
        doc=read(d/file)
        comp=doc.find('Model/Components')
        links=doc.find('Model/Links')
        def connect(source,target,port):
            name,slot=source.rsplit('.',1)
            edge=next((e for e in links if e.findtext('Item')==name and e.find('Item').get('Name')==slot),None)
            if edge is None:
                edge=xml.SubElement(links,'elem',Type='ULink')
                xml.SubElement(edge,'Item',Type='ULinkSide',Name=slot,Index='-1').text=name
            xml.SubElement(edge,'Connector',Type='ULinkSide',Name=port,Index='-1').text=target
        if links is not None:
            for src in [current,'NIaF.Soma1.ExcSynapse1.Output']:
                connect(src,'Recorder','InputMatrixData')
        for i,k in enumerate([*cells,'Equality']):
            cell=xml.Element(k,Class='NIntegrateAndFireNeuron')
            params=xml.SubElement(cell,'Parameters')
            xml.SubElement(params,'Coord',Type='MVector<double>',Size='3',PType='257',IoType='17').text=f'24 {36+9*i} 1'
            if k=='Equality':setp(cell,C=1.,U0=0.,Upr=1/hz)
            elif k!='Factory':setp(cell,**{f:cells[k][f] for f in ('C','U0','Upr')})
            comp.insert(len(comp)-1,cell)
            if links is not None:
                connect('PGenerator.Output' if k=='Equality' else current,k,'I')
                connect(k+'.U','Recorder','InputMatrixData')
        comp.set('Size',str(len(comp)))
        if links is not None:links.set('Size',str(len(links)))
        save(d/file,doc)


def observe(d,hz):
    arrays=[]
    for key in ['PGenerator.Output',current,'NIaF.Soma1.ExcSynapse1.Output','NIaF.LTZone.OutputPotential',
                'NIaF.LTZone.Output','IaF.Output',*[k+'.U' for k in [*cells,'Equality']]]:
        x=load(d,key)
        assert np.isfinite(x).all()
        if not arrays:clock=x[:,:2]
        else:assert np.array_equal(clock,x[:,:2])
        arrays.append(x[:,2:])
    data=np.column_stack(arrays)
    assert data.shape==(round(plan['duration_s']*hz),len(labels))
    original=np.loadtxt(pair/f'Clock/{hz}.csv.gz',delimiter=',')
    assert np.array_equal(original,np.column_stack([clock[:,1],data[:,[0,3,4,5,6,7]]]))
    assert np.array_equal(data[:,1],data[:,2]*plan['input']['SynapticInputCoeff'])
    for file in ['Model_00.xml','Parameters_00.xml']:
        comp=read(d/file).find('Model/Components')
        for name,c in cells.items():
            n=comp.find(name)
            assert n.get('Class')=='NIntegrateAndFireNeuron'
            for k in ('C','U0','Upr'):
                assert float(n.findtext('Parameters/'+k))==c[k]
    return np.column_stack([clock,data])


def run(exe,base):
    out.mkdir(exist_ok=True)
    records=[]
    binary=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in plan['rates_Hz']:
        for i in range(1,plan['repeat']+1):
            d=base/str(hz)/str(i)
            marker=d/'done'
            if not marker.exists():
                setup(d,hz)
                execute(exe,d,['-s','-t',str(plan['duration_s']),'-S','-x'],d/'run.log')
            else:assert marker.read_text()==binary
            data=observe(d,hz)
            if i==1:first=data
            else:assert first.tobytes()==data.tobytes()
            marker.write_text(binary)
            records.append([hz,i,len(data),hashlib.sha256(data.tobytes()).hexdigest(),binary])
            print(hz,i,flush=True)
        np.savez_compressed(out/f'{hz}.npz',data=data,columns=['tick','clock',*labels])
    table(folder+'/Repeat','Hz trial rows numeric_sha256 console_sha256',records)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
