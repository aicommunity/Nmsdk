"""Apply one owner/path/number check to historical XML blobs and both repair stages."""
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path
import csv,gzip,hashlib,io,subprocess
from lxml import etree
from parallel_parents import read,write,out,lab

archive=lab/'Nmsdk-Bin.git'
pin='78dbfae05a1f802b6f5e62c1bf5ba38a747761ef'
stages=['parent','alternative','before','first_fix','reviewed','current']


def number(text):
    x=Decimal(text.strip().replace(',','.'))
    assert x.is_finite()
    return x


def read_blobs(repo,ids):
    ordered=sorted(ids)
    for i in range(0,len(ordered),12):
        batch=ordered[i:i+12]
        args=['git','--no-lazy-fetch','-C',repo,'cat-file','--batch']
        stream=io.BytesIO(subprocess.check_output(args,input=('\n'.join(batch)+'\n').encode()))
        for oid in batch:
            key,kind,size=stream.readline().split()
            assert key.decode()==oid and kind==b'blob'
            yield oid,stream.read(int(size))
            assert stream.read(1)==b'\n'
        assert not stream.read()


def extract(raw,oid,targets):
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
    tree=etree.fromstring(raw,etree.XMLParser(resolve_entities=False,no_network=True)).getroottree()
    tags={p.rsplit('/',1)[1].split('[')[0] for p in targets}
    found={}
    for el in tree.iter():
        if el.tag not in tags:continue
        path=tree.getpath(el)
        if path not in targets:continue
        owner=next((x.get('Class') for x in el.iterancestors() if x.get('Class')),'')
        found[path]=(owner,(el.text or '').split())
    return found


def measure():
    sources=[r for r in read('Alternative-Sources') if r['repository']=='Nmsdk-Bin']
    wanted=defaultdict(list)
    for r in read('Configuration-Decisions'):
        wanted[r['project']].append((r['xpath'],0,'scalar',r['action'],r['owner'],r['pre_bfb7'],r['post_bfb7']))
    for r in read('Array-Decisions'):
        wanted[r['project']].append((r['xpath'],int(r['index']),'array',r['action'],r['owner'],r['original'],r['after']))
    paths=sorted({r['reviewed_path'] for r in sources})
    args=['git','--no-lazy-fetch','-C','Bin','cat-file','--batch-check=%(objectname)']
    refs=subprocess.check_output(args,input=''.join(pin+':'+p+'\n' for p in paths).encode()).decode().splitlines()
    current=dict(zip(paths,refs,strict=True))
    targets=defaultdict(set)
    by_repo=defaultdict(set)
    for r in sources:
        name=r['reviewed_path']
        for stage in stages:
            oid=current[name] if stage=='current' else r[stage+'_blob']
            by_repo[archive if stage in stages[:2] else 'Bin'].add(oid)
            targets[oid].update(p for p,*_ in wanted[name])
    cache={oid:extract(raw,oid,targets[oid]) for repo,ids in by_repo.items() for oid,raw in read_blobs(repo,ids)}
    summary=[]
    detail=[]
    for src in sources:
        name=src['reviewed_path']
        keys=wanted[name]
        assert keys
        samples=[]
        for stage in stages:
            oid=current[name] if stage=='current' else src[stage+'_blob']
            samples.append(cache[oid])
        counts=[Counter() for _ in stages]
        for path,index,kind,action,owner,original,resaved in keys:
            vals=[]
            for pos,items in enumerate(samples):
                actual,tokens=items.get(path,('',[]))
                token=tokens[index] if index<len(tokens) else ''
                if actual!=owner or not token:status='missing_or_class'
                elif number(token)==number(original):status='original'
                elif number(token)==number(resaved):status='resaved'
                else:status='other'
                counts[pos][kind,action,status]+=1
                vals.extend([actual,token,status])
            detail.append([src['commit'],src['path'],name,path,index,kind,action,owner,original,resaved,*vals])
        for stage,counts_at_stage in zip(stages,counts):
            oid=current[name] if stage=='current' else src[stage+'_blob']
            for kind,action in sorted({(k,a) for k,a,s in counts_at_stage}):
                numbers=[counts_at_stage[kind,action,s] for s in ['original','resaved','other','missing_or_class']]
                summary.append([src['commit'],src['path'],name,stage,oid,kind,action,sum(numbers),*numbers,
                                numbers[0]==sum(numbers) if action=='restore' else ''])
    return summary,detail


if __name__=='__main__':
    summary,detail=measure()
    write('Bin-Stages','commit source candidate stage blob kind action properties original resaved other missing_or_class pass',summary)
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow('commit source candidate xpath index kind action owner original resaved'.split()+
               [s+'_'+field for s in stages for field in ('class','text','status')])
    w.writerows(detail)
    (out/'Bin-Stages.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
    print(len(summary),len(detail))
    for stage in stages:
        block=[r for r in summary if r[3]==stage]
        print(stage,[sum(r[j] for r in block if r[6]=='restore') for j in range(7,12)])
