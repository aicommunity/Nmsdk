from tl_data4_ops_20261206 import *
import time,ast,hashlib
cfg=json.loads((T/'tl-data4-delegated-Elder-runtime-config-20261207.json').read_bytes());source=BASE[11]+'/maintenance/Data4Consolidation-20261207-a1/retained-runtime-capsule-SMB-a2';parent=cfg['output'];deadline=time.monotonic()+21600;last=0
while True:
 try:
  c='''from pathlib import Path
import sys,json,base64,hashlib
B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-3e06363af0c7-20261206';O=Path(CFG);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
cl=inspect(O/'contained');r={'closure':cl,'has_result':(O/'result.json').is_file(),'has_failure':(O/'failure.json').is_file()}
if cl['all_processes_closed']:
 r['records']={n:json.loads((O/n).read_bytes())for n in('result.json','failure.json')if(O/n).is_file()};r['source_control_files']={}
 for p in sorted(O.rglob('*')):
  if p.is_file():
   assert p.stat().st_size<4*1024**2;raw=p.read_bytes();r['source_control_files'][p.relative_to(O).as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
print(json.dumps(r))
'''.replace('CFG',repr(source));s=remote(11,c,timeout=60)
 except Exception as e:
  print(json.dumps(dict(stage='source_status_unknown',error=str(e)[-400:])),flush=True)
  if time.monotonic()>=deadline:raise
  time.sleep(20);continue
 if s['closure']['all_processes_closed']:break
 if time.monotonic()-last>60:
  print(json.dumps(dict(stage='source_running',unit=s['closure']['binding']['unit'])),flush=True);last=time.monotonic()
 assert time.monotonic()<deadline;time.sleep(20)
save('tl-data4-delegated-Elder-runtime-source-closure-20261207.json',s);proof=dict(nonce=cfg['nonce'],source_host='11',source_root=source,closure=s['closure'],source_result_success=s['has_result']and not s['has_failure'],source_records=s['records'],source_control_files=s['source_control_files']);raw=json.dumps(proof,ensure_ascii=False,indent=2).encode()
c='''from pathlib import Path
import base64,json
O=Path(CFG['parent']);p=O/'foreign-writer-closure.json';raw=base64.b64decode(CFG['raw']);assert json.loads((O/'ready.json').read_bytes())['nonce']==CFG['nonce']
if p.exists():assert p.read_bytes()==raw
else:
 with p.open('xb')as f:f.write(raw)
print(json.dumps(dict(closure_delivered=True)))
''';d=dict(parent=parent,raw=base64.b64encode(raw).decode(),nonce=cfg['nonce']);print(json.dumps(remote(17,'CFG='+repr(d)+'\n'+c)),flush=True)
for i in range(600):
 c='''from pathlib import Path
import sys,json
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
print(json.dumps(dict(closure=inspect(O/'contained'),records={n:json.loads((O/n).read_bytes())for n in('result.json','failure.json')if(O/n).is_file()})))
'''.replace('CFG',repr(parent));p=remote(17,c)
 if p['closure']['all_processes_closed']:break
 time.sleep(10)
else:raise RuntimeError('parent_verification_not_closed')
save('tl-data4-delegated-Elder-runtime-parent-acceptance-20261207.json',p);assert'result.json'in p['records']and'failure.json'not in p['records'],p['records'];print(json.dumps(dict(stage='central_stream_verified',verification=p['records']['result.json']['verification'])),flush=True)
m=ast.parse((T/'tl_publish_M40_home_loose_files_20261206.py').read_text(encoding='utf-8-sig'));w=next(n.value.value for n in m.body if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='w'for x in n.targets));w=w.replace("reg.reserve('Data4-M40-home-loose-files-publication-a1'","reg.reserve('Data4-delegated-Elder-runtime-publication-20261207-a1'",1);w=w.replace('disk_bytes=3*1024**3','disk_bytes=10*1024**3',1);compile(w,'importer','exec')
args=dict(source=parent,output=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/publish-delegated-Elder-runtime-a1');x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',args['output'],'cfg='+repr(args)+'\n'+w,'Data4-delegated-Elder-runtime-central-publication',memory=1024**3,wall=7200);save('tl-data4-delegated-Elder-runtime-publication-launch-20261207.json',x);print(json.dumps(dict(stage='central_publication_launched',output=args['output'])),flush=True)
