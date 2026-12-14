"""Map historical configuration paths by exact common-base content, keeping all ties."""
from pathlib import Path
import csv,gzip
from decimal import Decimal,InvalidOperation
b=Path('Docs/Audit/Branch-History')
def readcsv(name):
    with (b/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
import subprocess,collections
repo='.lab/history/Nmsdk-Bin.git'
def git(*args):
 return subprocess.check_output(['git','-C',repo,*args]).decode('utf8')
start=git('merge-base','b2b398787','e037c56f').strip()
def tree(rev):
 return {y:x.split()[2] for x,y in (r.split('\t',1) for r in git('ls-tree','-rz',rev).split('\0') if r)}
old=tree(start);new=tree('b2b398787')
pairs=[r for r in readcsv('Parent-Comparison') if r['repository']=='Nmsdk-Bin']
paths=set(r['path'] for r in pairs)
q=set(r['project'] for r in readcsv('Configuration-Decisions'))
from lxml import etree
import io
def blobs(ids):
 raw=io.BytesIO(subprocess.check_output(['git','-C',repo,'cat-file','--batch'],input=('\n'.join(sorted(ids))+'\n').encode()))
 for sha in sorted(ids):
  actual,kind,size=raw.readline().split()
  assert actual.decode()==sha and kind==b'blob'
  yield sha,raw.read(int(size))
  assert raw.read(1)==b'\n'
ids={r[k] for r in pairs for k in ('parent_blob','result_blob')}

assert len(paths)==83 and len(pairs)==134
checks=[(r[rev]+':'+r['path'],r[field]) for r in pairs for rev,field in [('parent','parent_blob'),('commit','result_blob')]]
resolved=subprocess.check_output(['git','-C',repo,'cat-file','--batch-check=%(objectname)'],
                                 input=('\n'.join(x for x,_ in checks)+'\n').encode()).decode().splitlines()
assert resolved==[sha for _,sha in checks]
changes=collections.defaultdict(list)
for item in readcsv('Configuration-Decisions'):changes[item['project']].append(item)
wanted={item['xpath'] for group in changes.values() for item in group}
tags={key.split('/')[-1] for key in wanted}
values={}
for sha,data in blobs(ids):
    root=etree.fromstring(data)
    doc=root.getroottree()
    found={}
    for el in root.iter():
        if el.tag not in tags:continue
        path=doc.getpath(el)
        if path not in wanted:continue
        owner=el.getparent().getparent()
        found[path]=(el.text or '',owner.get('Class',''))
    values[sha]=found
def number(x):
    try:return Decimal(x.strip().replace(',','.'))
    except InvalidOperation:return None
summary=[];details=[]
for r in pairs:
    p=r['path']
    candidates=sorted(s for s in q if new.get(s)==old[p])
    assert candidates
    for target in candidates:
        counts=collections.Counter()
        for change in changes[target]:
            key=change['xpath']
            a,owner=values[r['parent_blob']].get(key,('',''))
            z,after=values[r['result_blob']].get(key,('',''))
            left,right=number(a),number(z)
            if not a or not z:status='missing'
            elif left is None or right is None:status='other_format'
            elif left==right:status='equal'
            elif right==number(change['pre_bfb7']):status='to_original'
            elif right==number(change['post_bfb7']):status='to_resaved'
            else:status='changed'
            counts[status]+=1
            if owner!=after:counts['class_delta']+=1
            if right is not None and right==number(change['post_bfb7']):counts['same_post']+=1
            if right is not None and float(right)==float(number(change['post_bfb7'])):counts['same_double']+=1
            details.append([r['commit'],p,target,key,a,z,owner,after,change['pre_bfb7'],change['post_bfb7'],status])
        summary.append([r['commit'],p,target,old[p],len(candidates),sum(s==old[p] for s in new.values()),
                        len(changes[target]),*[counts[k] for k in ('equal','missing','other_format','to_original','to_resaved','changed','class_delta','same_post','same_double')]])
with (b/'Bin-Blob-Review.csv').open('w',newline='',encoding='utf8') as fp:
    csv.writer(fp,lineterminator='\n').writerows([('commit old_path candidate common_blob candidates all_paths properties equal missing other_format to_original to_resaved changed class_delta same_post same_double').split(),*summary])
buf=io.StringIO()
csv.writer(buf,lineterminator='\n').writerows([('commit old_path candidate xpath parent result class_before class_after original resaved outcome').split(),*details])
(b/'Bin-Blob-Values.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
print(len(summary),len(details),collections.Counter(r[-1] for r in details))
