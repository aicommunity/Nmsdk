"""Compare prototype properties with sparse XML readbacks and isolate inhibitory Type."""
from campaign import read,save,root,np,Path,sys,setp,hashlib
from parallel_parents import write
from midpoint_results import readrows
from buffered import capture
import new_syn,project_controls


def audit():
    proto={(r['component'],r['property']):r['value'] for r in readrows(root/'Parameters/Factory-Lifecycle.csv') if r['stage']=='prototype'}
    values=readrows(root/'Results/ProjectControls/Parameters.csv')
    actual=readrows(root/'Results/NewSyn/Readback.csv')
    for family in ['Bio','Bio2','IaF','NOrd1','NLegacy1','NOrd3','NLegacy3']:
        if family.startswith('N'):
            items={r['path'][len(family):].strip('.')+'.'+r['parameter']:r['value'] for r in actual if
                   r['source']=='Model_00.xml' and r['path'].split('.')[0]==family}
            items={k.lstrip('.'):v for k,v in items.items()}
        else:
            items={r['path']:r['value'] for r in values if r['family']==family and r['profile']=='C0'}
        for key,v in items.items():
            path,_,field=(items['Class']+'.'+key).rpartition('.')
            if field in ('Class','Driven'):continue
            val=proto.get((path,field))
            status='missing' if val is None else 'equal' if val==v else 'different'
            if status=='different':assert key.endswith('InhSynapse1.Type') and (val,v)==('1','-1')
            yield [family,items['Class'],key,val,v,status]


def run(exe,work):
    work.mkdir()
    records=[]
    for family in ['Bio','Bio2','NewSyn']:
        for hz in ([8000,32000] if family=='NewSyn' else [2000,4000,8000]):
            if family=='NewSyn':
                baseline=dict(np.load(new_syn.out/f'pulse-{hz}.npz'))
            else:
                f=next(r for r in project_controls.plan['families'] if r['name']==family)
                baseline=dict(np.load(root/f'Results/ProjectControls/{family}-{hz}.npz'))
            for trial in [1,2]:
                d=work/family/str(hz)/str(trial)
                if family=='NewSyn':new_syn.setup(d,hz)
                else:project_controls.prepare(d,f,hz)
                for file in ['Model_00.xml','Parameters_00.xml']:
                    doc=read(d/file)
                    comp=doc.find('Model/Components')
                    syn=comp.findall('.//InhSynapse1' if family=='NewSyn' else 'C0/Components/Soma1/Components/InhSynapse1')
                    assert len(syn)==(28 if family=='NewSyn' else 1)
                    for n in syn:
                        assert n.find('Parameters/Type') is None
                        setp(n,Type=1)
                    save(d/file,doc)
                count=len(baseline['tick' if family=='NewSyn' else 'pulse'])
                a=capture(exe,d,count,in_memory=True)
                if family=='NewSyn':
                    pairs=[(k,v,a[k][:,0]) for k,v in baseline.items()]
                else:
                    pairs=[('pulse',baseline['pulse'][:,2],a['PGenerator.Output'][:,0]),
                           ('potential',baseline['C0'][:,0],a['C0.LTZone.OutputPotential'][:,0]),
                           ('level',baseline['C0'][:,1],a['C0.LTZone.Output'][:,0])]
                h=hashlib.sha256()
                for k,v,x in pairs:
                    assert np.array_equal(v,x),(family,hz,k,np.max(abs(x-v)))
                    h.update(k.encode()+b'\0'+x.tobytes())
                records.append([family,hz,trial,len(syn),len(pairs),count,h.hexdigest(),hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(family,hz,trial,flush=True)
    write('Preinh-Type-Replay','family Hz trial synapses signals samples sha256 console_sha256',records)


def readback(exe,work):
    from native import execute
    records=[]
    for family in ['Bio','Bio2','NewSyn']:
        d=work/family/'8000'/'1'
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/'save.log')
        for file in ['Model_00.xml','Parameters_00.xml']:
            comp=read(d/file).find('Model/Components')
            syn=comp.findall('.//InhSynapse1' if family=='NewSyn' else 'C0/Components/Soma1/Components/InhSynapse1')
            assert len(syn)==(28 if family=='NewSyn' else 1)
            for n in syn:
                assert float(n.findtext('Parameters/Type'))==1
                records.append([family,file,n.getparent().getparent().getparent().getparent().tag,
                                n.getparent().getparent().tag,n.findtext('Parameters/Type')])
    write('Preinh-Type-Readback','family file cell membrane Type',records)


if __name__=='__main__':
    write('Preinh-Type','family registration property prototype project comparison',list(audit()))
    run(*[Path(p).resolve() for p in sys.argv[1:]])
    readback(*[Path(p).resolve() for p in sys.argv[1:]])
