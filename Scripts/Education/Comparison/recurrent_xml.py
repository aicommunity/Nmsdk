"""Paired XML configurations and three isolated production-console saves per topology."""
from campaign import read,Path,sys,exe,table,json
from native import execute
from recurrent import prepare,protocol
from recurrent2015 import spec
from matlab_results import digest
import shutil

def compare(current,old):
    pairs=[]
    for p in (20,35):
        for k in (0,1):
            for hz in [8000,32000]:
                for trial in [1,2]:
                    for fn in ('Model_00.xml','Parameters_00.xml'):
                        leaf=f'T{p}K{k}/{hz}-{trial}/{fn}'
                        def nodes(file):
                            tree=read(file).getroottree()
                            return {tree.getpath(e):(sorted(e.attrib.items()),(e.text or '').strip()) for e in tree.iter()}
                        v=nodes(current/leaf)
                        w=nodes(old/('Old'+leaf))
                        assert v.keys()==w.keys()
                        diff=[path for path in v if v[path]!=w[path]]
                        assert len(diff)==2
                        for path in diff:
                            assert path.endswith(('/NMotor/Components/Dendrite1_3/Components/ExcSynapse1/Parameters/InhibitionCoeff',
                                                  '/Motor/Parameters/MaskInhibitionCoefficients')),path
                            assert v[path][0]==w[path][0]
                            a=v[path][1].split();b=w[path][1].split()
                            assert float(a[0])==.2 and float(b[0])==1 and a[1:]==b[1:]
                        pairs.append([p,k,hz,trial,fn,len(v),len(diff),.2,1])
    table('Results/Recurrent2015/One-Factor','period_ms return_ksi Hz trial XML nodes changed_nodes current_ksi old_ksi',pairs)

def cycles(base):
    records=[]
    for f in [spec,protocol]:
        for b in json.loads(f.read_text())['batches']:
            if b['period_ms']!=20:continue
            k=b['return_ksi'];d=base/b['group']
            assert not d.exists()
            prepare(d,b,8000)
            def signature():
                model=read(d/'Model_00.xml').find('Model')
                edges=sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                             for e in model.find('Links') for v in e.findall('Connector'))
                types=sorted((a.tag,a.get('Class')) for a in model.iter() if a.get('Class'))
                return edges,types
            original=signature()
            for i in [1,2,3]:
                execute(exe,d,['-s','-t','0.18','-S','-x'],d/f'cycle{i}.log')
                assert signature()==original,(d,i)
                for name in ['Model_00.xml','Parameters_00.xml']:
                    tree=read(d/name).find('Model/Components')
                    syn=tree.find('NMotor/Components/Dendrite1_3/Components')
                    def values(el,key):return list(map(float,el.findtext('Parameters/'+key).replace(',','.').split()))
                    assert values(syn.find('ExcSynapse1'),'InhibitionCoeff')==[b['motor_ksi']]
                    if k:assert values(syn.find('InhSynapse1'),'InhibitionCoeff')==[k]
                    assert values(tree.find('Motor'),'MaskInhibitionCoefficients')==[b['motor_ksi']]+([k] if k else [])
                    for uid in ['Motor','Renshaw']:
                        assert values(tree.find('N'+uid+'/Components/LTZone'),'TimeConstant')==[.005]
                records.append([b['group'],i,len(original[0]),len(original[1]),b['motor_ksi'],k,digest(exe)])
                print(*records[-1][:-1],flush=True)
    assert len(records)==15
    table('Results/Recurrent/SaveCycles','group cycle links objects excitation_ksi return_ksi console_sha256',records)

if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
    cycles(Path(sys.argv[3]).resolve())
