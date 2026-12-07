from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git');commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
s=r"""
from pathlib import Path
import sys,os,subprocess,json,time,ast
B=Path('/media/user/Data/TimeLearnerRefactor');A0=B/'operators/data4-discovery-68f4256a1ef1-20261206';C=COMMIT;O=B/'maintenance/Data4Consolidation-20261206-a1'
A=B/'operators'/('data4-tools-'+C[:12]+'-20261206')
def g(*args):return subprocess.check_output(['git','-C',str(A0),*args],stderr=subprocess.PIPE,text=True).strip()
if not A.exists():
 g('fetch','--no-recurse-submodules','origin','codex/timelearner-data4-consolidation-20261206');g('worktree','add','--no-checkout','--detach',str(A),C)
def ga(*args):return subprocess.check_output(['git','-C',str(A),*args],stderr=subprocess.PIPE,text=True).strip()
assert ga('rev-parse','HEAD')==C
assert Path(ga('rev-parse','--show-toplevel')).resolve()==A
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start,inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
# A 15-million-inode volume needs a larger private discovery database.
old=inspect(O/'contained');assert old['binding']['unit']=='timelearner-018c0c37-1fdc-440a-a8f5-94e87e8ebce3.service'
if not old['all_processes_closed']:
 subprocess.run(['systemctl','--user','kill','--signal=SIGINT',old['binding']['unit']],check=True)
 for _ in range(60):
  if inspect(O/'contained')['all_processes_closed']:break
  time.sleep(.5)
 assert inspect(O/'contained')['all_processes_closed']
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
assert not any(r['state']=='held'and r['job_id']=='M40-Data4-full-discovery-20261206-a1'for r in reg.inspect()['leases'])
common='''from pathlib import Path
import os,sys,threading,subprocess,json,shutil
A=Path(ACTOR);B=Path(BASE);O=Path(OUTPUT)
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve(JOB,RESOURCES,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=DISK))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
BODY
finally:
 stop.set();t.join(15);reg.release(lease['token'],note='Owned consolidation maintenance completed; source data not deleted')
'''
items=[]
for role,disk,resources,body in [
 ('Data2-mirror',4*1024**3,[dict(path=str(O/'mirror'),access='write'),dict(path='/media/user/Data/Nmsdk-StructTrainExpArchive',access='write'),dict(path='/mnt/disk2tb/Nmsdk-StructTrainExpData/archive',access='read'),dict(path=str(A),access='read')]," from Scripts.StructTrain.TimeLearner.archive_consolidation import mirror_data2\n result=mirror_data2(Path('/media/user/Data/Nmsdk-StructTrainExpArchive'),Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'),O/'mirror/payload')\n print(json.dumps(result),flush=True)"),
 ('Data4-discovery-a2',16*1024**3,[dict(path=str(O/'discovery-a2'),access='write'),dict(path=str(A),access='read')]," from Scripts.StructTrain.TimeLearner.storage_inventory import inventory\n os.nice(10)\n assert shutil.disk_usage(O).free>=24*1024**3\n result=inventory([Path('/media/user/Data')],O/'discovery-a2/payload',excluded=[O,Path('/media/user/Data/user_Downloads'),Path('/media/user/Data/DevLine'),Path('/media/user/Data/.Trash-1000')],minimum_free_bytes=8*1024**3,maximum_database_bytes=16*1024**3)\n print(json.dumps({k:v for k,v in result.items()if k!='file_types'}),flush=True)")]:
 sub=O/('mirror'if role=='Data2-mirror'else'discovery-a2');sub.mkdir(exist_ok=True)
 worker=sub/'worker.py'
 code=common.replace('ACTOR',repr(str(A))).replace('BASE',repr(str(B))).replace('OUTPUT',repr(str(O))).replace('JOB',repr('M40-consolidation-'+role+'-20261206-a1')).replace('RESOURCES',repr(resources)).replace('DISK',repr(disk)).replace('BODY',body)
 ast.parse(code)
 if worker.exists():assert worker.read_text()==code
 else:worker.write_text(code)
 runtime=dict(schema_version=2,source_closure=dict(kind='Data4_consolidation',commit=C,role=role),executable=file_record(Path(sys.executable)),app_ini=file_record(worker),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role=role,native_experiments=False))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
 binding=start(runtime,['-B',str(worker)],str(A),sub/'contained',memory_bytes=512*1024**2,tasks=32,maximum_wall_seconds=86400)
 items.append(dict(role=role,output=str(sub),binding=binding))
print(json.dumps(dict(actor=str(A),source_commit=C,original_discovery_closed=True,original_data_unchanged=True,jobs=items)))
""".replace('COMMIT',repr(commit));ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=200)
(T/'tl-data4-mirror-and-full-discovery-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-4000:],p.stderr[-1800:])
