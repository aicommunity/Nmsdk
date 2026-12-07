from pathlib import Path
import json,subprocess,ast,os
T=Path(os.environ['TEMP']);x=json.loads((T/'tl-cleanup-M40-static-cache-inventory-20261206.json').read_bytes());r=json.loads(x['stdout']);retired=[z['runtime']for z in r['runtimes']]
assert len(retired)==210
s=r'''
from pathlib import Path
import json,sys,subprocess,threading,os,hashlib,resource,shutil,time,traceback
resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matched-physical-485c2ee51047-20261204'
O=B/'readbacks/storage-cleanup-static-duplicates-20261206-a1';assert not O.exists();O.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.static_archive_cleanup import make_plan
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve('M40-storage-cleanup-static-duplicates-plan-20261206-a1',[dict(path=str(B),access='write')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
stop=threading.Event();errors=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1200)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 assert shutil.disk_usage(B).free>=8*1024**3+8*1024**2
 plan=make_plan(B,RETIRED)
 assert not errors,errors
 record=write_json_record(O/'plan.json',plan,output_root=O)
 result=dict(kind='M40_duplicate_static_archive_reviewable_plan',path=str(O/'plan.json'),plan_sha256=record['sha256'],files_scanned=plan['files_scanned'],files_to_remove=len(plan['rows']),bytes_to_remove=plan['bytes_planned'],all_targets_have_exact_retained_copy=True,production_API='static_archive_cleanup.make_plan',new_native_calls=0)
 write_json_record(O/'result.json',result,output_root=O)
finally:stop.set();t.join(15);registry.release(lease['token'],note='Read-only static archive duplicate plan complete; no files removed')
print(json.dumps(result))
'''.replace('RETIRED',repr(retired))
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=600)
(T/'tl-cleanup-M40-static-duplicate-plan-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-1500:],p.stderr[-1500:])
