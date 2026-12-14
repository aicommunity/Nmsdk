"""Trace each disputed Bin property through the frozen Git graph and paired documents."""
from parallel_parents import read,lab,write,git,Counter,defaultdict
import hashlib,subprocess as sp
from pathlib import Path
from lxml import etree as et
from functools import lru_cache

db=lab/'Nmsdk-Bin.git'

def get(objects,kind):
    ids=sorted(set(objects))
    if not ids:return {}
    buf=sp.check_output(['git','--no-lazy-fetch','--no-optional-locks','-C',db,'cat-file','--batch'],
                        input=('\n'.join(ids)+'\n').encode())
    data={}
    p=0
    for oid in ids:
        k=buf.index(b'\n',p)
        key,fmt,size=buf[p:k].decode().split()
        assert key==oid and fmt==kind
        end=k+1+int(size)
        body=buf[k+1:end]
        assert hashlib.sha1(kind.encode()+b' '+size.encode()+b'\0'+body).hexdigest()==key
        data[key]=body
        p=end+1
    assert p==len(buf)
    return data

def tree(raw):
    pos=0
    while pos<len(raw):
        end=raw.index(b'\0',pos)
        mode,name=raw[pos:end].split(b' ',1)
        yield mode.decode(),name.decode('utf8',errors='surrogateescape'),raw[end+1:end+21].hex()
        pos=end+21
    assert pos==len(raw)

def catalogue():
    graph={}
    for line in git(db,'log','--all','--topo-order','--reverse','--format=%H%x09%T%x09%cI%x09%P').splitlines():
        c,t,d,p=line.split('\t')
        graph[c]=(t,d,p.split())
    assert len(graph)==int(git(db,'rev-list','--all','--count'))
    roots={}
    for oid,body in get([r[0] for r in graph.values()],'tree').items():
        roots[oid]=[h for mode,k,h in tree(body) if mode=='40000' and k=='Configs']
    todo={h for v in roots.values() for h in v}
    dirs={}
    while todo:
        current=get(todo,'tree')
        todo=set()
        for oid,body in current.items():
            items=[]
            for mode,name,h in tree(body):
                if mode=='40000':todo.add(h)
                elif name.lower() not in ('model_00.xml','parameters_00.xml'):continue
                items.append((name,h,mode=='40000'))
            dirs[oid]=items
        todo-=dirs.keys()
    @lru_cache(None)
    def paths(oid):
        found=[]
        for name,h,sub in dirs[oid]:
            if sub:found.extend((name+'/'+p,k) for p,k in paths(h))
            else:found.append((name,h))
        return found
    files={c:{'Configs/'+p:h for a in roots[t] for p,h in paths(a)} for c,(t,_,_) in graph.items()}
    print('graph',len(graph),len(dirs),len(set(k for d in files.values() for k in d)),flush=True)
    return graph,files

def sources():
    rows=read('Dependent-Values')
    original=defaultdict(set)
    for r in rows:
        key=r['original_file']
        assert key.rsplit('/',2)[1:]==r['project'].rsplit('/',2)[1:]
        original[key].update((r['project'],key))
    assert len(rows)==486 and len(original)==54
    graph,files=catalogue()
    combos=defaultdict(set)
    for doc in files.values():
        for path,h in doc.items():combos[path].add(h)
    links={}
    for name,direct in original.items():
        tail='/'.join(name.rsplit('/',2)[1:]).lower()
        direct_keys=set().union(*(combos[p] for p in direct))
        links[name]={p for p,items in combos.items() if p in direct or '/'.join(p.rsplit('/',2)[1:]).lower()==tail or items & direct_keys}
    return rows,graph,files,original,combos,links

def branches(graph,files,rows,changes,states,mass):
    tips=defaultdict(set)
    for r in read('Repository-Coverage'):
        if r['repository']=='Nmsdk-Bin' and r['status']=='available' and r['ref'].startswith('refs/'):
            tips[r['sha']].add((r['source'],r['ref']))
    selected={r[4] for r in changes}
    reached={}
    for c,(_,_,parents) in graph.items():
        reached[c]=set.union({c} & selected,*(reached[a] for a in parents))
    assert tips.keys()<=graph.keys()
    membership=[];profiles=[];refs=[]
    for tip in sorted(tips):
        counts=Counter()
        for r in rows:
            paths=sorted({r['project'],r['original_file']} & files[tip].keys())
            labels=set()
            for path in paths:
                key=files[tip][path],r['xpath']
                owner,text=states.get(key,('',''))
                if owner!=r['owner']:labels.add('no-match')
                elif float(text.replace(',','.'))==float(r['before_text'].replace(',','.')):labels.add('before')
                elif float(text.replace(',','.'))==float(r['after_text'].replace(',','.')):labels.add('after')
                else:labels.add('other')
            label=next(iter(labels)) if len(labels)==1 else 'mixed' if labels else 'absent'
            counts[label]+=1
        names='before after absent no-match mixed other'.split()
        assert sum(counts[k] for k in names)==486
        profiles.append([tip,graph[tip][1],mass in reached[tip],len(tips[tip]),*(counts[k] for k in names)])
        refs.extend([tip,source,ref] for source,ref in sorted(tips[tip]))
        membership.extend([tip,c] for c in sorted(reached[tip]))
    print('tips',len(tips),len(refs),len(membership),len(set.union(*(reached[t] for t in tips))),Counter(tuple(p[4:]) for p in profiles))
    write('Disputed-Tips','tip time includes_mass refs before after absent no_match mixed other',profiles)
    write('Disputed-Refs','tip source ref',refs)
    write('Disputed-Ancestors','tip commit',membership)


def trace():
    rows,graph,files,original,combos,links=sources()
    mass,prior,base,restored=git(db,'rev-parse','bfb7f2ca1','bfb7f2ca1^','b2b398787','70a7b3720').split()
    before=set(git(db,'rev-list',prior).split())
    after=set()
    for c,(_,_,parents) in graph.items():
        if c==mass or after.intersection(parents):after.add(c)
    def phase(c):
        return 'mass' if c==mass else 'before' if c in before else 'descendant' if c in after else 'parallel'
    # Resolve each path per parent. Identical copies are candidates, not evidence of intent.
    events=defaultdict(list)
    candidates=set.union(*links.values())
    for c,(_,date,parents) in graph.items():
        current=files[c]
        for parent in parents or ['']:
            old=files.get(parent,{})
            for path in candidates.intersection(current.keys() | old.keys()):
                a,b=old.get(path,''),current.get(path,'')
                if a!=b:events[path].append((c,parent,a,b))
    ids={h for p in candidates for h in combos[p]}
    evidence=defaultdict(set)
    for r in rows:
        for path in links[r['original_file']]:
            for h in combos[path]:evidence[h].add(r['xpath'])
    states={}
    for h,raw in get(ids,'blob').items():
        root=et.fromstring(raw,et.XMLParser(encoding='windows-1251',resolve_entities=False))
        for xp in evidence[h]:
            matches=root.xpath(xp)
            assert len(matches)<=1
            if matches:
                node=matches[0]
                states[h,xp]=(node.getparent().getparent().get('Class',''),node.text.strip())
    print('candidates',len(candidates),len(ids),len(states),sum(map(len,events.values())),flush=True)
    by_key={(r['project'],r['xpath']):i for i,r in enumerate(rows,1)}
    assert len(by_key)==486
    index=[];changes=[];pairs=[]
    def num(x):return float(x.replace(',','.'))
    for i,r in enumerate(rows,1):
        orig,p,xp=r['original_file'],r['project'],r['xpath']
        peer=p.replace('Model_00.xml','Parameters_00.xml') if p.endswith('Model_00.xml') else p.replace('Parameters_00.xml','Model_00.xml')
        other=xp.replace('/Save/','/SaveProperties/') if xp.startswith('/Save/') else xp.replace('/SaveProperties/','/Save/')
        j=by_key[peer,other]
        def state(h):return states.get((h,xp),('',''))
        def kind(h):
            if not h:return 'absent'
            owner,text=state(h)
            if not text:return 'no-property'
            if owner!=r['owner']:return 'other-class'
            if num(text)==num(r['before_text']):return 'original'
            if num(text)==num(r['after_text']):return 'resaved'
            return 'third'
        assert state(files[prior][orig])==(r['class_before'],r['before_text'])
        assert state(files[mass][orig])==(r['class_after'],r['after_text'])
        assert kind(files[base][p])==kind(files[restored][p])=='resaved'
        actual=et.parse(str(Path('Bin')/p),et.XMLParser(encoding='windows-1251',resolve_entities=False)).xpath(xp)
        assert len(actual)==1 and actual[0].getparent().getparent().get('Class')==r['owner']
        assert num(actual[0].text)==num(r['after_text'])
        counts=Counter()
        for path in sorted(links[orig]):
            role='original' if path==orig else 'project' if path==p else 'same-blob' if combos[path]&combos[orig] else 'candidate'
            for c,parent,a,b in events[path]:
                phase_c=phase(c)
                k1,k2=kind(a),kind(b)
                matches=sorted(q for q in links[orig] if not a and b and files.get(parent,{}).get(q)==b)
                if not a:action='copy-or-move' if matches else 'introduced'
                elif not b:action='removed'
                elif state(a)==state(b):action='unchanged'
                elif k1 in ('other-class','no-property') or k2 in ('other-class','no-property'):action='structure'
                elif num(state(a)[1])==num(state(b)[1]):action='format'
                else:action='value'
                changes.append([i,phase_c,role,path,c,graph[c][1],parent,a,b,action,k1,k2,*state(a),*state(b),'|'.join(matches)])
                if path in (orig,p):
                    counts[phase_c,action]+=1
                    if phase_c=='descendant' and k2=='original':counts['return']+=1
                    if phase_c=='before' and k2=='resaved':counts['earlier']+=1
                    if phase_c=='parallel' and k2=='resaved':counts['parallel']+=1
                    if phase_c=='descendant' and k2=='third':counts['third']+=1
        assert counts['mass','value']==1
        twin=rows[j-1]
        agreed=[num(r[k])==num(twin[k]) for k in ['before_text','after_text','observed_current']]
        if i<j:pairs.append([i,j,*agreed,r['mechanism']==twin['mechanism']])
        index.append([i,j,p,xp,r['owner'],orig,r['before_text'],r['after_text'],state(files[base][p])[1],
                      state(files[restored][p])[1],actual[0].text,r['observed_current'],r['mechanism'],
                      counts['before','value'],counts['earlier'],counts['parallel'],counts['descendant','value'],
                      counts['return'],counts['third'],r['historical_intent'],r['decision']])
    branches(graph,files,rows,changes,states,mass)
    assert len(pairs)==243
    print(len(changes),Counter((x[1],x[9]) for x in changes),Counter(tuple(x[2:]) for x in pairs))
    print(Counter(tuple(bool(v) for v in x[13:19]) for x in index))
    write('Disputed-Lineage','id twin project xpath owner original_file before_mass after_mass base restored working_xml saved_full_profile mechanism prior_changes prior_resaved parallel_resaved later_changes later_original later_other intent decision',index)
    write('Disputed-Edges','id phase role path commit date parent from_blob to_blob action from_state to_state from_class from_text to_class to_text identical_parent_paths',changes)
    write('Disputed-Pairs','id twin same_before same_after same_saved same_mechanism',pairs)

if __name__=='__main__':
    trace()
