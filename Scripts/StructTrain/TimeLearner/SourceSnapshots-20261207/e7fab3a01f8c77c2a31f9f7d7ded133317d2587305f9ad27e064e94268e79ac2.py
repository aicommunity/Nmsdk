from pathlib import Path
import json,os,subprocess,ast,hashlib
T=Path(os.environ['TEMP']).resolve(strict=True)
q=json.loads((T/'tl-final-plan-external-read-request-20261206.json').read_bytes())
source=r'''
from pathlib import Path
import hashlib,json,os,sys,subprocess,threading,time,traceback
q=PAYLOAD
A=Path(q['actor']);B=Path('/media/user/Data/TimeLearnerRefactor');AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');D2=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')
assert subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip()==q['actor_commit']
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
main=Reservations.open_existing(B/'resource-reservations.sqlite3')
assert not main.managed_units
lease=main.reserve(q['job'],[dict(path=str(p),access='read')for p in (AR,D2,A)],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=256*1024**2,disk_bytes=0))
stop=threading.Event();hb_errors=[]
def beat():
 while not stop.wait(10):
  try:main.heartbeat(lease['token'],ttl_seconds=1200)
  except BaseException as e:hb_errors.append(repr(e));return
thread=threading.Thread(target=beat,daemon=True);thread.start();rows=[];errors=[];started=time.monotonic()
try:
 for item in q['references']:
  ref=item['reference']
  try:
   path=resolve(ref,AR,data_root=D2)
   rows.append(dict(schema_version=ref['schema_version'],sha256=ref['sha256'],bytes=ref['bytes'],path=str(path),complete_digest_verified=True))
  except BaseException as e:errors.append(dict(reference=ref,sources=item['source_documents'],error=repr(e),traceback=traceback.format_exc()))
finally:
 stop.set();thread.join(15);main.release(lease['token'],note='Final read-only external reference verification completed; no Native process or data writer launched')
print(json.dumps(dict(kind='timelearner_final_external_objects_readback',schema_version=1,UTC=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),actor_commit=q['actor_commit'],lease_token=lease['token'],lease_released=True,whole_object_reads=rows,failures=errors,heartbeat_errors=hb_errors,expected_objects=len(q['references']),verified_objects=len(rows),verified_bytes=sum(r['bytes']for r in rows),wall_seconds=time.monotonic()-started,new_Native_calls=0,new_data_written=False,all_declared_objects_verified=not errors and not hb_errors,scientific_verdict=None)))
'''.replace('PAYLOAD',repr(q))
ast.parse(source,feature_version=(3,10))
cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -']
p=subprocess.run(cmd,input=source,text=True,encoding='utf8',capture_output=True,timeout=300)
(T/'tl-final-plan-external-read-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
assert p.returncode==0,p.stderr[-2000:]
r=json.loads(p.stdout);(T/'tl-final-plan-external-read-20261206.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:r[k]for k in ('expected_objects','verified_objects','verified_bytes','wall_seconds','all_declared_objects_verified','lease_released','failures','heartbeat_errors')},ensure_ascii=False))
assert r['all_declared_objects_verified']
