"""Follow NPac, including its parents, over the same archived PulseLib graph."""
from rest_history import read,db,git,write,blobs,objects,pinned,zero,Counter,datetime,re,hashlib,defaultdict

def run(component="NPac"):
    assert component in ("NPac","NPulseChannelCable")
    is_pac=component=="NPac"
    refs=defaultdict(set)
    for r in read('Reset-Coverage'):refs[r['sha']].add(r['ref'])
    def choose(key):return min(refs[key],key=lambda ref:(not ref.startswith('refs/heads/'),len(ref),ref))
    data=git(db,'log','--stdin','--topo-order','--format=%H%x09%P%x09%cI%x09%s',
             stdin=''.join(k+'\n' for k in sorted(refs)))
    cutoff=datetime.fromisoformat(git(db,'show','-s','--format=%cI',pinned).strip())
    graph=[]
    for line in data.splitlines():
        key,parents,when,summary=line.split('\t',3)
        if not refs[key]:refs[key].add('tag')
        for p in parents.split():refs[p].add(choose(key))
        if datetime.fromisoformat(when)<=cutoff:graph.append((key,parents.split(),when,summary))
    assert len(graph)==1368
    trunk=set(git(db,'rev-list',pinned).splitlines())
    records=[];rules=[]
    for path in ('Core/'+component+'.cpp','Core/'+component+'.h'):
        ids={k for k,ps,_,_ in graph}|{p for _,ps,_,_ in graph for p in ps}
        raw=objects(db,[k+':'+path for k in ids])
        index={k:zero if raw[k+':'+path].endswith(' missing') else raw[k+':'+path].split()[0] for k in ids}
        values=blobs(db,index.values())
        for sha,buf in sorted(values.items()):
            if sha==zero:continue
            t=re.sub(rb'\s+',b'',re.sub(rb'//[^\n]*',b'',b'\n'.join(buf)))
            rule=' '.join(s.decode('ascii','replace') for s in t.split(b';') if b'Ts=' in s or b'/(' in s and b'TimeStep' in s)
            if not is_pac:
                f=re.search(rb'bool\s+NPulseChannelCable::SetCalcMode\([^)]*\)\s*\{(.*?)^\}',b'\n'.join(buf),re.M|re.S)
                rule=re.sub(rb'\s+',b'',re.sub(rb'//[^\n]*',b'',f[1])).decode('utf8',errors='replace') if f else ''
            rules.append([path,sha,sum(index[k]==sha for k,_,_,_ in graph),hashlib.sha256(t).hexdigest(),rule])
        for k,ps,when,subject in graph:
            sha=index[k]
            if ps and all(index[p]==sha for p in ps) or not ps and sha==zero:continue
            for j,p in enumerate(ps or [None]):
                records.append([path,k,when,choose(k),'ancestor' if k in trunk else 'parallel',j+1,p,index[p] if p else zero,sha,subject])
    prefix='Pac-' if is_pac else 'Cable-'
    write(prefix+'History','file commit date witness relation index parent before after subject',records)
    write(prefix+'Variants','file blob commits compact_sha256 '+('accumulation' if is_pac else 'setter'),rules)
    print(len(graph),len(records),len(rules),Counter(r[-1] for r in rules))

if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
