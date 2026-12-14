"""Ordinary console serialization followed by full diagnostic replay."""
from table2022 import *
from native import execute

def verify(comp,c,prefix):
    name=prefix+c['id']
    unit=comp.find(name)
    gain=c.get('Gain',1.)
    flag=int(c['properties']['UsePresynapticInhibition'])
    if prefix:
        part='Dendrite1_'+str(c['Nd']) if c['Nd'] else 'Soma1'
        syn=unit.find('Components/'+part+'/Components/ExcSynapse1')
        p=syn.find('Parameters')
        cls=syn.get('Class')
        expected=dict(Weight=1,Resistance=2e7/gain,SecretionTC=.001,DissociationTC=.005)
    else:
        p=unit.find('Parameters')
        cls='internal'
        expected=dict(Gain=gain,Ns=c['Ns'],Nd=c['Nd'],Nsyn=c['Nsyn'],Mode=c['Mode'])
    expected.update(InhibitionCoeff=1,UsePresynapticInhibition=flag)
    for k,v in expected.items():
        assert float(p.findtext(k))==v,(name,k,p.findtext(k),v)
    return [name,unit.get('Class'),cls,flag,gain,p.findtext('Resistance','')]

def check(release,diagnostic,work):
    hz=2000
    records=[]
    work.mkdir()
    for b in batches:
        group=b['group']
        d=work/group
        setup(d,b,hz)
        for cycle in [1,2,3]:
            execute(release,d,['-s','-t','0.001','-S','-x'],d/f'save{cycle}.log')
            for file in ['Model_00.xml','Parameters_00.xml']:
                comp=read(d/file).find('Model/Components')
                sha=hashlib.sha256((d/file).read_bytes()).hexdigest()
                for c in settings(b):
                    for prefix in ['','N','B','M','T']:
                        records.append([group,hz,cycle,file,sha,*verify(comp,c,prefix)])
        data=capture(diagnostic,d,round(hz*b['stop_s']),in_memory=True)
        with np.load(dest/'Cpp'/f'{group}-{hz}.npz') as raw:
            assert set(data)==set(raw.files)
            for k,v in data.items():assert np.array_equal(v,raw[k]),(group,k)
        print(group,len(data),digest(data),flush=True)
    table(result+'/Reload','group Hz cycle file xml_sha256 name component synapse inhibition gain resistance_ohm',records)

if __name__=='__main__':check(*(Path(arg).resolve() for arg in sys.argv[1:]))
