"""Preserve four NFileGenerator schedules through three standard project saves."""
from native_iteration_reload import (relocate,ordered_hash,execute,read,capture,digest,checksum,
                                     table,Path,sys,read_rows,exe)
from native_forced import target,report

def verify(src,dest,prod):
    key='n05precision'
    source=src/key/'32000/mean/1'
    record,=[r for r in read_rows(target/'Runs.csv') if (r['batch'],r['Hz'],r['mode'],r['repeat'])==(key,'32000','mean','1')]
    replay(source,dest,prod,record,report,32000,['ReturnLevel','ReturnTimes','ForwardLevel','ForwardTimes'])

def replay(source,dest,prod,record,output,hz,inputs):
    assert digest(source/'trace.tsv')==record['trace_sha256']
    model=dest/'work'
    relocate(source,model)
    results=[]
    for i in range(4):
        if i:execute(prod,model,['-s','-t','0.01','-S','-x'],dest/f'save{i}.log')
        folder=dest/str(i)
        relocate(model,folder)
        for base in [model,folder]:
            for f in ['Model_00.xml','Parameters_00.xml']:
                doc=read(base/f)
                for k in inputs:
                    name=doc.findtext('Model/Components/'+k+'/Parameters/FileName')
                    assert Path(name).samefile(base/(k+'.ini'))
                    assert digest(base/(k+'.ini'))==digest(source/(k+'.ini'))
                for addr in ('NMotor.Dendrite1_3.InhSynapse1','NRenshaw.Soma1.ExcSynapse1'):
                    item=doc.find('Model/Components/'+addr.replace('.','/Components/'))
                    assert int(item.findtext('Parameters/UseMeanConductance'))==1
        data=capture(exe,folder,hz,in_memory=True)
        raw=digest(folder/'trace.tsv')
        normalized,order=ordered_hash(source/'trace.tsv',folder/'trace.tsv')
        assert len(data)==29+len(inputs) and checksum(data)==record['arrays_sha256'] and normalized==record['trace_sha256']
        results.append([i,checksum(data),raw,normalized,order,digest(model/'Model_00.xml'),
                        digest(model/'Parameters_00.xml'),digest(exe),digest(prod)])
        print(i,raw==normalized,flush=True)
    table(output+'/Relocated','save arrays_sha256 trace_sha256 reordered_sha256 original_columns_by_index model_sha256 parameters_sha256 observer_sha256 production_sha256',results)

if __name__=='__main__':
    if sys.argv[1]=='--closure':
        from native_closure import report as output,target as archive
        src,dest,prod=[Path(p).resolve() for p in sys.argv[2:]]
        row,=[r for r in read_rows(archive/'Runs-64000.csv') if r['mode']=='mean' and r['step']=='repeat']
        replay(src/'64000/mean/repeat',dest,prod,row,output,64000,['ReturnLevel','ReturnTimes'])
    else:verify(*[Path(p).resolve() for p in sys.argv[1:]])
