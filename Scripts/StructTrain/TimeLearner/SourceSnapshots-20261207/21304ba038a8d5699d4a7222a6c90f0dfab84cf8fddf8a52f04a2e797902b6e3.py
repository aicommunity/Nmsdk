from tl_publish_large_closed_batch_20261206 import *
import uuid,time

W=r'''
from pathlib import Path
import os,sys,json,ctypes,msvcrt,traceback,hashlib
cfg=CONFIG;B=Path(cfg['base']);O=Path(cfg['output']);A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206'
log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task
from Scripts.StructTrain.TimeLearner.archive_batch_publication import publish
lock=None;job=None
try:
 lock=(B/'locks/worker.lock').open('a+b');lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 old=task('TimeLearner-Data4ClosedResultsPack-'+cfg['host']+'-20261206-a1')
 assert old['state']==3 and old['instances']==0 and old['last_result']==0,old
 api,k=_kernel();job=api.create_job(None,'Local\\TimeLearner-Data4Batch-'+cfg['grant_id']);api.check(job)
 limit=api.Limits();limit.basic.flags=0x2000|0x200|0x8|0x20;limit.basic.processes=1;limit.basic.priority=0x4000;limit.job_memory=1024**3
 api.check(api.set_job(job,9,ctypes.byref(limit),ctypes.sizeof(limit)));api.check(api.assign(job,k.GetCurrentProcess()))
 actual=api.limits(job);assert actual['maximum_processes']==1 and actual['memory_bytes']==1024**3 and actual['flags']==limit.basic.flags
 assert api.pids(job)==[os.getpid()]
 owner=dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()),limits=actual,worker_sha256=hashlib.sha256((O/'worker.py').read_bytes()).hexdigest(),children_forbidden_by_kernel=True)
 write_json_record(O/'owner.json',owner,output_root=O)
 # No process creation is permitted from this point. Only this process can write.
 z=publish(cfg['grant_path'],cfg['archive_root'],cfg['source_root'],O/'publication',source_host=cfg['host'])
 write_json_record(O/'completed.json',dict(grant_id=cfg['grant_id'],objects=len(z['objects']),completed=True),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:
 if lock is not None:
  try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:lock.close()
 # Keep the kill-on-close handle until process teardown, as this process is in it.
 log.flush()
'''

def run_windows(h,source,items):
 gid=str(uuid.uuid4());co=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/LAN-publications/'+gid;po=BASE[h]+'/maintenance/Data4Consolidation-20261206-a1/LAN-publications/'+gid
 grant=dict(kind='nmsdk_Data4_publication_grant',schema_version=2,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',grant_id=gid,source_host=str(h),source_root=source,expires_unix=time.time()+3600,requires_foreign_writer_closure=True,maximum_source_bytes=sum(x['bytes']for x in items),items=items)
 assert 0<grant['maximum_source_bytes']<=8*1024**3
 save('tl-Data4-batch-'+gid+'-grant.json',grant)
 cfg=dict(control=co,grant=grant);central=launch(17,BASE[17]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',co,'CONFIG='+repr(cfg)+'\n'+CENTRAL,'Data4-central-publication-grant',memory=1024**3,wall=7200);save('tl-Data4-batch-'+gid+'-central.json',central)
 for i in range(30):
  z=remote(17,"from pathlib import Path;import json;p=Path("+repr(co)+");print(json.dumps(dict(ready=(p/'ready.json').is_file(),failure=(p/'failure.json').read_text()if(p/'failure.json').exists()else None)))")
  if z['failure']:raise RuntimeError(z['failure'])
  if z['ready']:break
  time.sleep(2)
 else:raise RuntimeError('central_grant_not_ready')
 ar='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive'
 cfg=dict(base=BASE[h],output=po,source_root=source,host=str(h),grant_id=gid,archive_root=ar,grant_path=ar+'/operations/Data4Consolidation-20261206/'+gid+'/grant.json')
 worker='CONFIG='+repr(cfg)+'\n'+W;compile(worker,'Windows publisher','exec')
 bootstrap=r'''
from pathlib import Path
import json,sys,base64,subprocess,csv,io,hashlib
A=Path(ACTOR);O=Path(OUTPUT);O.mkdir(parents=True,exist_ok=False)
raw=base64.b64decode(CODE);compile(raw,str(O/'worker.py'),'exec');(O/'worker.py').write_bytes(raw)
sid=list(csv.reader(io.StringIO(subprocess.check_output(['whoami','/user','/fo','csv','/nh']).decode(errors='replace'))))[0][-1]
request=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name=TASK,maximum_wall_seconds=3600,python_executable=sys.executable,worker_script=str(O/'worker.py'),working_directory=str(A),worker_sha256=hashlib.sha256(raw).hexdigest(),controller_user=sid)
rp=O/'task-request.json';rp.write_text(json.dumps(request),encoding='utf-8')
q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(A/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(rp)],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr.decode(errors='replace')
(O/'task-start-result.json').write_bytes(q.stdout);print(json.dumps(dict(output=str(O),request=request,task=json.loads(q.stdout))))
'''
 taskname='TimeLearner-Data4LANPublish-'+str(h)+'-'+gid
 for k,v in [('ACTOR',BASE[h]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206'),('OUTPUT',po),('TASK',taskname),('CODE',base64.b64encode(worker.encode()).decode())]:bootstrap=bootstrap.replace(k,repr(v))
 source_binding=remote(h,bootstrap);save('tl-Data4-batch-'+gid+'-source.json',source_binding)
 inspect_code=r'''
from pathlib import Path
import sys,json,hashlib
A=Path(ACTOR);O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
t=task(TASK);owner=json.loads((O/'owner.json').read_bytes())if(O/'owner.json').exists()else None
r={'task':t,'owner':owner,'failure':(O/'failure.json').read_text()if(O/'failure.json').exists()else None,'all_processes_closed':False}
if owner:
 assert owner['limits']['maximum_processes']==1 and owner['children_forbidden_by_kernel']is True
 assert owner['worker_sha256']==EXPECTED
 api,k=_kernel();r['original_identity_live']=live(api,k,owner)
 r['all_processes_closed']=not r['original_identity_live']and t['state']==3 and t['instances']==0
elif t['state']==3 and t['instances']==0 and r['failure']and not(O/'publication').exists():
 r.update(all_processes_closed=True,archive_writer_never_armed=True)
print(json.dumps(r))
'''
 for k,v in [('ACTOR',BASE[h]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206'),('OUTPUT',po),('TASK',taskname),('EXPECTED',source_binding['request']['worker_sha256'])]:inspect_code=inspect_code.replace(k,repr(v))
 while True:
  z=remote(h,inspect_code)
  if z['all_processes_closed']:
   closure=dict(kind='Data4_foreign_source_writer_kernel_closure',grant_id=gid,source_host=str(h),observation=dict(kind='Windows_single_process_job_kernel_closure',**z),source_reservations_released=True,source_admission_kind='Windows_worker_lock_and_one_process_job')
   save('tl-Data4-batch-'+gid+'-foreign-closure.json',closure)
   s="from pathlib import Path;import json,sys;A=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record;O=Path("+repr(co)+");write_json_record(O/'foreign-writer-closure.json',"+repr(closure)+",output_root=O);print(json.dumps({'recorded':True}))"
   remote(17,s);break
  print(json.dumps(dict(host=h,grant_id=gid,source_writer_running=True)),flush=True);time.sleep(10)
 while True:
  s="from pathlib import Path;import json;O=Path("+repr(co)+");print(json.dumps(dict(result=json.loads((O/'result.json').read_bytes())if(O/'result.json').exists()else None,failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None,catalogue=json.loads((O/'catalogue-reference.json').read_bytes())if(O/'catalogue-reference.json').exists()else None)))"
  z=remote(17,s)
  if z['failure']:raise RuntimeError(z['failure'])
  if z['catalogue']:
   save('tl-Data4-batch-'+gid+'-result.json',z);print(json.dumps(dict(host=h,completed=True,objects=len(items),bytes=grant['maximum_source_bytes'],catalogue=z['catalogue'])),flush=True);return z
  time.sleep(3)
