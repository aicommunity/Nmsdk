from pathlib import Path
import sys,json,hashlib
roots=list(map(Path,sys.argv[1:3]))
rows=[]
def check(folder,name,link):
 rel=Path('runs')/('short20k-'+folder)
 path=rel/(name+'.archive.json')
 a,b=[json.loads((root/path).read_bytes()) for root in roots]
 assert a==b and a['study_id']=='dendr-timelearner2' and a['archive_id']=='5cbbc5fc-e234-404b-939b-62ee332464f2'
 key=a['sha256']
 assert a['object']==f'objects/sha256/{key[:2]}/{key}'
 for obj in [root/a['object'] for root in roots]+[roots[0]/rel/link]:
  assert obj.stat().st_size==a['bytes'] and hashlib.sha256(obj.read_bytes()).hexdigest()==key
 rows.append(dict(file=(rel/link).as_posix(),sha256=key,bytes=a['bytes']))
for i in range(8):
 n=f'branch-rs-historical-{i}.png'
 check('historical-branch-figures-20261212-a2',n,'review-PNG/'+n)
check('reference-pdf-20261212-a1','references.pdf','references.pdf')
for t in ('classic','branch'):
 for v in ('f','f1','f5'):
  check(f'gallery-cal-{t}-{v}-20261212-a'+('2' if (t,v)==('classic','f') else '1'),'gallery.pdf','gallery.pdf')
Path(sys.argv[3]).write_text(json.dumps(rows,indent=2)+'\n')
print(len(rows))
