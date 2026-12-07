from tl_publish_closed_batch_20261206 import *
gid='b02f0b70-d027-449f-9e35-acc90d716c42';h=12
central=json.loads((T/('tl-Data4-batch-'+gid+'-central.json')).read_bytes());source=json.loads((T/('tl-Data4-batch-'+gid+'-source.json')).read_bytes());co=central['output'];po=source['output']
code='''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-c87b40a877f0-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
x=inspect(O/'contained');r=Reservations.read_snapshot(B/'resource-reservations.sqlite3')
print(json.dumps(dict(observation=x,source_reservations_released=not any(z['state']=='held'and z['job_id']==JOB for z in r['leases']),failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None)))
'''.replace('OUTPUT',repr(po)).replace('JOB',repr('Data4-source-'+gid))
while True:
 z=remote(12,code)
 assert z['observation']['binding']==source['binding']
 if z['observation']['all_processes_closed']:
  assert z['source_reservations_released']
  closure=dict(kind='Data4_foreign_source_writer_kernel_closure',grant_id=gid,source_host='12',**z)
  save('tl-Data4-batch-'+gid+'-foreign-closure.json',closure)
  s="from pathlib import Path;import json,sys;A=Path('/media/user/Data/TimeLearnerRefactor/operators/data4-storage-c87b40a877f0-20261206');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record;O=Path("+repr(co)+");p=O/'foreign-writer-closure.json';value="+repr(closure)+";old=json.loads(p.read_bytes())if p.exists()else None;assert old is None or(old['grant_id']==value['grant_id']and old['observation']['binding']==value['observation']['binding']);write_json_record(p,value,output_root=O)if old is None else None;print(json.dumps({'recorded':True}))"
  remote(17,s);break
 print('Original source writer still running',flush=True);time.sleep(10)
while True:
 s="from pathlib import Path;import json;O=Path("+repr(co)+");print(json.dumps(dict(result=json.loads((O/'result.json').read_bytes())if(O/'result.json').exists()else None,failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None,catalogue=json.loads((O/'catalogue-reference.json').read_bytes())if(O/'catalogue-reference.json').exists()else None)))"
 z=remote(17,s)
 if z['failure']:raise RuntimeError(z['failure'])
 if z['catalogue']:break
 time.sleep(3)
save('tl-Data4-batch-'+gid+'-result.json',z)
p=T/'tl-data4-completed-host-12-published-batches-20261206.json';history=json.loads(p.read_bytes())
if not any(r['result']['grant_id']==gid for r in history['batches']):history['batches'].append(z)
save(p.name,history)
print(json.dumps(dict(reconciled=True,grant_id=gid,objects=len(z['result']['source_objects']))),flush=True)
x=history['source_manifest'];batches=[];current=[];size=0
for row in x['items']:
 if current and(size+row['bytes']>2*1024**3 or len(current)>=9500):batches.append(current);current=[];size=0
 current.append(row);size+=row['bytes']
if current:batches.append(current)
assert len(batches)==4 and len(history['batches'])==3
z=run(12,x['source_root'],batches[3]);history['batches'].append(z);history['complete']=True;save(p.name,history)
print(json.dumps(dict(host=12,all_four_batches_complete=True,files=len(x['items']))),flush=True)
