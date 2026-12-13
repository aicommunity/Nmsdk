"""Locate numeric sequences that the original XML scalar inventory cannot see."""
from history import git,sp,os,csv,Path,Counter,defaultdict,re,out,write
from lxml import etree as et
import sys,math,hashlib
rev='bfb7f2ca1'
initial='46cbbb738baa7b5c2b05f97545c59742cd102db6'
def raw(key):
    batch.stdin.write(key.encode()+b'\n')
    batch.stdin.flush()
    info=batch.stdout.readline().split()
    if info[-1]==b'missing':return b''
    return batch.stdout.read(int(info[-1])+1)[:-1]
def parse(data):
    data=re.sub(rb'[\x00-\x08\x0b\x0c\x0e-\x1f]',b' ',data)
    return et.fromstring(data,et.XMLParser(encoding='windows-1251',huge_tree=True,resolve_entities=False)).getroottree()
def start():
    global batch
    batch=sp.Popen(['git','-C','Bin','--no-lazy-fetch','cat-file','--batch'],stdin=sp.PIPE,stdout=sp.PIPE)
def close():
    batch.stdin.close()
    assert batch.wait()==0
def paths():
    return [p for p in git('Bin','diff','--name-only','-z',rev+'^',rev).split('\0') if p.lower().endswith('.xml')]
def inspect():
    examples={};counts=Counter()
    for path in paths():
        a=raw(rev+'^:'+path)
        if not a:continue
        try:tree=parse(a)
        except et.XMLSyntaxError:
            assert path.lower().endswith('interface.xml'),path
            continue
        for e in tree.iter():
            if not isinstance(e.tag,str) or not e.get('Type'):continue
            k=(e.get('Type'),e.get('elemType',''),bool(len(e)))
            counts[k]+=1
            if k not in examples:examples[k]=(e.tag,str(e.text).strip()[:40])
    for key,n in counts.most_common():
        if any(x in key[0].lower() for x in ('vector','matrix','array')) or key[1]:
            print(n,key,examples[key])
def arrays(tree):
    result={}
    for e in tree.iter():
        kind=e.get('Type','')
        if not (kind=='simplevector' or kind.startswith(('MVector<','MDVector<','MMatrix<','MDMatrix<'))):continue
        parent=e.getparent()
        owner=next((x.get('Class') for x in e.iterancestors() if x.get('Class')),'')
        name=parent.tag if e.tag=='elem' else e.tag
        value=(e.text or '').split()
        result[tree.getpath(e)]=(owner,name,value,kind,e.sourceline)
    return result
def scan():
    diffs=[];files=[];shapes=[]
    for path in paths():
        a,b=[raw(tag+':'+path) for tag in [rev+'^',rev]]
        if not a or not b:
            files.append([path,'added' if b else 'deleted',0,0,0,0,0,0]);continue
        try:x,y=arrays(parse(a)),arrays(parse(b))
        except et.XMLSyntaxError:
            assert path.lower().endswith('interface.xml'),path
            files.append([path,'invalid interface',0,0,0,0,0,0]);continue
        checked=0;bad=0;start=len(diffs);n=len(shapes)
        for k in sorted(x.keys()|y.keys()):
            old,field,vs,t,_=x.get(k,('','',[],'',0))
            new,p,ws,u,_=y.get(k,('','',[],'',0))
            if k not in x or k not in y or len(vs)!=len(ws) or old!=new:
                shapes.append([path,k,old,new,field or p,t,u,len(vs),len(ws)])
                continue
            for i,(v,w) in enumerate(zip(vs,ws)):
                try:v1,w1=[float(s.replace(',','.')) for s in (v,w)]
                except ValueError:
                    bad+=1;continue
                checked+=1
                if math.isclose(v1,w1,rel_tol=1.e-13):continue
                prefix=re.match(r'^[+-]?\d+',v)
                trunc=bool(prefix and float(prefix[0])==w1 and '.' in v)
                diffs.append([path,k,old,field,t,i,v,w,trunc])
        files.append([path,'compared',len(x),len(y),checked,bad,len(diffs)-start,len(shapes)-n])
    write('Array-Audit','source status before after numbers nonnumeric changes unpaired',files)
    write('Array-Delta','source xpath owner field kind index before after truncated',diffs)
    write('Array-Structure','source xpath old_owner new_owner field old_kind new_kind old_count new_count',shapes)
    print(Counter(r[1] for r in files),sum(r[4] for r in files),sum(r[5] for r in files),len(diffs),len(shapes))
    print(Counter((r[3],r[-1]) for r in diffs).most_common(30))
    print(Counter(r[4] for r in shapes).most_common(12))
def rows(file):
    with (out/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def inventory():
    mapped=defaultdict(set)
    for r in rows('../Numeric-Parameters-Integrity'):mapped[r['source']].add(r['project'])
    fields=defaultdict(list)
    for item in rows('Array-Delta'):
        path,=mapped[item['source']]
        fields[path].append(item)
    return fields

def value(q,item):
    k=item['xpath'];i=int(item['index'])
    if k not in q or len(q[k][2])<=i or q[k][0]!=item['owner']:return None
    return float(q[k][2][i].replace(',','.'))

def history():
    data=inventory()
    paths={items[0]['source']:p for p,items in data.items()}
    for p in data:paths[p]=p
    evidence=[];cache={}
    for entry in rows('File-History'):
        if entry['repository']!='Nmsdk-Bin' or entry['path'] not in paths:continue
        p=paths[entry['path']]
        items=data[p]
        for direction in ('old_blob','new_blob'):
            blob=entry[direction]
            if not blob.strip('0'):continue
            if (blob,p) not in cache:
                buf=sp.check_output(['git','-C','.lab/history/Nmsdk-Bin.git','--no-lazy-fetch','cat-file','blob',blob])
                parsed=arrays(parse(buf))
                numbers=Counter()
                for r in items:
                    v=value(parsed,r)
                    kind='unmatched' if v is None else 'before' if v==float(r['before']) else 'after' if v==float(r['after']) else 'other'
                    numbers[kind]+=1
                cache[blob,p]=[numbers[k] for k in ('before','after','other','unmatched')]
            evidence.append([entry['sha'],entry['time'],entry['relative_to_base'],entry['path'],direction,blob,p,*cache[blob,p]])
    write('Array-History','commit time family file role blob project before after other unmatched',evidence)
    print(len(evidence),len(cache))
    for e in evidence:
        if e[2]=='parallel' and e[4]=='new_blob':print(e[0][:10],e[3],e[-4:])

def repair():
    make='--apply' in sys.argv
    items=inventory()
    dirs=Path('Bin')
    branch='work/nm-education'
    if make:
        assert Path.cwd().as_posix().lower()=='c:/users/user/.codex/worktrees/nm-education/nmsdk'
        for repo in [Path('.'),dirs]:
            assert git(repo,'branch','--show-current').strip()==branch
            assert Path(git(repo,'rev-parse','--show-toplevel').strip())==repo.resolve()
        assert git(dirs,'rev-parse','HEAD').strip()==initial and not git(dirs,'status','--porcelain')
    plans={};audit=[]
    for p,group in sorted(items.items()):
        buf=raw(initial+':'+p)
        cur=arrays(parse(buf))
        orig=arrays(parse(raw(rev+'^:'+group[0]['source'])))
        bad=arrays(parse(raw(rev+':'+group[0]['source'])))
        lines=buf.splitlines(keepends=True)
        for r in group:
            k=r['xpath'];i=int(r['index'])
            assert orig[k][0]==bad[k][0]==cur[k][0]==r['owner']
            assert value(orig,r)==float(r['before']) and value(bad,r)==float(r['after'])
            action='keep'
            if r['truncated']=='True':
                assert r['owner'] in ('NPac','NEngineMotionControl','NIntervalSeparator')
                assert len(orig[k][2])==len(cur[k][2])==len(bad[k][2])
                assert value(cur,r)==float(r['after']) and float(r['before'])!=value(cur,r)
                assert math.trunc(float(r['before']))==float(r['after'])
                assert cur[k][3]=='simplevector'
                line=cur[k][4]-1
                tag=k.split('/')[-1].split('[')[0].encode()
                body=re.search(rb'<'+tag+rb'\b[^>]*>([^<>]*)</'+tag+rb'>',lines[line])
                assert body,(p,k,line)
                token=list(re.finditer(rb'\S+',body[1]))[i]
                assert token[0].decode()==cur[k][2][i]
                offset=body.start(1)
                lines[line]=lines[line][:offset+token.start()]+r['before'].encode()+lines[line][offset+token.end():]
                action='restore'
            else:assert r['field']=='Coord'
            audit.append([p,k,i,r['owner'],r['field'],r['before'],r['after'],value(cur,r),action])
        updated=b''.join(lines)
        result=arrays(parse(updated))
        assert set(result)==set(cur)
        assert sum(a!=b for key in cur for a,b in zip(cur[key][2],result[key][2]))==sum(r['truncated']=='True' for r in group)
        for r in group:
            assert value(result,r)==(float(r['before']) if r['truncated']=='True' else value(cur,r))
        if buf!=updated:
            file=dirs/p
            if make:
                assert file.read_bytes().replace(b'\r\n',b'\n')==buf.replace(b'\r\n',b'\n')
            plans[file]=updated
    assert len(plans)==10 and Counter(x[-1] for x in audit)=={'restore':600,'keep':14}
    write('Array-Decisions','project xpath index owner parameter original after present action',audit)
    if make:
        for path,buf in plans.items():
            if b'\r\n' in path.read_bytes() and b'\r\n' not in buf:buf=buf.replace(b'\n',b'\r\n')
            path.write_bytes(buf)
    print(len(plans),Counter(x[-1] for x in audit),'applied' if make else 'review')

if __name__=='__main__':
    start()
    try:globals()[sys.argv[1]]()
    finally:close()
