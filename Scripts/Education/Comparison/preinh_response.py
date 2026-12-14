"""Compare registered prototypes against ordinary projects with explicit children."""
from preinh_registration import base,write
from parallel_parents import out,read as rows
from campaign import assemble,read,setp,Path,sys,hashlib,np
from buffered import capture
from midpoint import store_pair

keys=['Base','Applied','Current','Selected','Explicit','Capacity','Decay']
ports=['Soma1.ExcSynapse1.Output','Soma1.ExcChannel.Output','Soma1.InhChannel.Output',
       'LTZone.OutputPotential','LTZone.Output']


def setup(d,hz,trial):
    tags=keys if trial else keys[2:3]+keys[4:]
    cases=[dict(id=k,Ns=1,Nd=0,Nsyn=1,Mode=0,Gain=1,stimulus=dict(frequency=50)) for k in tags]
    from projects import colors
    palette=colors[:]
    colors.extend(palette*2)
    try:assemble(d,'PreinhTest',hz,cases,'C0',detail=True,reference=False)
    finally:colors[:]=palette
    doc=read(d/'Model_00.xml')
    for key in tags:
        n=doc.find('Model/Components/N'+key)
        native=not trial or key in keys[4:]
        n.set('Class','NSPNeuronGenPreinh2_5' if native else 'TrialFastPreinh'+str(keys.index(key)))
        comp=n.find('Components')
        comp.find('LTZone').set('Class','NPulseLTZoneThreshold')
        soma=comp.find('Soma1')
        soma.set('Class','NPMembraneBioPreinh2_5')
        for side in ['Pos','Neg']:
            comp.find(side+'Generator').set('Class','NPNeuron'+side+'CGenerator')
        for side in ['Exc','Inh']:
            syn=soma.find('Components/'+side+'Synapse1')
            syn.set('Class','NPSynapseBioPreinh2_5')
            if key in ['Explicit','Decay']:setp(syn,DissociationTC=.002)
            if key in ['Explicit','Capacity']:setp(soma.find('Components/'+side+'Channel'),Capacity=2.5e-10)
    store_pair(doc,d)
    ini=d/'project.ini'
    marker=b'<MaxCalculationModelTime>'
    buf=ini.read_bytes()
    assert buf.count(marker)==1 and b'FractionalModelTime' not in buf
    ini.write_bytes(buf.replace(marker,b'<FractionalModelTime>1</FractionalModelTime>'+marker))
    return tags


def run(trial,modern,work):
    work.mkdir()
    dest=out/'Preinh'
    dest.mkdir(exist_ok=True)
    records=[]
    for hz in [8000,16000,32000]:
        for exe in [trial,modern]:
            for i in [1,2]:
                d=work/str(hz)/exe.stem/str(i)
                tags=setup(d,hz,exe==trial)
                a=capture(exe,d,hz//5,in_memory=True)
                values={k:np.column_stack([a['N'+k+'.'+p] for p in ports]) for k in tags}
                values.update(pulse=a['PGenerator.Output'][:,0],clock=a['clock'][:,0])
                if i==1 and exe==trial:
                    ref=values
                    np.savez_compressed(dest/f'{hz}.npz',**ref)
                for k,v in values.items():assert np.array_equal(v,ref[k]),(hz,i,k)
                h=hashlib.sha256()
                for k,v in sorted(values.items()):h.update(k.encode()+b'\0'+v.tobytes())
                records.append([hz,exe.stem,i,len(tags),h.hexdigest(),hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,exe.stem,i,flush=True)
    write('Preinh-Repeats','Hz console trial cells signals_sha256 console_sha256',records)


if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
