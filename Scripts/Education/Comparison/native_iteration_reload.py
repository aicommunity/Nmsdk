"""Validate relocated NFileGenerator schedules through production saves."""
from native_iteration import relocate,Path,sys,read,capture,digest,checksum,table,directory,folder,np,exe
from native import execute
from frame_results import read_rows
import hashlib

def ordered_hash(reference,path):
    # Saving reorders recorder connections. Match only by the unique signal names.
    with reference.open('rb') as f:
        names=f.readline().rstrip(b'\r\n').split(b'\t')
    h=hashlib.sha256()
    with path.open('rb') as f:
        for i,line in enumerate(f):
            body=line.rstrip(b'\r\n')
            columns=body.split(b'\t')
            if i==0:
                assert len(set(names))==len(names)==len(columns) and set(names)==set(columns)
                order=[columns.index(name) for name in names]
            assert len(columns)==len(names)
            h.update(b'\t'.join(columns[j] for j in order)+line[len(body):])
    return h.hexdigest(),' '.join(map(str,order))

def verify(src,dest,prod):
    results=[]
    for row in read_rows(folder/'Iterations.csv'):
        if row['step']!='repeat':continue
        rel=Path(row['group'])/row['Hz']
        original=src/rel/'repeat'
        model=dest/rel/'work'
        relocate(original,model)
        for i in range(4):
            if i:
                execute(prod,model,['-s','-t','0.01','-S','-x'],model/f'save{i}.log')
            d=dest/rel/str(i)
            relocate(model,d)
            for k in ['ReturnLevel','ReturnTimes']:
                assert digest(original/(k+'.ini'))==digest(model/(k+'.ini'))==digest(d/(k+'.ini'))
                for f in ['Model_00.xml','Parameters_00.xml']:
                    doc=read(model/f)
                    name=doc.findtext('Model/Components/'+k+'/Parameters/FileName')
                    assert Path(name).samefile(model/(k+'.ini'))
            data=capture(exe,d,int(row['Hz']),in_memory=True)
            raw=digest(d/'trace.tsv')
            normalized,order=ordered_hash(original/'trace.tsv',d/'trace.tsv')
            assert checksum(data)==row['arrays_sha256'] and normalized==row['trace_sha256'],(rel,i)
            assert i or raw==normalized
            results.append([row['group'],row['Hz'],i,checksum(data),raw,normalized,order,digest(model/'Model_00.xml'),
                digest(model/'Parameters_00.xml'),digest(exe),digest(prod)])
            print(rel,i,'PASS',flush=True)
    assert len(results)==16
    table(directory+'/Relocated','group Hz save arrays_sha256 trace_sha256 reordered_sha256 original_columns_by_index model_sha256 parameters_sha256 observer_sha256 production_sha256',results)

if __name__=='__main__':verify(*[Path(p).resolve() for p in sys.argv[1:]])
