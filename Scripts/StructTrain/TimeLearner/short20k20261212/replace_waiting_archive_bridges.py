import sys,json,hashlib,ast,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
W=Path(__file__).parent;R=W.parent.parent/'nmsdk';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
ctx=contexts(json.loads((W.parent/'matrix-manager-20261211-a11/storage.json').read_bytes()));P=ctx['primary'].checked();launches=[]
def remote(code):
 r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
for part in ('search','evaluation'):
 old=f'short20k-{part}-archive-bridge-20261212-a2';job=old[:-1]+'3';C=W/job;C.mkdir();copy_exact(W/'search-archive-bridge.py',C/'worker.py');ast.parse((C/'worker.py').read_bytes());q=json.loads((W/old/'request.json').read_bytes());q.update(job_id=job,proof_namespace=old,worker_sha256=hashlib.sha256((C/'worker.py').read_bytes()).hexdigest());q['files']={'worker.py':q['worker_sha256']};write_json_record(C/'request.json',q,output_root=C);pub=P/'runs'/(job+'-declaration');pub.mkdir()
 for path in C.iterdir():
  for context in ctx.values():copy_exact(path,context.checked()/'incoming'/job/path.name)
  write_json_record(pub/(path.name+'.archive.json'),store(path,ctx['primary']),output_root=pub)
 assert replicate_case(ctx,pub.name)['all_destinations_verified']
 code='''import json,subprocess,shutil
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');old=OLD;J=JOB;O=B/'readbacks'/old
assert json.loads((O/'progress.json').read_bytes())['stage']=='waiting_for_closed_source' and not list(O.glob('*/reservations.json')) and not list((P/'runs'/old).iterdir())
unit='dendr-timelearner2-'+old+'.service';subprocess.run(['systemctl','--user','stop',unit],check=True,capture_output=True)
r=subprocess.run(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState'],capture_output=True,text=True,check=True);assert 'MainPID=0' in r.stdout and 'ActiveState=inactive' in r.stdout
C=B/'controls'/J;assert not C.exists();shutil.copytree(P/'incoming'/J,C)
subprocess.run(['systemd-run','--user','--unit=dendr-timelearner2-'+J+'.service','--property=MemoryMax=4294967296','--property=MemorySwapMax=0','--property=RuntimeMaxSec=145000','/usr/bin/python3','-B',str(C/'worker.py')],capture_output=True,text=True,check=True)
r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True);print(json.dumps(dict(old=old,old_closed=True,new=J,handle=r.stdout,source_operations_repeated=0,Native_calls=0)))
'''.replace('OLD',repr(old)).replace('JOB',repr(job))
 v=remote(code);launches.append(v);write_json_record(W/(job+'-launch.json'),v,output_root=W)
write_json_record(W/'archive-bridge-bounded-admission-a3.json',dict(launches=launches,Native_calls=0,scientific_retries=0),output_root=W);print(json.dumps(launches))
