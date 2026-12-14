"""Read back historical cable outputs on copies. No changes to the archive."""
import shutil
from cable_time import samples,root,target,read,Path,xml,capture,np,hashlib,sys,deepcopy
from native import save
from campaign import table

def channels(model):
    items={}
    def visit(comp,path,enabled):
        for x in comp:
            key=path+x.tag
            active=enabled and x.findtext('Parameters/Activity')!='0'
            if x.get('Class') in ('NPulseChannelCable','NPulseChannelCableMulti'):
                par=x.find('Parameters')
                length=float(par.findtext('ModelMaxLength'))
                dx=float(par.findtext('dx'))
                assert key not in items
                source='D' if par.findtext('CalcMode')=='1' else 'CableMembraneResistance'
                valid=float(par.findtext(source))>0 and length>=dx and dx>0
                items[key]=(active,length,dx,valid)
            parts=x.find('Components')
            if parts is not None:visit(parts,key+'.',active)
    visit(model.find('Model/Components'),'',True)
    return items

def prepare(src,d,items):
    d.mkdir(parents=True)
    for f in src.iterdir():
        if f.is_file() and f.suffix.lower() in ('.ini','.xml'):shutil.copyfile(f,d/f.name)
    for f in ['Model_00.xml','Parameters_00.xml']:
        doc=read(d/f)
        comp=doc.find('Model/Components')
        assert comp.find('Recorder') is None
        comp.append(deepcopy(read(samples/'Article2022/Fig5'/f).find('Model/Components/Recorder')))
        comp.set('Size',str(len(comp)))
        if f=='Model_00.xml':
            links=doc.find('Model/Links')
            for key in ['PGenerator',*items]:
                edge=next((x for x in links if x.findtext('Item')==key and x.find('Item').get('Name')=='Output'),None)
                if edge is None:
                    edge=xml.SubElement(links,'elem',Type='ULink')
                    xml.SubElement(edge,'Item',Type='ULinkSide',Name='Output',Index='-1').text=key
                xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            links.set('Size',str(len(links)))
        save(d/f,doc)

def run(before,rest,updated,work):
    work.mkdir()
    folder=root/target/'Historical'
    folder.mkdir(exist_ok=True)
    records=[]
    runs=[]
    for p in sorted((samples/'CableModel').glob('*/Model_00.xml')):
        items=channels(read(p))
        if not items:continue
        src=p.parent
        name=src.name
        assert b'<GlobalTimeStep>2000</GlobalTimeStep>' in (src/'project.ini').read_bytes()
        print(name,len(items),flush=True)
        for version,exe in [('before',before),('rest',rest),('updated',updated)]:
            d=work/name/version
            prepare(src,d,items)
            a=capture(exe,d,60,in_memory=True)
            assert set(a)=={'tick','clock','PGenerator.Output'}|{k+'.Output' for k in items}
            runs.append([name,version,hashlib.sha256(exe.read_bytes()).hexdigest(),
                         hashlib.sha256((d/'trace.tsv').read_bytes()).hexdigest()])
            if version=='before':prior=a
            if version=='rest':middle=a
            np.savez_compressed(folder/(name+'-'+version+'.npz'),**a)
        for k in ['tick','clock','PGenerator.Output']:assert np.array_equal(a[k],prior[k])
        for k,(active,length,dx,valid) in items.items():
            x,y=[t[k+'.Output'][:,0] for t in (prior,a)]
            delta=abs(x-y)
            records.append([name,k,active,length,dx,valid,a['PGenerator.Output'].max(),np.ptp(x),np.ptp(y),
                            np.count_nonzero(middle[k+'.Output'][:,0]!=x),np.count_nonzero(delta),delta.max()])
        table(target+'/Historical','project path active length_m dx_m valid_grid input_max old_range_au new_range_au rest_changed_rows changed_rows max_change_au',records)
        table(target+'/Historical-Runs','project version exe_sha256 trace_sha256',runs)
    assert len(runs)==66

if __name__=='__main__':run(*(Path(p).resolve() for p in sys.argv[1:]))
