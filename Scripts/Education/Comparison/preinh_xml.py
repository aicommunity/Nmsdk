"""Separate parent instantiation, child class declarations and explicit XML settings."""
from preinh_response import *
from native import execute,save
from midpoint_results import readrows


def variant(d,kind,hz,trial):
    tags=setup(d,hz,trial)
    for f in ['Model_00.xml','Parameters_00.xml']:
        doc=read(d/f)
        for key in tags:
            n=doc.find('Model/Components/N'+key)
            children=n.find('Components')
            if kind=='model' and f.startswith('Parameters'):
                n.remove(children)
            elif kind in ['full','threshold']:
                setp(children.find('LTZone'),Threshold=.0117)
                for side in ['Exc','Inh']:
                    if kind=='full' and key in ['Applied','Selected']:
                        setp(children.find('Soma1/Components/'+side+'Synapse1'),DissociationTC=.002)
                        setp(children.find('Soma1/Components/'+side+'Channel'),Capacity=2.5e-10)
        save(d/f,doc)


    return tags


def run(trial,modern,work):
    work.mkdir()
    records=[]
    repeats=[]
    for kind in ['model','sparse','threshold','full']:
        for exe in [trial,modern]:
            d=work/kind/exe.stem
            tags=variant(d,kind,32000,exe==trial)
            for cycle in [1,2,3]:
                execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'save{cycle}.log')
                for file in ['Model_00.xml','Parameters_00.xml']:
                    comp=read(d/file).find('Model/Components')
                    for key in tags:
                        obj=comp.find('N'+key)
                        for node in obj.iter():
                            if node.get('Class') is None:continue
                            for field in ['Threshold','Capacity','DissociationTC','InhibitionCoeff','UsePresynapticInhibition']:
                                p=node.findtext('Parameters/'+field)
                                if p is None:continue
                                records.append([kind,exe.stem,cycle,file,key,node.tag,field,p])
    write('Preinh-XML','input console cycle file cell node property value',records)
    for hz in [8000,16000,32000]:
        for exe in [trial,modern]:
            for i in [1,2]:
                d=work/'signals'/str(hz)/exe.stem/str(i)
                tags=variant(d,'full',hz,exe==trial)
                a=capture(exe,d,hz//5,in_memory=True)
                values={k:np.column_stack([a['N'+k+'.'+p] for p in ports]) for k in tags}
                values.update(pulse=a['PGenerator.Output'][:,0],clock=a['clock'][:,0])
                if i==1 and exe==trial:
                    ref=values
                    np.savez_compressed(out/f'Preinh/explicit-{hz}.npz',**ref)
                for k,v in values.items():assert np.array_equal(v,ref[k]),(hz,i,k)
                h=hashlib.sha256()
                for k,v in sorted(values.items()):h.update(k.encode()+b'\0'+v.tobytes())
                repeats.append([hz,exe.stem,i,len(tags),h.hexdigest(),hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,exe.stem,i,flush=True)
    write('Preinh-Explicit','Hz console trial cells signals_sha256 console_sha256',repeats)


if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
