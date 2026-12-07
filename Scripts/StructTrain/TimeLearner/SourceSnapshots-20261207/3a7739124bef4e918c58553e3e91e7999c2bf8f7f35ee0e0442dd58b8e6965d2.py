from pathlib import Path
import subprocess,os,json,ast,concurrent.futures
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path,PurePosixPath
import sys,os,json,hashlib,threading,subprocess,collections,shutil,time
B=Path(BASE);R=B/'readbacks';A=Path(ACTOR);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');D2=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');O=R/'storage-cleanup-archived-model-caches-20261206-a1'
assert B.resolve(strict=True)==B and not B.is_symlink()and not O.exists();O.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve(HOST+'-storage-cleanup-archived-model-caches-plan-20261206-a1',[dict(path=str(B),access='write'),dict(path=str(AR),access='read'),dict(path=str(D2),access='read')],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=32*1024**2))
stop=threading.Event();errors=[];groups=[];skipped=[];targets={};indexes={};verified={}
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1800)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
def sha(p):
 with p.open('rb')as f:
  a=os.fstat(f.fileno());h=hashlib.sha256()
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 ident=lambda q:[q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns,q.st_nlink]
 assert ident(a)==ident(z)==ident(p.stat())
 return h.hexdigest(),ident(a)
def ref(h,n):
 base=dict(kind='nmsdk_structtrain_external_object',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',sha256=h,bytes=n)
 for r in [dict(base,schema_version=1,object='objects/sha256/'+h[:2]+'/'+h),dict(base,schema_version=2,object='archive/objects/sha256/'+h[:2]+'/'+h,storage=dict(kind='nmsdk_structtrain_shared_working_data',storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3'))]:
  p=(AR if r['schema_version']==1 else D2)/r['object']
  if p.is_file():resolve(r,AR,data_root=D2);return r
 return None
try:
 for item in INPUTS:
  m=Path(item['path']);assert m.is_relative_to(R)and'axone'not in str(m).lower()
  x=json.loads(m.read_bytes());h,mi=sha(m);mr=ref(h,mi[2]);ar=ref(x['archive_sha256'],x['archive_bytes'])
  if not mr or not ar:skipped.append(dict(manifest=str(m),reason='manifest_or_archive_not_in_verified_external_store'));continue
  top=R/m.relative_to(R).parts[0]
  if top not in indexes:
   idx=collections.defaultdict(list)
   for b,ds,fs in os.walk(top,followlinks=False):
    p=Path(b);ds[:]=[n for n in ds if n!='.git'and not(p/n).is_symlink()]
    for n in fs:
     p=Path(b)/n
     if not p.is_symlink()and p.stat().st_size>=2*1024**2:idx[n].append(p)
   indexes[top]=idx
  members={n:r for n,r in x['members'].items()if r['bytes']>=2*1024**2 and Path(n).suffix.lower()in('.json','.data','.csv','.log','.txt','.bin')and not PurePosixPath(n).is_absolute()and'..'not in PurePosixPath(n).parts}
  roots={top}
  for n in members:
   for p in indexes[top].get(PurePosixPath(n).name,[]):
    if p.as_posix().endswith('/'+n):roots.add(p.parents[len(PurePosixPath(n).parts)-1])
  rows=[]
  for root in sorted(roots):
   for n,e in members.items():
    p=root/n
    if str(p)in targets or not p.is_file()or p.is_symlink():continue
    if not p.resolve(strict=True).is_relative_to(top)or'axone'in str(p).lower():continue
    if p.stat().st_size!=e['bytes']:continue
    h,ident=sha(p)
    if h!=e['sha256']:continue
    row=dict(path=str(p),sha256=h,bytes=ident[2],identity=ident,manifest=str(m),manifest_reference=mr,archive_reference=ar,archive_member=n)
    rows.append(row);targets[str(p)]=row
  if rows:groups.append(dict(manifest=str(m),manifest_reference=mr,archive_reference=ar,files=len(rows),bytes=sum(r['bytes']for r in rows)))
 assert not errors,errors
 plan=dict(kind='TimeLearner_archive_backed_readback_cache_retirement_plan',schema_version=1,root=str(R),root_identity=[R.stat().st_dev,R.stat().st_ino],rows=list(targets.values()),groups=groups,skipped=skipped,all_keepers_verified=True,scope='only >=2MiB data copies under inactive TimeLearner readbacks; source trees and executables excluded',protected_Axone=True)
 rec=write_json_record(O/'plan.json',plan,output_root=O)
 result=dict(kind='archive_backed_readback_cache_plan',host=HOST,path=str(O/'plan.json'),plan_sha256=rec['file']['sha256'],files=len(targets),logical_bytes=sum(r['bytes']for r in targets.values()),groups=len(groups),unverified_manifests_retained=len(skipped),sample=[dict(path=r['path'],MiB=round(r['bytes']/1024**2,1))for r in list(targets.values())[:4]])
 write_json_record(O/'result.json',result,output_root=O)
finally:stop.set();t.join(15);registry.release(lease['token'],note='Read-only plan of exact archive-backed restored caches; no files removed')
print(json.dumps(result))
'''
def one(h,b,a):
 inv=json.loads(json.loads((T/('tl-cleanup-'+h+'-readback-candidates-20261206.json')).read_bytes())['stdout']);s=S.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('HOST',repr(h)).replace('INPUTS',repr(inv['manifests']));ast.parse(s)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=1200)
 (T/('tl-cleanup-'+h+'-archive-backed-readback-plan-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 return dict(host=h,returncode=p.returncode,stdout=p.stdout[-2400:],stderr=p.stderr[-1200:])
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(2)as pool:
  for r in pool.map(lambda x:one(*x),[('11','/home/user/timelearner-refactor','/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204'),('4','/home/user/Nmsdk-experiments','/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204')]):print(json.dumps(r),flush=True)
