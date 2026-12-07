from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP'])
s=r'''
from pathlib import Path
import json,sys,subprocess,threading,hashlib,shutil,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matched-physical-485c2ee51047-20261204'
O=B/'readbacks/storage-cleanup-static-duplicates-20261206-a1';P=O/'plan.json'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='a1e0ad62c36d9c9ac611116985dbaee17dddf9ca239fc44ba1904bb66306124a'
plan=json.loads(P.read_bytes());assert len(plan['rows'])==926 and plan['bytes_planned']==26918946054
assert all('axone'not in r[k]['path'].lower() for r in plan['rows']for k in('target','keeper'))
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.static_archive_cleanup import apply_plan
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
p=subprocess.run(['ps','-eo','pid=,comm=,args='],capture_output=True,text=True,check=True)
active=[l for l in p.stdout.splitlines() if l.split(None,2)[1]in('NeuroModelerCon','NeuroModelerConsole','cmake','ninja','make','gmake','cc1plus','c++','g++','clang++','ld')]
assert not active,active
registry=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=registry.reserve('M40-storage-cleanup-static-duplicates-apply-20261206-a1',[dict(path=str(B),access='write')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
stop=threading.Event();errors=[]
def beat():
 while not stop.wait(10):
  try:registry.heartbeat(lease['token'],ttl_seconds=1200)
  except Exception as e:errors.append(repr(e));return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 before=shutil.disk_usage(B).free
 receipt=apply_plan(plan,registry,lease['token'],O/'apply-journal.jsonl')
 assert not errors,errors
 receipt.update(kind='M40_duplicate_static_archive_cleanup_result',plan_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),free_bytes_before=before,free_bytes_after=shutil.disk_usage(B).free,protected_Axone=True,primary_data_untouched=True,executables_and_shared_libraries_untouched=True,new_native_calls=0)
 write_json_record(O/'apply-result.json',receipt,output_root=O)
finally:
 stop.set();t.join(15);registry.release(lease['token'],note='Exact duplicate static library caches retired; retained copies verified')
print(json.dumps(receipt))
'''
ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=900)
(T/'tl-cleanup-M40-static-cache-deletion-result-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-2500:],p.stderr[-1800:])
