"""Publish and start exactly one finite supervisor and its archive bridge."""
import sys,json,hashlib,ast,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
H=Path(r'C:\Users\User\.codex\worktrees\dendr-timelearner2');R=H/'nmsdk';W=Path(__file__).parent;sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import store
ctx=contexts(json.loads((H/'management/matrix-manager-20261211-a11/storage.json').read_bytes()));P=ctx['primary'].checked();start=json.loads((W/'start.json').read_bytes())
queue='short20k-search-queue-20261212-a1';bridge='short20k-search-archive-bridge-20261212-a1';refs=[f'short20k-reference-screen-b{b}-20261212-a4' for b in (1,2)];cases=[f'short20k-search-{method}-{variant}-20261212-a1' for method in ('classic','branch') for variant in ('f','f1','f5')]
requests=[('reference-tail',refs)]+[(j,[j]) for j in cases]
for job,source,extra in [(queue,'search-queue-worker.py',dict(reference_controllers=refs,allowed_cases=cases,archive_bridge_id=bridge)),(bridge,'search-archive-bridge.py',dict(queue_id=queue,request_ids=[i for i,_ in requests],source_jobs=dict(requests),archive_id='5cbbc5fc-e234-404b-939b-62ee332464f2',primary_storage_id='96685a22-e756-46c2-aa94-0072ba026f60',replica_storage_id='bdce05f4-ffe2-467a-a71d-0748dc269d40'))]:
 C=W/job
 if (C/'request.json').exists():
  assert (C/'worker.py').read_bytes()==(W/source).read_bytes();continue
 C.mkdir(exist_ok=True);(C/'worker.py').write_bytes((W/source).read_bytes());ast.parse((C/'worker.py').read_bytes());q=dict(kind='dendr_timelearner2_short20k_finite_management_queue',schema_version=1,job_id=job,worker_sha256=hashlib.sha256((C/'worker.py').read_bytes()).hexdigest(),stop_new_operations_unix=start['stop_new_operations_unix'],maximum_scientific_Train_cases=6,automatic_retry=False,**extra);write_json_record(C/'request.json',q,output_root=C);pub=P/'runs'/(job+'-declaration');pub.mkdir()
 for p in list(C.iterdir())+[Path(__file__)]:
  if p.parent==C:
   for c in ctx.values():copy_exact(p,c.checked()/'incoming'/job/p.name)
  write_json_record(pub/(p.name+'.archive.json'),store(p,ctx['primary']),output_root=pub)
 assert replicate_case(ctx,pub.name)['all_destinations_verified']
 # Start archive receiver first. Neither supervisor starts any Native itself.
for job,ip,base,memory in [(bridge,'11','/home/user/dendr-timelearner2',4),(queue,'17','/media/user/Data/Nmsdk-DendrTimeLearner-2-Work',1)]:
 code='''import json,shutil,hashlib,subprocess
from pathlib import Path
B=Path(BASE);J=JOB;C=B/'controls'/J;assert not C.exists() and not (B/'readbacks'/J).exists()
shutil.copytree(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/incoming')/J,C);assert hashlib.sha256((C/'request.json').read_bytes()).hexdigest()==SHA
unit='dendr-timelearner2-'+J+'.service'
subprocess.run(['systemd-run','--user','--unit='+unit,'--property=MemoryMax='+str(MEMORY*1024**3),'--property=MemorySwapMax=0','--property=TasksMax=512','--property=RuntimeMaxSec=145000','--property=KillMode=control-group','/usr/bin/python3','-B',str(C/'worker.py')],capture_output=True,text=True,check=True)
r=subprocess.run(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True);print(json.dumps(dict(job=J,handle=dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l),Native_calls=0)))
'''.replace('BASE',repr(base)).replace('JOB',repr(job)).replace('SHA',repr(hashlib.sha256((W/job/'request.json').read_bytes()).hexdigest())).replace('MEMORY',str(memory))
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','-J','user@10.245.1.12','user@10.245.1.'+ip,'python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert p.returncode==0,p.stderr;v=json.loads(p.stdout);write_json_record(W/(job+'-launch.json'),v,output_root=W);print(json.dumps(v))
