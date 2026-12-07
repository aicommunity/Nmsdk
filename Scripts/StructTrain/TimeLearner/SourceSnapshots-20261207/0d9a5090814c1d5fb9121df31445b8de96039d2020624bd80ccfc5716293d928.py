from pathlib import Path
import subprocess,os,json,ast
T=Path(os.environ['TEMP']);R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git');commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
s=r"""
from pathlib import Path
import os,sys,json,subprocess,hashlib
B=Path('/media/user/Data/TimeLearnerRefactor');A0=B/'operators/matched-physical-485c2ee51047-20261204';C=COMMIT
candidates=[Path('/home/user/Nmsdk'),Path('/home/user/tl-agent/Nmsdk'),A0];G=next(p for p in candidates if(p/'.git').exists())
def git(*args):return subprocess.check_output(['git','-C',str(G),*args],stderr=subprocess.PIPE,text=True).strip()
head=git('rev-parse','HEAD');actor=B/'operators'/('data4-discovery-'+C[:12]+'-20261206');assert not actor.exists()
git('fetch','--no-recurse-submodules','origin','codex/timelearner-data4-consolidation-20261206');assert git('rev-parse',C)==C
git('worktree','add','--no-checkout','--detach',str(actor),C)
def ga(*args):return subprocess.check_output(['git','-C',str(actor),*args],stderr=subprocess.PIPE,text=True).strip()
ga('sparse-checkout','init','--cone');ga('sparse-checkout','set','Scripts');ga('checkout',C)
assert Path(ga('rev-parse','--show-toplevel')).resolve()==actor and ga('rev-parse','HEAD')==C
assert git('rev-parse','HEAD')==head
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
p=subprocess.run([sys.executable,'-B','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_storage_inventory'],cwd=actor,capture_output=True,text=True,timeout=60)
assert p.returncode==0,(p.stdout,p.stderr)
O=B/'maintenance/Data4Consolidation-20261206-a1';assert not O.exists();O.mkdir(parents=True)
(O/'inventory-tests.txt').write_text(p.stdout+p.stderr)
worker=O/'inventory-worker.py'
worker.write_text('''from pathlib import Path
import os,sys,threading,json
A=Path(ACTOR);B=Path(BASE);O=Path(OUTPUT)
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.storage_inventory import inventory
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('M40-Data4-full-discovery-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=2*1024**3))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10)
 result=inventory([Path('/media/user/Data')],O/'Data4-discovery',excluded=[O,Path('/media/user/Data/user_Downloads'),Path('/media/user/Data/DevLine'),Path('/media/user/Data/.Trash-1000')],minimum_free_bytes=8*1024**3,maximum_database_bytes=2*1024**3)
finally:
 stop.set();t.join(15);reg.release(lease['token'],note='Data4 discovery finished; no source files changed')
'''.replace('ACTOR',repr(str(actor))).replace('BASE',repr(str(B))).replace('OUTPUT',repr(str(O))))
import ast;ast.parse(worker.read_text())
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
runtime=dict(schema_version=2,source_closure=dict(kind='Data4_storage_discovery',commit=C),executable=file_record(Path(sys.executable)),app_ini=file_record(worker),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='Read-only storage discovery, no native experiments'))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(worker)],str(actor),O/'contained',memory_bytes=512*1024**2,tasks=32,maximum_wall_seconds=86400)
print(json.dumps(dict(actor=str(actor),source_commit=C,output=str(O),binding=binding,tests=p.stderr.strip(),canonical_source_HEAD_unchanged=True)))
""".replace('COMMIT',repr(commit));ast.parse(s)
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=200)
(T/'tl-data4-full-discovery-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-3500:],p.stderr[-1800:])
