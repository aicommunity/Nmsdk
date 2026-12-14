"""Separate saved submodule commit objects from the parent SDK history."""
from parallel_parents import read,lab,git,write,sp,hashlib,Counter

def directories(db,ids):
    # Request a tree by SHA and parse the Git tree entry format without
    # decoding filenames as line-oriented text.
    ids=sorted(set(ids))
    data=sp.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(db),'cat-file','--batch'],
                         input=('\n'.join(ids)+'\n').encode())
    trees={}
    pos=0
    for sha in ids:
        header=data.index(b'\n',pos)
        got,kind,size=data[pos:header].decode().split()
        assert got==sha and kind=='tree'
        raw=data[header+1:header+1+int(size)]
        assert hashlib.sha1(data[pos+41:header]+b'\0'+raw).hexdigest()==sha
        files={}
        i=0
        while i<len(raw):
            j=raw.index(b'\0',i)
            mode,name=raw[i:j].split(b' ',1)
            files[name.decode(errors='replace')]=(mode,raw[j+1:j+21].hex())
            i=j+21
        assert i==len(raw)
        trees[sha]=files
        pos=header+2+int(size)
    assert pos==len(data)
    return trees

def scan():
    db=lab/'Nmsdk.git'
    rows=[r for r in read('File-History') if r['repository']=='Nmsdk']
    seen=Counter(r['sha'] for r in rows)
    refs={r['sha']:r['witness_ref'] for r in rows}
    tids=git(db,'log','--stdin','--no-walk=unsorted','--format=%H:%T',stdin='\n'.join(seen)+'\n')
    roots=dict(r.split(':') for r in tids.splitlines())
    assert seen.keys()==roots.keys()
    trees=directories(db,roots.values())
    nested={r['Core'][1] for r in trees.values() if 'Core' in r and r['Core'][0]==b'40000'}
    children=directories(db,nested)
    accessible={name:set(git(lab/(name+'.git'),'rev-list','--all').splitlines()) for name in ('Rdk','Nmsdk-PulseLib','Nmsdk-Bin')}
    ledger=[]
    for sha,tree in sorted(roots.items()):
        names=trees[tree]
        core=children.get(names.get('Core',(None,None))[1],{})
        nested=[name for name,ids in accessible.items() if sha in ids]
        if nested:
            owner,=nested
            marker={'Rdk':'Engine','Nmsdk-PulseLib':'NPulseLibrary.cpp'}[owner]
            assert marker in core and 'Libraries' not in names
            criterion='reachable+Core/'+marker
        elif 'Libraries' in names and 'Rdk' in names:
            owner='Nmsdk'
            criterion='Libraries+Rdk'
        elif set(names)=={'Reports'}:
            owner='reports-only'
            criterion='Reports'
        else:
            marker=sorted(k for k in core if k.endswith('Library.cpp') or k in ('UBAColorConvert.cpp','TCaptureCamera.cpp'))
            assert marker,(sha,list(names),list(core)[:4])
            criterion='Core/'+','.join(marker)
            owner='other-library'
        ledger.append([sha,tree,refs[sha],seen[sha],owner,criterion])
    write('Archive-Identity','commit root_tree witness history_rows tree_family evidence',ledger)
    print(Counter(r[4] for r in ledger),Counter(f for r in ledger for f in [r[4]]*r[3]))

if __name__=='__main__':scan()
