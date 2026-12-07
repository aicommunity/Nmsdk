from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,os
B=Path('/media/user/Data/TimeLearnerRefactor');j='rs-fourth-reset-baseline17-20261130';C=B/'requests'/j;O=B/'readbacks'/j;q=json.loads((C/'request.json').read_bytes());assert json.loads((O/'terminal.json').read_bytes())['execution']=='completed';roots=[O,C,B/'readbacks'/(j+'-target-first'),B/'readbacks'/(j+'-foil-first'),Path(q['sdk']),Path(q['actor'])];groups=sorted(set(str(p.parent)for r in roots[:4]for p in r.rglob('owned-unit.json')));sizes=[]
for r in roots:
 size=count=0
 for folder,dirs,names in os.walk(r):
  dirs[:]=[d for d in dirs if d!='.git']
  for n in names:
   p=Path(folder)/n
   if p.name=='.git':continue
   count+=1;size+=p.stat().st_size
 sizes.append(dict(path=str(r),bytes=size,files=count))
print(json.dumps(dict(source_directories=[str(p)for p in roots],contained_groups=groups,control_roots=[str(C)],closed_owner_files=[str(O/'owner.json')],terminal_files=[str(O/'terminal.json')],runtime=q['runtime'],sizes=sizes,actor=q['actor'],actor_commit=q['actor_commit'])))
'''
scope=remote('Rs-fourth-baseline-archive-scope17','17',s);print(json.dumps(scope)[:3500]);j='ClassicRs-baseline-fourth-reset-full-primary-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(T/'COn-Train-actual-Test-complete-primary-17-20261130-r2-controls/worker.py').read_text('utf8');start=w.index('def guard():');end=w.index('thread=threading.Thread',start);w=w[:start]+r'''heartbeat_lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('archive_watchdog_failed:'+repr(errors))
 if time.monotonic()-begun>18000:raise RuntimeError('archive_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('archive_cancel_requested')
 if shutil.disk_usage(B).free<q['floor']:raise RuntimeError('archive_disk_floor')
 if _allocated_output_bytes(O)>1024**3:raise RuntimeError('archive_output_budget')
 with heartbeat_lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
'''+w[end:];w=w.replace('reason=str(e),traceback=traceback.format_exc()','reason=repr(e),traceback=traceback.format_exc()');ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_Rs_fourth_reset_completed_primary_publication',schema_version=1,job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',floor=16*1024**3,archive='/media/user/Data/Nmsdk-StructTrainExpArchive',maximum_expanded_bytes=4*1024**3,catalogue_kind='timelearner_Classic_Rs_baseline_fourth_reset_actual_primary',catalogue_relative='experiments/2026-11-30/'+j+'.json',SDK_included=True,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),**{k:v for k,v in scope.items()if k!='sizes'});(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=3*1024**3,wall=19000))
