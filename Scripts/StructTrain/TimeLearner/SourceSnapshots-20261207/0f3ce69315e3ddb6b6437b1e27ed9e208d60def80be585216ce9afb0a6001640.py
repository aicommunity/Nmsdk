from pathlib import Path
import json,os,ast,subprocess
T=Path(os.environ['TEMP']);q=json.loads((T/'tl-cleanup-local-cache-retirement-candidates-20261206.json').read_bytes())['archive_keepers']
s=r'''
from pathlib import Path
import os,sys,json,threading,hashlib,time,traceback
refs=INPUTS
A=Path('/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204');B=Path('/home/user/Nmsdk-experiments')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');D2=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve('Worker4-storage-cleanup-keeper-check-20261206-a1',[dict(path=str(p),access='read')for p in(AR,D2,A)],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=256*1024**2,disk_bytes=0))
stop=threading.Event();errors=[];rows=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1200)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 for item in refs:
  h=item['sha256'];base=dict(kind='nmsdk_structtrain_external_object',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',sha256=h,bytes=item['bytes'])
  choices=[dict(base,schema_version=1,object='objects/sha256/'+h[:2]+'/'+h),dict(base,schema_version=2,object='archive/objects/sha256/'+h[:2]+'/'+h,storage=dict(kind='nmsdk_structtrain_shared_working_data',storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3'))]
  selected=None;fail=[]
  for r in choices:
   p=(AR if r['schema_version']==1 else D2)/r['object']
   if not p.is_file():continue
   try:resolve(r,AR,data_root=D2);selected=r;break
   except Exception as e:fail.append(repr(e))
  rows.append(dict(sha256=h,bytes=item['bytes'],verified=selected is not None,reference=selected,errors=fail))
finally:stop.set();t.join(15);registry.release(lease['token'],note='Read-only exact cache keeper verification finished; no Native processes launched')
print(json.dumps(dict(kind='TimeLearner_local_retirement_external_keeper_verification',objects=rows,heartbeat_errors=errors,lease_released=True,new_Native_calls=0)))
'''.replace('INPUTS',repr(q))
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.4','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=200)
(T/'tl-cleanup-keeper-verification-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
assert p.returncode==0,p.stderr[-1500:]
r=json.loads(p.stdout);(T/'tl-cleanup-keepers-verified-20261206.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(keepers=len(r['objects']),verified=sum(x['verified']for x in r['objects']),lease_released=r['lease_released'],failures=[x for x in r['objects']if not x['verified']])))
