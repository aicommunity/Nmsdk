"""Trace resize and assignment behaviour across the indexed MDMatrix history."""
import csv,hashlib,subprocess as sp,sys,re
from pathlib import Path
from functools import lru_cache

audit=Path('Docs/Audit/Branch-History')
header='Core/Math/MDMatrix.h'
archive='.lab/history/Rdk.git'
def git(repo,*args):
    return sp.check_output(['git','-C',repo,'--no-lazy-fetch',*args])

def table(name,head,rows):
    with (audit/('Shape-'+name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])

def normalized(blob):
    s=re.sub(rb'//[^\n]*|/\*.*?\*/',b'',blob,flags=re.S)
    return re.sub(rb'\s+',b'',s).decode('latin1')

def method(s,name):
    start=s.find(name)
    if start==-1:return ''
    pos=s.index('{',start)
    depth=1
    for i in range(pos+1,len(s)):
        depth+=(s[i]=='{')-(s[i]=='}')
        if not depth:return s[pos:i+1]
    raise ValueError(name)

def methods(blob):
    s=normalized(blob)
    return [method(s,'MDMatrix<T>::'+k) for k in [
        'Resize(introws,intcols','Resize(constMMatrixSize&size)',
        'Assign(introws,intcols,constT*data)','Assign(introws,intcols,Tvalue)',
        'Assign(introws,intcols,constvoid*data)','Assign(constMMatrixSize&size,constT*data)',
        'Assign(constMMatrixSize&size,Tvalue)','Assign(constMMatrixSize&size,constvoid*data)',
        'MDMatrix(constMMatrixSize&size,Tdefvalue)']]

@lru_cache(maxsize=None)
def get(blob):
    if blob=='0'*40:return ['']*9
    return methods(git(archive,'cat-file','blob',blob))

def indexed():
    with (audit/'File-History.csv').open(encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if r['repository']=='Rdk' and r['path']==header]

keys='resize_2d resize_shape assign_typed assign_scalar assign_raw shape_typed shape_scalar shape_raw shape_ctor'.split()

def describe(bodies):
    resize,shape,*rest=bodies
    flags=['missing' if not resize else 'reject' if 'if(rows<0||cols<0)return;' in resize else 'other']
    if not shape:flags.append('missing')
    elif shape=='{if(size.GetDimensions()!=2)returnfalse;Resize(size[0],size[1]);returntrue;}':
        flags.append('rank_only')
    elif 'size[0]<0||size[1]<0' in shape:flags.append('rank_and_values')
    else:raise ValueError(shape)
    for i,body in enumerate(rest):
        value='value' if i in (1,4) else 'data'
        if not body:flags.append('missing')
        elif body=='{Resize(rows,cols);*this='+value+';}':flags.append('unconditional')
        elif body=='{Resize(rows,cols);if(rows>0&&cols>0)*this='+value+';}':flags.append('positive_only')
        elif body=='{if(!Resize(size))returnfalse;*this='+value+';returntrue;}':flags.append('depends_on_shape')
        elif body=='{Resize(size,T);}':flags.append('type_as_argument')
        else:raise ValueError(body)
    return flags

def vector_history():
    changes=git(archive,'log','--all','--full-history','-m','--raw','--no-abbrev','--no-renames',
                '--format=%H','--','Core/Math/MDVector.h').decode()
    rows=[]
    for line in changes.splitlines():
        if not line:continue
        if not line.startswith(':'):
            sha=line
            continue
        _,_,old,new,_,path=line.split()
        assert path=='Core/Math/MDVector.h'
        rows.append([sha,old,new])
    def functions(blob):
        if blob=='0'*40:return ['']*6
        s=normalized(git(archive,'cat-file','blob',blob))
        return [method(s,'MDVector<T>::'+k) for k in [
            'Resize(constMMatrixSize&size)','Assign(intsize,constT*data)',
            'Assign(intsize,Tdata)','Assign(intsize,constvoid*data)',
            'MDVector(Txv,Tyv,Tzv)','MDVector(Txv,Tyv,Tzv,Tdv)']]
    contents={b:functions(b) for b in sorted(set(r[i] for i in [1,2] for r in rows))}
    records=[]
    for sha,old,new in rows:
        names=keys[1:5]+['xyz','xyzd']
        changed=' '.join(k for k,a,b in zip(names,contents[old],contents[new]) if a!=b)
        records.append([sha,old,new,changed or 'same',*contents[new]])
    table('Vectors','commit old_blob new_blob changed '+' '.join(names),records)
    print('MDVector',len(rows),len(contents)-1)

def history():
    vector_history()
    rows=[]
    for r in indexed():
        old,new=get(r['old_blob']),get(r['new_blob'])
        changed=' '.join(k for k,a,b in zip(keys,old,new) if a!=b)
        rows.append([r['sha'],r['time'],r['witness_ref'],r['old_blob'],r['new_blob'],changed or 'same',*describe(new)])
    table('History','commit time witness old_blob new_blob changed '+' '.join(keys),rows)
    blobs=sorted(set(r[i] for r in rows for i in [3,4]) - {'0'*40})
    table('Bodies','blob '+' '.join(keys),[[b,*describe(get(b))] for b in blobs])
    print(len(rows),len(blobs),describe(methods((Path('Rdk')/header).read_bytes())))

def compare(folder):
    folder.mkdir(parents=True)
    records=[]
    sources=[]
    coordinates=[]
    revisions=[('parent','4ddc162f4c^'),('parallel','4ddc162f4c'),('ctor_only','4ddc162f4c'),('base','f0d6078d0a'),
               ('current','29a574885d'),('before','2aeb61184b'),('selected',None)]
    for name,rev in revisions:
        work=folder/name
        work.mkdir()
        data=(Path('Rdk')/header).read_bytes() if rev is None else git(archive,'show',rev+':'+header)
        if name=='ctor_only':
            assert data.count(b'Resize(size,T);')==1
            data=data.replace(b'Resize(size,T);',b'if(Resize(size)) *this=defvalue;')
        (work/'MDMatrix.h').write_bytes(data)
        vector='Core/Math/MDVector.h'
        vdata=(Path('Rdk')/vector).read_bytes() if rev is None else git(archive,'show',rev+':'+vector)
        (work/'MDVector.h').write_bytes(vdata)
        cmd=['cl','/nologo','/std:c++17','/EHsc','/DRDK_LIB_TYPE=','/DRDK_CALL=','/O2','/I.',
             '/I'+str(Path('Rdk/Core/Math').resolve()),str(Path(__file__).with_suffix('.cpp').resolve()),
             str(Path('Rdk/Core/Math/MMatrixBase.cpp').resolve())]
        if name in ('before','selected'):
            probe=sp.run([*cmd,'/DCHECK_COORDINATES'],cwd=work,stdout=sp.PIPE,stderr=sp.STDOUT)
            (work/'coordinates.log').write_bytes(probe.stdout)
            err=sorted(set(re.findall(rb'\berror (C\d+)',probe.stdout)))
            if probe.returncode==0:sp.check_call([work/'matrix_shape.exe'],cwd=work,stdout=sp.DEVNULL)
            coordinates.append([name,probe.returncode,' '.join(x.decode() for x in err)])
            if name=='selected':assert probe.returncode==0
        if name in ('parallel','ctor_only'):cmd.insert(1,'/DCHECK_SIZED_CTOR')
        result=sp.run(cmd,cwd=work,stdout=sp.PIPE,stderr=sp.STDOUT)
        (work/'build.log').write_bytes(result.stdout)
        errors=sorted(set(re.findall(rb'\berror (C\d+)',result.stdout)))
        sources.append([name,rev or 'work/nm-education',hashlib.sha256(data).hexdigest(),hashlib.sha256(vdata).hexdigest(),
                        result.returncode,' '.join(x.decode() for x in errors)])
        print(name,result.returncode,errors,flush=True)
        if result.returncode:
            if name!='parallel' or not errors:raise RuntimeError(work)
            continue
        lines=sp.check_output([work/'matrix_shape.exe'],cwd=work).decode().splitlines()
        assert len(lines)==(54 if name in ('parallel','ctor_only') else 36)
        for line in lines:
            nr,nc,k,status=map(int,line.split(','))
            records.append([name,nr,nc,(keys[1:8]+['vector_'+key for key in keys[1:5]])[k],'pass' if status else 'fail'])
            if name=='selected' or min(nr,nc)>=0:assert status
    table('Coordinates','variant compilation_exit errors',coordinates)
    table('Sources','variant revision matrix_sha256 vector_sha256 compilation_exit errors',sources)
    table('Control','variant rows cols method result',records)

if __name__=='__main__':
    history()
    if len(sys.argv)>1:compare(Path(sys.argv[1]).resolve())
