from tl_publish_windows_Data4_batch_20261206 import *
import time

def state(role):
 c="""from pathlib import Path
import sys,json
B=Path('C:/Projects/TimeLearnerWorker');A=B/'operators/data4-storage-c87b40a877f0-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1'/ROLE;sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
name='TimeLearner-Data4ClosedResultsPack-14-20261206-a1'if ROLE=='windows-result-pack-a1'else'TimeLearner-Data4ClosedExtrasPack-14-20261206-a1'
r=dict(complete=(O/'result.json').is_file(),failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None,task=task(name));print(json.dumps(r))
""".replace('ROLE',repr(role))
 return remote(14,c)

def wait(role):
 while True:
  try:z=state(role)
  except Exception as e:print('readonly_poll_failed',str(e)[-500:],flush=True);time.sleep(30);continue
  assert not z['failure'],z
  if z['complete']and z['task']['state']==3 and z['task']['instances']==0 and z['task']['last_result']==0:return z
  print(json.dumps(dict(waiting=role,state=z)),flush=True);time.sleep(30)

wait('windows-result-pack-a1')
receipt=T/'tl-Windows-extra-result-consolidation-launch-14-20261206.json'
if not receipt.exists():
 text=(T/'tl_launch_Windows_extra_results_20261206.py').read_text();text=text[:text.index('with concurrent.futures.ThreadPoolExecutor(2)')]
 old="  assert p.stdout.strip()in(b'',b'[]'),p.stdout.decode(errors='replace')"
 new="  procs=json.loads(p.stdout or b'null')or[];procs=procs if isinstance(procs,list)else[procs]\n  assert not any(str(x.get('ExecutablePath')or'').lower().startswith(str(B).lower())for x in procs),'TimeLearner_owned_native_process_active'"
 assert old in text;text=text.replace(old,new);scope={};exec(compile(text,'private-Windows14-extra-launch','exec'),scope);scope['one']('14')
 assert json.loads(receipt.read_bytes())['returncode']==0,receipt.read_text()
wait('windows-extra-results-a1')
source_script=(T/'tl_auto_publish_Windows8_20261206.py').read_text();source_script=source_script[source_script.index("for label,role in [('main'"):]
source_script=source_script.replace('remote(8,s,timeout=600)','remote(14,s,timeout=600)').replace('Windows8','Windows14').replace('dict(host=8,','dict(host=14,').replace('ALL_WINDOWS8','ALL_WINDOWS14')
# Complete per-scope publication receipts prevent duplicate launches after a completed phase.
source_script=source_script.replace(" source=BASE[h]", " history=T/('tl-data4-Windows14-'+label+'-published-batches-20261206.json')\n if history.exists():\n  assert json.loads(history.read_bytes())['complete'],'partial_publication_requires_reconciliation'\n  continue\n source=BASE[h]")
h=14;exec(compile(source_script,'Windows14-closed-package-publication','exec'))
