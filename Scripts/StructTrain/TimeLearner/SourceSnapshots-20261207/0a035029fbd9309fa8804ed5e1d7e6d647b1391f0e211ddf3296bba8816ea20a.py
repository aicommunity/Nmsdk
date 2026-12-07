from pathlib import Path,PurePosixPath
import subprocess,os,json,hashlib,tarfile,ast,concurrent.futures,io
T=Path(os.environ['TEMP']);O=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup/server-proofs')
S=r'''
from pathlib import Path
import sys,json,hashlib,tarfile,io,os
O=Path(ROOT);assert(O/'apply-result.json').is_file()
paths=[p for p in O.iterdir()if p.is_file()and(p.name in('plan.json','result.json','selected-apply-plan.json','apply-result.json','apply-journal.jsonl')or p.name.startswith('objects-')and p.suffix=='.json')]
rows=[]
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz',compresslevel=1)as tar:
 for p in paths:
  h=hashlib.sha256()
  with p.open('rb')as f:
   a=os.fstat(f.fileno())
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  tar.add(p,arcname=p.name,recursive=False);z=p.stat();assert(a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
  rows.append(dict(path=p.name,sha256=h.hexdigest(),bytes=a.st_size))
 raw=json.dumps(rows,sort_keys=True).encode();info=tarfile.TarInfo('transfer-inventory.json');info.size=len(raw);tar.addfile(info,io.BytesIO(raw))
'''
configs=[('8','D:/Projects/TimeLearnerWorker/readbacks/storage-cleanup-build-caches-20261206-a1','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker/readbacks/storage-cleanup-build-caches-20261206-a2','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,root,py=c;dest=O/('Windows-'+h);assert not dest.exists();s=S.replace('ROOT',repr(root));ast.parse(s);archive=T/('tl-Windows-'+h+'-cleanup-proofs-20261206.tar.gz');assert not archive.exists()
 with archive.open('xb')as f:p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'],input=s.encode('utf8'),stdout=f,stderr=subprocess.PIPE,timeout=200)
 assert p.returncode==0,(h,p.stderr[-1500:]);dest.mkdir();seen={};inv=None
 with tarfile.open(archive,'r:gz')as tar:
  for m in tar:
   q=PurePosixPath(m.name);assert m.isfile()and not q.is_absolute()and len(q.parts)==1 and'..'not in q.parts
   raw=tar.extractfile(m).read();f=dest/q.name
   with f.open('xb')as w:w.write(raw)
   if q.name=='transfer-inventory.json':inv=json.loads(raw)
   else:seen[q.name]=dict(path=q.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 assert inv is not None and{r['path']:r for r in inv}==seen
 return dict(host=h,files=len(seen),bytes=sum(r['bytes']for r in seen.values()),transport_bytes=archive.stat().st_size)
with concurrent.futures.ThreadPoolExecutor(2)as pool:rows=list(pool.map(one,configs))
(O/'Windows-cleanup-proof-transfers.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8');print(json.dumps(rows))
