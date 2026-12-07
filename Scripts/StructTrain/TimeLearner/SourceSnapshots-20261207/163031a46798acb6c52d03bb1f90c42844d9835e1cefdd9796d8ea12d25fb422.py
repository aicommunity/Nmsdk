from pathlib import Path
import subprocess,os,json,base64,concurrent.futures,ast,hashlib
T=Path(os.environ['TEMP']);O=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup/server-proofs');assert not O.exists();O.mkdir()
S=r'''
from pathlib import Path
import sys,json,hashlib,base64
B=Path(BASE);A=Path(ACTOR);dirs=[B/'readbacks'/n for n in NAMES]
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve(HOST+'-cleanup-receipts-readback-20261206-a1',[dict(path=str(p),access='read')for p in dirs],ttl_seconds=120,demands=dict(slots=1,memory_bytes=128*1024**2,disk_bytes=0))
rows=[]
try:
 for d in dirs:
  assert d.resolve(strict=True)==d
  for n in ['plan.json','result.json','selected-apply-plan.json','apply-result.json','apply-journal.jsonl']:
   p=d/n
   if not p.is_file():continue
   raw=p.read_bytes();assert len(raw)<32*1024**2
   rows.append(dict(name=d.name+'/'+n,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),content_b64=base64.b64encode(raw).decode('ascii')))
finally:reg.release(lease['token'],note='Exact cleanup proof files read for maintained OneDrive inventory; no source mutation')
print(json.dumps(dict(host=HOST,files=rows)))
'''
configs=[('11','/home/user/timelearner-refactor','/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204',['storage-cleanup-static-duplicates-20261206-a2','storage-cleanup-archived-model-caches-20261206-a1']),('17','/media/user/Data/TimeLearnerRefactor','/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204',['storage-cleanup-static-duplicates-20261206-a1']),('4','/home/user/Nmsdk-experiments','/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204',['storage-cleanup-archived-model-caches-20261206-a1']),('12','/home/user/Nmsdk-experiments','/home/user/Nmsdk-experiments/operators/runtime-transition-policy-adadefa6c125-20261202',['storage-cleanup-archived-model-caches-20261206-a1'])]
def one(args):
 h,b,a,n=args;s=S.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('HOST',repr(h)).replace('NAMES',repr(n));ast.parse(s)
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if h!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+h,'python3 -B -'];p=subprocess.run(cmd,input=s,capture_output=True,text=True,encoding='utf8',timeout=80);assert p.returncode==0,(h,p.stderr[-1500:]);x=json.loads(p.stdout);rows=[]
 for r in x['files']:
  raw=base64.b64decode(r['content_b64'],validate=True);assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];f=O/h/r['name'];f.parent.mkdir(parents=True,exist_ok=True)
  with f.open('xb')as w:w.write(raw)
  rows.append(dict(path=f.relative_to(O).as_posix(),sha256=r['sha256'],bytes=r['bytes']))
 return dict(host=h,files=rows)
with concurrent.futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(one,configs))
(O/'inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print(json.dumps([dict(host=r['host'],files=len(r['files']),bytes=sum(f['bytes']for f in r['files']))for r in rows]))
