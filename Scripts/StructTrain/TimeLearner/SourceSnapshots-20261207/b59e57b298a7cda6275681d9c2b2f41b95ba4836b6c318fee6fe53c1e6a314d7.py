from tl_data4_ops_20261206 import *
import time

def command(script,*args):
 q=subprocess.run([sys.executable,'-B',str(T/script),*map(str,args)],capture_output=True,text=True,timeout=7200)
 print(q.stdout[-1800:],q.stderr[-1800:],flush=True)
 if q.returncode:raise RuntimeError('maintenance_child_failed:'+script)

def status(role):
 s='''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');O=B/'maintenance/Data4Consolidation-20261206-a1'/ROLE;A=B/'operators/data4-storage-3e06363af0c7-20261206';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={'complete':(O/'result.json').is_file(),'failure':(O/'failure.json').read_text()if(O/'failure.json').exists()else None}
if r['complete']:
 x=json.loads((O/'result.json').read_bytes());r['counts']={k:len(v)if isinstance(v,list)else v for k,v in x.items()if k in('completed','deferred','pending','case_start_index')};r['all_processes_closed']=inspect(O/'contained')['all_processes_closed']
if(O/'progress.json').is_file():r['progress']=json.loads((O/'progress.json').read_bytes())
print(json.dumps(r))
'''.replace('ROLE',repr(role))
 try:return remote(11,s)
 except Exception as e:
  print(json.dumps(dict(read_only_poll_error=str(e)[-600:])),flush=True);return None

attempt=2
while attempt<=30:
 role='elder-result-pack-a'+str(attempt)
 while True:
  x=status(role)
  if x is not None:
   if x['failure']:raise RuntimeError(x['failure'])
   if x['complete']and x['all_processes_closed']:break
   print(json.dumps(dict(attempt=attempt,progress=x.get('progress'))),flush=True)
  time.sleep(30)
 history=T/('tl-data4-completed-host-11-elder-a'+str(attempt)+'-published-batches-20261206.json')
 if history.exists():
  assert json.loads(history.read_bytes())['complete'],'partial_publication_requires_reconciliation'
 else:command('tl_publish_completed_Linux_pack_20261206.py',11,'--source',BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/'+role,'--label','elder-a'+str(attempt))
 retirement_launch=T/('tl-Elder-elder-a'+str(attempt)+'-retirement-launch-20261206.json')
 if not retirement_launch.exists():command('tl_retire_Elder_batch_payloads_20261206.py',attempt)
 while True:
  z=status('retire-elder-a'+str(attempt)+'-payloads-a1')
  if z is not None:
   if z['failure']:raise RuntimeError(z['failure'])
   if z['complete']and z['all_processes_closed']:break
  time.sleep(10)
 counts=x['counts'];save('tl-Elder-consolidation-batch-progress-20261206.json',dict(attempt=attempt,published=True,retired_owned_cache=True,counts=counts,original_sources_untouched=True))
 if counts['pending']==0:
  print('ALL_ELDER_PLANNED_CASE_BATCHES_PUBLISHED',flush=True);break
 processed=counts['completed']+counts['deferred'];assert processed>0,'finite_batch_made_no_progress'
 offset=counts['case_start_index']+processed;attempt+=1
 if not(T/('tl-Elder-result-pack-a'+str(attempt)+'-launch-20261206.json')).exists():command('tl_launch_Elder_result_batch_20261206.py',attempt,'--start',offset,'--known-links')
else:raise RuntimeError('declared_batch_count_limit')
