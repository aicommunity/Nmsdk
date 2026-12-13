"""Read the AReset implementation at every PulseLib revision in the audit and its local source clones."""
from parallel_parents import read,lab,write,git,blobs,objects,zero,Counter,defaultdict,sp
from pathlib import Path
from datetime import datetime
import hashlib,re

name='Nmsdk-PulseLib'
db=lab/(name+'.git')
pinned='8895a5ace0c94adbc075bb48f5a755ae1409ebd4'
targets=['NConstGenerator','NPulseSynapseCommon','NSource','NPulseSynapse']

def sources():
    labels=defaultdict(set)
    rows=[]
    def add(source,ref,sha):
        labels[sha].add(ref)
        rows.append([source,ref,sha])
    for r in read('Repository-Coverage'):
        if r['repository']==name and r['status']=='available':add(r['source'],r['ref'],r['sha'])
    paths=(db/'objects/info/alternates').read_text(encoding='utf-8').splitlines()
    for i,raw in enumerate(paths,1):
        p=Path(raw).parent
        if not (p/'HEAD').exists():continue
        for line in git(p,'for-each-ref','--format=%(objectname) %(refname)').splitlines():
            sha,ref=line.split(' ',1)
            add(f'Local alternate {i}',ref,sha)
        # Some reference-only archives have no local copies of the objects.
        # Read both endpoints of each file-backed reflog and resolve them
        # only in the pooled object store.
        endpoints=set()
        for log in (p/'logs').rglob('*'):
            if not log.is_file():continue
            for line in log.read_bytes().splitlines():
                for h in line.split(b' ',2)[:2]:
                    if re.fullmatch(b'[0-9a-f]{40}',h) and h!=zero.encode():endpoints.add(h.decode())
        for sha in sorted(endpoints):add(f'Local alternate {i}','reflog',sha)
    for line in git(db,'ls-remote','--heads','--tags','https://github.com/aicommunity/Nmsdk-PulseLib.git').splitlines():
        sha,ref=line.split()
        add('GitHub',ref,sha)
    have=objects(db,labels)
    for row in rows:row.append(have[row[2]].split()[-1])
    write('Reset-Coverage','source ref sha type',rows)
    missing=[k for k in labels if have[k].endswith(' missing')]
    if missing:raise ValueError(missing[:3])
    return labels

def classify(buf):
    if not buf:return 'absent'
    f=re.search(rb'bool\s+\w+::AReset\([^)]*\)\s*\{(.*?)^\}',b'\n'.join(buf),re.M|re.S)
    assert f
    return re.sub(rb'\s+',b'',re.sub(rb'//[^\n]*',b'',f[1])).decode('ascii')

def run():
    labels=sources()
    def choose(key):return min(labels[key],key=lambda ref:(not ref.startswith('refs/heads/'),len(ref),ref))
    data=git(db,'log','--stdin','--topo-order','--format=%H%x09%P%x09%cI%x09%s',
             stdin=''.join(k+'\n' for k in sorted(labels)))
    cutoff=datetime.fromisoformat(git(db,'show','-s','--format=%cI',pinned).strip())
    graph=[]
    for line in data.splitlines():
        key,parents,when,summary=line.split('\t',3)
        if not labels[key]:labels[key].add('tag')
        for p in parents.split():labels[p].add(choose(key))
        if datetime.fromisoformat(when)<=cutoff:graph.append((key,parents.split(),when,summary))
    assert pinned in labels
    trunk=set(git(db,'rev-list',pinned).splitlines())
    versions=[];comparison=[];stats=[]
    for cls in targets:
        path='Core/'+cls+'.cpp'
        ids={k for k,ps,_,_ in graph}|{p for _,ps,_,_ in graph for p in ps}
        mapping=objects(db,[k+':'+path for k in ids])
        index={k:zero if mapping[k+':'+path].endswith(' missing') else mapping[k+':'+path].split()[0] for k in ids}
        values=blobs(db,index.values())
        forms={sha:classify(buf) for sha,buf in values.items()}
        functions=Counter(forms[index[k]] for k,_,_,_ in graph)
        versions.extend([path,method,n,sum(method==v for v in forms.values() if v!='absent')] for method,n in functions.items())
        counts=Counter()
        for k,ps,when,subject in graph:
            sha=index[k]
            if ps and all(index[p]==sha for p in ps) or not ps and sha==zero:continue
            rule=forms[sha]
            same=any(index[p]==sha for p in ps)
            if same:state='inherited'
            elif any(forms[index[p]]==rule for p in ps):state='same reset'
            else:state='reset changed'
            counts[state]+=1
            for j,p in enumerate(ps or [None]):
                before=index[p] if p else zero
                comparison.append([path,k,when,choose(k),'ancestor' if k in trunk else 'parallel',j+1,p,before,sha,
                                   state,forms[before],rule,subject])
        stats.append([path,len(graph),len(ids),len(values)-1,len(functions)-int('absent' in functions),
                      counts['inherited'],counts['same reset'],counts['reset changed']])
    write('Reset-History','file commit date witness relation index parent before after class old_reset new_reset subject',comparison)
    write('Reset-Bodies','file body commits file_versions',versions)
    write('Reset-Summary','file commits checked_with_parents blobs implementations inherited other changed',stats)
    print(len(labels),len(graph),stats)

if __name__=='__main__':run()
