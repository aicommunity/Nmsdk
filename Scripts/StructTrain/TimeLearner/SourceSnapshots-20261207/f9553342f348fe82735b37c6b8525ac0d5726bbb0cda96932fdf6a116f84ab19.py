from tl_data4_ops_20261206 import *
import time

def wait(role):
 c="""from pathlib import Path
import sys,json
B=Path('/home/user/Nmsdk-experiments');A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1'/ROLE;sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={'complete':(O/'result.json').is_file(),'failure':(O/'failure.json').read_text()if(O/'failure.json').is_file()else None};r['all_processes_closed']=inspect(O/'contained')['all_processes_closed']if r['complete']or r['failure']else False
if r['complete']:
 x=json.loads((O/'result.json').read_bytes());r['counts']={k:len(v)if isinstance(v,list)else v for k,v in x.items()if k in('completed','deferred','pending','case_start_index')}
print(json.dumps(r))
""".replace('ROLE',repr(role))
 while True:
  try:z=remote(4,c)
  except Exception as e:print('readonly_poll_failed',str(e)[-500:],flush=True);time.sleep(30);continue
  assert not z['failure'],z
  if z['complete']and z['all_processes_closed']:return z
  print(json.dumps(dict(waiting=role)),flush=True);time.sleep(30)

def command(script,*args):
 q=subprocess.run([sys.executable,'-B',str(T/script),*map(str,args)]);assert q.returncode==0,(script,q.returncode)

def publish(role,label):
 p=T/('tl-data4-completed-host-4-'+label+'-published-batches-20261206.json')
 if p.exists():assert json.loads(p.read_bytes())['complete'],'partial_publication_requires_reconciliation'
 else:command('tl_publish_completed_Linux_pack_20261206.py',4,'--source',BASE[4]+'/maintenance/Data4Consolidation-20261206-a1/'+role,'--label',label)

wait('linux-result-pack-a1-sealed-prefix');publish('linux-result-pack-a1-sealed-prefix','prefix-a1')
attempt=2;offset=263
while attempt<=12:
 if not(T/('tl-data4-linux4-remaining-a'+str(attempt)+'-launch-20261206.json')).exists():command('tl_launch_linux4_remaining_finite_batch_20261206.py',attempt,'--start',offset)
 z=wait('linux-result-pack-a'+str(attempt));publish('linux-result-pack-a'+str(attempt),'remaining-a'+str(attempt));counts=z['counts']
 if counts['pending']==0:print('ALL_PLANNED_LINUX4_RESULT_BATCHES_PUBLISHED_WITH_EXPLICIT_DEFERRED_COVERAGE',flush=True);break
 processed=counts['completed']+counts['deferred'];assert processed>0;offset=counts['case_start_index']+processed;attempt+=1
else:raise RuntimeError('declared_batch_count_limit')
