"""Look for historical repetitions of individual edits, independent of file name."""
from parallel_parents import read, write, blobs, zero, lab, defaultdict, Counter
from difflib import SequenceMatcher
from hashlib import sha256


def edits(a,b):
    # Preserve whitespace inside strings and expressions. Ignore only empty lines
    # and horizontal whitespace at either end of a source line.
    a=[x.strip() for x in a if x.strip()]
    b=[x.strip() for x in b if x.strip()]
    for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag=='equal':continue
        removed,added=a[i:j],b[k:l]
        yield tuple(removed),tuple(added)


def scan():
    seeds=defaultdict(set)
    pool=defaultdict(set)
    for r in read('Alternative-Sources'):
        if r['repository']=='Nmsdk-Bin':continue
        key=(r['repository'],r['parent_blob'] or zero,r['alternative_blob'] or zero)
        seeds[key].add((r['commit'],r['path']))
    for r in read('File-History'):
        if r['repository']=='Nmsdk-Bin':continue
        key=r['repository'],r['old_blob'],r['new_blob']
        pool[key].add((r['sha'],r['path'],r['relative_to_base']))
    for r in read('Parent-Comparison'):
        if r['repository']=='Nmsdk-Bin':continue
        key=r['repository'],r['parent_blob'],r['result_blob']
        pool[key].add((r['commit'],r['path'],'parallel'))
    index=defaultdict(set)
    totals=Counter()
    for repo in sorted({k[0] for k in seeds}):
        keys={k for k in set(seeds)|set(pool) if k[0]==repo}
        raw=blobs(lab/(repo+'.git'),[h for _,a,b in keys for h in (a,b)])
        for k in sorted(keys):
            _,a,b=k
            if a==b:continue
            for change in edits(raw[a],raw[b]):
                index[change].add(k)
                if k in seeds:
                    for commit,path in seeds[k]:totals[commit,path]+=1
    matches=set()
    for (removed,added),keys in index.items():
        src={s for k in keys for s in seeds.get(k,())}
        if not src:continue
        code=b'\n'.join(added or removed)
        if not any(chr(ch).isalnum() for ch in code):continue
        identity=sha256(b'\n'.join(removed)+b'\0'+b'\n'.join(added)).hexdigest()
        for commit,path in src:
            for k in keys:
                for sha,file,relation in pool.get(k,()):
                    if sha.startswith(commit):continue
                    kind='same-file' if path==file else 'other-file'
                    matches.add((commit,path,k[0],sha,file,relation,kind,identity,len(removed),
                                 len(added),k[1],k[2]))
    print(len(seeds),len(totals),len(matches),Counter(r[6] for r in matches))
    return sorted(matches),totals



def report():
    records,totals=scan()
    parents=defaultdict(set)
    for r in read('Parent-Comparison'):
        parents[r['repository'],r['commit'],r['path']].add(r['result'])
    origin=defaultdict(set)
    for r in read('Alternative-Sources'):
        origin[r['commit'],r['path']].add((r['parent_blob'] or zero,r['alternative_blob'] or zero))
    matches=[]
    matched=defaultdict(set)
    singles=Counter()
    for r in records:
        seed,src,repo,sha,path,relation,kind,identity,removed,added,before,after=r
        if relation=='ancestor':
            status='ancestor'
        else:
            status,=parents[repo,sha,path]
        same=(before,after) in origin[seed,src]
        if status=='single':
            singles[seed,sha[:10],same]+=1
        matches.append([*r,status,int(same)])
        matched[seed,src].add(identity)
    assert singles==Counter({('3bae74719e','01054cf097',True):7,
                             ('3bae74719e','d8adc14eec',True):7,
                             ('c7f296cd06','517a1247ee',False):5})
    assert not any(r[-2]=='distinct' for r in matches)
    assert len(records)==467 and len(totals)==65
    write('Edit-Matches','source source_path repository commit file relation location edit_sha256 removed added parent_blob result_blob tree whole_blob_pair',matches)
    write('Edit-Sources','source path edits matched_unique_edits',
          [[c,p,n,len(matched[c,p])] for (c,p),n in sorted(totals.items())])


if __name__=='__main__':
    report()
