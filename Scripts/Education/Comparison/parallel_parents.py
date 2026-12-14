"""Reconstruct every same-path parent of the parallel file transitions, including merges."""
from history import git,lab,out,write,repos,Counter,defaultdict,sp,csv
import hashlib

def read(name):
    with (out/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def objects(path,requests):
    queries=sorted(set(requests))
    assert all('\n' not in q for q in queries)
    ans=git(path,'cat-file','--batch-check=%(objectname) %(objecttype)',stdin='\n'.join(queries)+'\n').splitlines()
    assert len(queries)==len(ans)
    return dict(zip(queries,ans))

def blobs(path,oids):
    ids=sorted(set(oids)-{zero})
    data=sp.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(path),'cat-file','--batch'],
                         input=('\n'.join(ids)+'\n').encode())
    result={zero:[]}
    pos=0
    for sha in ids:
        header=data.index(b'\n',pos)
        got,kind,size=data[pos:header].decode().split()
        assert got==sha and kind=='blob'
        raw=data[header+1:header+1+int(size)]
        assert hashlib.sha1(data[pos+41:header]+b'\0'+raw).hexdigest()==sha
        result[sha]=raw.splitlines()
        pos=header+2+int(size)
    return result

zero='0'*40

def reconstruct():
    evidence=[];summaries=[]
    for repo in repos:
        path=lab/(repo+'.git')
        hits=defaultdict(list)
        for r in read('File-History'):
            if r['repository']==repo and r['relative_to_base']=='parallel':hits[r['sha'],r['path']].append(r)
        requests=[h+':'+f for (c,f),rs in hits.items() for h in [c]+rs[0]['parents'].split()]
        ans=objects(path,requests)
        # A missing leaf must be distinguished from an unavailable ancestor.
        missing=[s for s,v in ans.items() if v.endswith(' missing')]
        while missing:
            above={s:s.rsplit('/',1)[0] if '/' in s else s.partition(':')[0]+'^{tree}' for s in missing}
            trees=objects(path,above.values())
            assert all(v.endswith((' tree',' missing')) for v in trees.values())
            missing=list({q for q in above.values() if trees[q].endswith(' missing')})
            assert not any(q.endswith('^{tree}') for q in missing)
        def resolve(c,f):
            a=ans[c+':'+f]
            if a.endswith(' missing'):return zero
            value,t=a.split()
            assert t=='blob'
            return value
        for (c,f),rs in hits.items():
            r=rs[0]
            current=resolve(c,f)
            parents=r['parents'].split()
            versions=[resolve(p,f) for p in parents]
            assert all(s['new_blob']==current and s['old_blob'] in versions for s in rs),(repo,c,f)
            same=[str(i+1) for i,v in enumerate(versions) if v==current]
            label='single' if len(parents)==1 else 'inherited' if same else 'distinct'
            summaries.append([repo,c,f,len(rs),len(parents),label,' '.join(same),r['subject']])
            for i,(p,v) in enumerate(zip(parents,versions),1):
                evidence.append([repo,c,f,label,i,p,v,current,v==current,r['witness_ref']])
        print(repo,len(hits),Counter(r[5] for r in summaries if r[0]==repo),flush=True)
    write('Parent-Comparison','repository commit path result parent_index parent parent_blob result_blob same witness_ref',evidence)
    write('Merge-Resolution','repository commit path history_rows parents result identical_parents subject',summaries)

def merge_lines():
    # Compare exact non-empty lines. Preserve indentation and repeated tokens.
    parents=read('Parent-Comparison')
    results=[]
    for repo in repos:
        groups=defaultdict(list)
        for r in parents:
            if r['repository']==repo and r['result']=='distinct':
                groups[r['commit'],r['path']].append(r)
        if not groups:continue
        ids=[r[k] for records in groups.values() for r in records for k in ['parent_blob','result_blob']]
        contents=blobs(lab/(repo+'.git'),ids)
        for (c,path),rs in groups.items():
            previous=[set(contents[r['parent_blob']]) for r in rs]
            lines=contents[rs[0]['result_blob']]
            support=Counter(tuple(i+1 for i,p in enumerate(previous) if line in p) for line in lines if line.strip())
            novel=[i+1 for i,line in enumerate(lines) if line.strip() and not any(line in p for p in previous)]
            common=set.intersection(*previous)-set(lines)
            removed=sum(1 for line in common if line.strip())
            results.append([repo,c,path,len(rs),sum(support.values()),sum(v for k,v in support.items() if len(k)==1),
                            len(novel),' '.join(map(str,novel)),removed])
            if novel:print(c[:10],len(novel),[lines[i-1][:80] for i in novel[:2]])
    write('Merge-Lines','repository commit path parents lines single_parent_lines unseen_lines line_numbers dropped_common_strings',results)

if __name__=='__main__':
    reconstruct()
    merge_lines()
