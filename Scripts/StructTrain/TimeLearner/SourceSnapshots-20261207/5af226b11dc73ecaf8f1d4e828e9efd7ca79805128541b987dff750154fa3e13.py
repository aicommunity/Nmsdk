from tl_data4_ops_20261206 import *
import time
while True:
 c="""from pathlib import Path
import sys,json
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-922739fc76e9-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={'complete':(O/'result.json').is_file(),'failure':(O/'failure.json').read_text()if(O/'failure.json').exists()else None};r['all_processes_closed']=inspect(O/'contained')['all_processes_closed']if r['complete']or r['failure']else False
if(O/'progress.json').is_file():r['progress']=json.loads((O/'progress.json').read_bytes())
print(json.dumps(r))
"""
 try:z=remote(4,c)
 except Exception as e:print('readonly_poll_failed',str(e)[-500:],flush=True);time.sleep(30);continue
 assert not z['failure'],z
 if z['complete']and z['all_processes_closed']:break
 print(json.dumps(z.get('progress')),flush=True);time.sleep(30)
p=T/'tl-data4-completed-host-4-published-batches-20261206.json'
if p.exists():assert json.loads(p.read_bytes())['complete'],'partial_publication_requires_reconciliation'
else:
 q=subprocess.run([sys.executable,'-B',str(T/'tl_publish_completed_Linux_pack_20261206.py'),'4']);assert q.returncode==0
print('ALL_CURRENT_LINUX4_RESULT_PACK_FILES_PUBLISHED',flush=True)
