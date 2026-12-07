from tl_data4_ops_20261206 import *
import time

def wait(role):
 code="""from pathlib import Path
import sys,json
B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-3e06363af0c7-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1'/ROLE;sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={'complete':(O/'result.json').is_file(),'failure':(O/'failure.json').read_text()if(O/'failure.json').is_file()else None};r['all_processes_closed']=inspect(O/'contained')['all_processes_closed']if r['complete']or r['failure']else False
print(json.dumps(r))
""".replace('ROLE',repr(role))
 while True:
  try:z=remote(11,code)
  except Exception as e:print('readonly_poll_failed',str(e)[-500:],flush=True);time.sleep(30);continue
  assert not z['failure'],z
  if z['complete']and z['all_processes_closed']:return z
  print(json.dumps(dict(waiting=role,state=z)),flush=True);time.sleep(30)

def command(script,*args):
 q=subprocess.run([sys.executable,'-B',str(T/script),*args]);assert q.returncode==0,(script,q.returncode)

wait('elder-result-pack-a3')
if not(T/'tl-data4-Elder-known-link-repair-launch-20261206.json').exists():command('tl_repair_Elder_known_link_cases_20261206.py')
wait('elder-first-deferred-link-repair-a1')
p=T/'tl-data4-completed-host-11-link-repair-a1-published-batches-20261206.json'
if p.exists():assert json.loads(p.read_bytes())['complete'],'partial_publication_requires_reconciliation'
else:command('tl_publish_completed_Linux_pack_20261206.py','11','--source',BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/elder-first-deferred-link-repair-a1','--label','link-repair-a1')
s=(T/'tl_continue_Elder_consolidation_batches_20261206.py').read_text();assert 'attempt=2'in s;s=s.replace('attempt=2','attempt=3');exec(compile(s,'Elder-repaired-continuation','exec'))
