from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);x=json.loads(json.loads((T/'tl-cleanup-Elder-static-cache-inventory-20261206.json').read_bytes())['stdout']);retired=[z['name']for z in x['runtimes']];actor='/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204'
s=r'''
from pathlib import Path
import json,sys,subprocess,threading,hashlib,shutil
B=Path('/home/user/timelearner-refactor');A=Path(ACTOR)
O=B/'readbacks/storage-cleanup-static-duplicates-20261206-a2';assert not O.exists();O.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.static_archive_cleanup import make_plan
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve('Elder-storage-cleanup-static-duplicates-plan-20261206-a2',[dict(path=str(B),access='write')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
stop=threading.Event();errors=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1200)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 assert shutil.disk_usage(B).free>64*1024**2
 plan=make_plan(B,RETIRED);assert not errors,errors
 assert all('axone'not in r[k]['path'].lower()for r in plan['rows']for k in('target','keeper'))
 record=write_json_record(O/'plan.json',plan,output_root=O)
 result=dict(kind='Elder_duplicate_static_archive_reviewable_plan',path=str(O/'plan.json'),plan_sha256=record['file']['sha256'],files_scanned=plan['files_scanned'],files_to_remove=len(plan['rows']),bytes_to_remove=plan['bytes_planned'],all_targets_have_exact_retained_copy=True,sample=[dict(target=r['target']['path'],keeper=r['keeper']['path'])for r in plan['rows'][:4]],new_native_calls=0)
 write_json_record(O/'result.json',result,output_root=O)
finally:stop.set();t.join(15);registry.release(lease['token'],note='Read-only static archive duplicate plan complete; no files removed')
print(json.dumps(result))
'''.replace('ACTOR',repr(actor)).replace('RETIRED',repr(retired))
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=600)
(T/'tl-cleanup-Elder-static-duplicate-plan-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-2500:],p.stderr[-1500:])
