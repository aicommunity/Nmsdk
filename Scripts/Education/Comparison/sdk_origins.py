"""Follow every content-preserving parent path, including removals and octopus merges."""
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
import csv,subprocess,sys
b=Path('Docs/Audit/Branch-History')
counts={'Nmsdk':3186,'Nmsdk-Bin':134,'Nmsdk-PulseLib':140,'Rdk':132}
if len(sys.argv)==1:
    for name in counts:
        subprocess.run([sys.executable,__file__,name],check=True)
    sys.exit()
repo=sys.argv[1]
assert repo in counts
prefix='Nmsdk' if repo=='Nmsdk' else repo+'-AllParents'
git=['git','-C',f'.lab/history/{repo}.git']
with (b/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    rows=[r for r in csv.DictReader(f) if r['repository']==repo]
assert len(rows)==counts[repo]
graph={}
for line in subprocess.check_output(git+['log','--all','--format=%H %T %P']).decode().splitlines():
    sha,tree,*parents=line.split()
    graph[sha]=(tree,parents)
zero='0'*40

@lru_cache(None)
def tree(oid):
    cat.stdin.write((oid+'\n').encode())
    cat.stdin.flush()
    key,kind,size=cat.stdout.readline().split()
    assert key.decode()==oid and kind==b'tree'
    raw=cat.stdout.read(int(size))
    assert cat.stdout.read(1)==b'\n'
    entries={}
    i=0
    while i<len(raw):
        j=raw.index(b'\0',i)
        mode,name=raw[i:j].split(b' ',1)
        entries[name]=raw[j+1:j+21].hex()
        i=j+21
    return entries

@lru_cache(None)
def at(sha,path):
    oid=graph[sha][0]
    for part in path.encode().split(b'/'):
        oid=tree(oid).get(part,zero)
        if oid==zero:break
    return oid

memo={}
def origins(sha,path):
    current=at(sha,path)
    todo=[sha]
    while todo:
        node=todo[-1]
        if (node,path) in memo:
            todo.pop()
            continue
        matches=[p for p in graph[node][1] if at(p,path)==current]
        missing=[p for p in matches if (p,path) not in memo]
        if missing:
            todo.extend(missing)
            continue
        memo[node,path]=(frozenset().union(*(memo[p,path] for p in matches))
                         if matches else frozenset([node]))
        todo.pop()
    return memo[sha,path]

result=[];sources=set()
with subprocess.Popen(git+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as cat:
    for r in rows:
        sha,path,parent=r['commit'],r['path'],r['parent']
        parents=graph[sha][1]
        assert parents[int(r['parent_index'])-1]==parent
        old,new=at(parent,path),at(sha,path)
        assert old==r['parent_blob'] and new==r['result_blob'],(sha,path,old,new)
        assert (old==new)==(r['same']=='True')
        match=[p for p in parents if at(p,path)==new]
        expected='single' if len(parents)==1 else ('inherited' if match else 'distinct')
        assert expected==r['result']
        roots=sorted(origins(sha,path))
        for tip in roots:
            assert at(tip,path)==new
            assert all(at(p,path)!=new for p in graph[tip][1])
            sources.add((tip,path,new,len(graph[tip][1])))
        result.append([sha,path,parent,r['parent_index'],expected,old,new,old==new,
                       ' '.join(match),len(roots),' '.join(roots)])
    cat.stdin.close()
    assert cat.wait()==0
def write(name,header,rows):
    with (b/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*rows])
write(prefix+'-Origins','commit path parent index result before after identical matching_parents count sources',result)
write(prefix+'-Source-Files','source path object parents',sorted(sources))
print(len(sources),len(set(x[0] for x in sources)),Counter(x[9] for x in result),at.cache_info())
