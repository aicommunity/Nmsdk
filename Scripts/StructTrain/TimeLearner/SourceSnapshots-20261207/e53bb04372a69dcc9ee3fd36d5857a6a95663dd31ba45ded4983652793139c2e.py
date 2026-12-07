from pathlib import Path
import subprocess,os,json,ast,concurrent.futures
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path
import os,sys,json,hashlib,threading,subprocess,shutil,datetime
B=Path(BASE);R=B/'readbacks';A=Path(ACTOR);O=R/'storage-cleanup-archived-model-caches-20261206-a1';P=O/'plan.json';AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');D2=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')
assert hashlib.sha256(P.read_bytes()).hexdigest()==PLAN_SHA
plan=json.loads(P.read_bytes());assert plan['root']==str(R)and[R.stat().st_dev,R.stat().st_ino]==plan['root_identity']
# Local metadata remains useful without restoring a large archive.
rows=[r for r in plan['rows']if Path(r['path']).name!='bundle.json'and r['identity'][5]==1]
assert rows and len({r['path']for r in rows})==len(rows)
assert all(Path(r['path']).is_relative_to(R)and'axone'not in r['path'].lower()for r in rows)
import sqlite3
held_intersections=[]
for scan in {B,Path('/home/user/timelearner-refactor'),Path('/media/user/Data/TimeLearnerRefactor')}:
 if not scan.is_dir():continue
 for db in scan.glob('resource-reservations*.sqlite3'):
  con=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True)
  for job,resources in con.execute("select job_id,resources from leases where state='held'"):
   for resource in json.loads(resources):
    q=Path(resource['canonical_path'])
    if any(Path(r['path']).is_relative_to(q)or q.is_relative_to(Path(r['path']))for r in rows):held_intersections.append(dict(db=str(db),job=job,path=str(q)))
  con.close()
assert not held_intersections,held_intersections
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
active=[l for l in subprocess.check_output(['ps','-eo','pid=,comm=,args='],text=True).splitlines()if l.split(None,2)[1]in('NeuroModelerCon','NeuroModelerConsole','cmake','ninja','make','gmake','cc1plus','c++','g++','clang++','ld')]
assert not active,active
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve(HOST+'-storage-cleanup-archived-model-caches-apply-20261206-a1',[dict(path=str(B),access='write'),dict(path=str(AR),access='read'),dict(path=str(D2),access='read')],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=32*1024**2))
stop=threading.Event();errors=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1800)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
def check(r):
 p=Path(r['path']);assert p.resolve(strict=True)==p and p.is_relative_to(R)and all(not z.is_symlink()for z in(p,*p.parents))
 with p.open('rb')as f:
  a=os.fstat(f.fileno());h=hashlib.sha256()
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 ident=lambda q:[q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns,q.st_nlink]
 assert ident(a)==ident(z)==ident(p.stat())==r['identity']and h.hexdigest()==r['sha256'],r['path']
refs={r[k]['sha256']:r[k]for r in rows for k in('manifest_reference','archive_reference')}
before=shutil.disk_usage(B).free
try:
 for r in refs.values():resolve(r,AR,data_root=D2)
 for r in rows:check(r)
 assert not errors,errors
 selected=dict(kind='reviewed_archive_backed_cache_unlink_plan',source_plan_sha256=PLAN_SHA,rows=rows,retained_local_metadata_or_hardlinks=len(plan['rows'])-len(rows))
 write_json_record(O/'selected-apply-plan.json',selected,output_root=O)
 with(O/'apply-journal.jsonl').open('x',encoding='utf8')as j:
  def emit(x):j.write(json.dumps(x,ensure_ascii=False)+'\n');j.flush();os.fsync(j.fileno())
  emit(dict(event='all_preimages_and_external_keepers_verified',files=len(rows),keepers=len(refs)))
  for r in rows:
   assert not errors,errors;registry.validate_paths(lease['token']);check(r)
   emit(dict(event='unlink_intent',path=r['path'],sha256=r['sha256'],archive_reference=r['archive_reference'],archive_member=r['archive_member']))
   p=Path(r['path']);p.unlink();fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
   emit(dict(event='unlinked',path=r['path'],bytes=r['bytes']))
  for r in refs.values():resolve(r,AR,data_root=D2)
  result=dict(kind='TimeLearner_archive_backed_readback_caches_retired',host=HOST,files_removed=len(rows),logical_bytes_removed=sum(r['bytes']for r in rows),free_bytes_before=before,free_bytes_after=shutil.disk_usage(B).free,external_keepers_verified=len(refs),all_keepers_reverified_after_deletion=True,source_plan_sha256=PLAN_SHA,unmatched_data_preserved=True,Axone_untouched=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
  emit(dict(event='complete',**result))
 write_json_record(O/'apply-result.json',result,output_root=O)
finally:stop.set();t.join(15);registry.release(lease['token'],note='Exact archive-backed readback data copies retired; all external keepers retained')
print(json.dumps(result))
'''
def one(h,b,a):
 x=json.loads((T/('tl-cleanup-'+h+'-archive-backed-readback-plan-20261206.json')).read_bytes());v=json.loads(x['stdout']);s=S.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('HOST',repr(h)).replace('PLAN_SHA',repr(v['plan_sha256']));ast.parse(s)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=1500)
 (T/('tl-cleanup-'+h+'-readback-cache-deletion-result-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 return dict(host=h,returncode=p.returncode,stdout=p.stdout[-2400:],stderr=p.stderr[-1500:])
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for r in pool.map(lambda x:one(*x),[('11','/home/user/timelearner-refactor','/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204'),('4','/home/user/Nmsdk-experiments','/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204')]):print(json.dumps(r),flush=True)
