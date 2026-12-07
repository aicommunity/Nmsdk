from pathlib import Path
import os,subprocess,json,concurrent.futures,ast
T=Path(os.environ['TEMP'])
L=r"""
from pathlib import Path
import sys,os,json,subprocess
host=HOST;B=Path(BASE);A=B/'operators'/ACTOR
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
O=B/'maintenance/Data4Consolidation-20261206-a1'/('outside-'+host)
O.mkdir(parents=True,exist_ok=False)
roots=[str(p) for p in Path('/home/user').iterdir() if p.is_dir() and not p.is_symlink() and any(w in p.name.lower() for w in ('nmsdk','timelearner','tl-agent')) and 'axone' not in p.name.lower()]
if host=='4':roots.append('/mnt/disk2tb/Nmsdk-StructTrainExpData')
worker=O/'worker.py'
code='''from pathlib import Path
import sys,os,threading,json
A=Path(ACTOR_PATH);B=Path(BASE_PATH);O=Path(OUTPUT_PATH)
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.storage_inventory import inventory
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve(JOB,[dict(path=str(O),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=DB_BUDGET))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10)
 result=inventory(ROOTS,O/'payload',excluded=[O],minimum_free_bytes=FREE_FLOOR,maximum_database_bytes=DB_BUDGET)
 print(json.dumps({k:v for k,v in result.items() if k!='file_types'}),flush=True)
finally:
 stop.set();t.join(15);reg.release(lease['token'],note='Read-only outside-Data4 discovery finished; no source deleted')
'''
for k,v in [('ACTOR_PATH',str(A)),('BASE_PATH',str(B)),('OUTPUT_PATH',str(O)),('JOB','Data4-outside-inventory-'+host+'-20261206-a1'),('ROOTS',roots),('FREE_FLOOR',(32 if host=='12' else 8 if host=='17' else 4)*1024**3),('DB_BUDGET',(8 if host=='4' else 2)*1024**3)]:code=code.replace(k,repr(v))
compile(code,str(worker),'exec');worker.write_text(code,encoding='utf8')
runtime=dict(schema_version=2,source_closure=dict(kind='Data4_outside_discovery',commit='ba956d9cac0390b59b6eb056da7a5f9e7b42597b',role=host),executable=file_record(Path(sys.executable)),app_ini=file_record(worker),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='outside-storage-discovery',native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(worker)],str(A),O/'contained',memory_bytes=512*1024**2,tasks=32,maximum_wall_seconds=86400)
print(json.dumps(dict(output=str(O),roots=roots,binding=binding)))
"""
W=r"""
from pathlib import Path
import os,sys,json,subprocess,hashlib
host=HOST;B=Path(BASE);A=B/'operators/data4-storage-ba956d9cac03-20261206'
O=B/'maintenance/Data4Consolidation-20261206-a1'/('outside-'+host)
O.mkdir(parents=True,exist_ok=False)
roots=[str(p.resolve()) for p in [B,Path('C:/Projects/Nmsdk'),Path('D:/Projects/Nmsdk'),Path('D:/tl')] if p.is_dir() and not p.is_symlink()]
worker=O/'worker.py'
code='''from pathlib import Path
import sys,os,json,traceback
O=Path(OUTPUT_PATH)
with (O/'controller.log').open('x',encoding='utf8') as log:
 sys.stdout=log;sys.stderr=log
 try:
  sys.path.insert(0,ACTOR_PATH);sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.storage_inventory import inventory
  result=inventory(ROOTS,O/'payload',excluded=[O],minimum_free_bytes=8*1024**3,maximum_database_bytes=2*1024**3)
  print(json.dumps({k:v for k,v in result.items() if k!='file_types'}),flush=True)
 except BaseException:
  traceback.print_exc();log.flush();raise
'''
for k,v in [('OUTPUT_PATH',str(O)),('ACTOR_PATH',str(A)),('ROOTS',roots)]:code=code.replace(k,repr(v))
compile(code,str(worker),'exec');worker.write_text(code,encoding='utf8')
request=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-Data4OutsideInventory-'+host+'-20261206-a1',maximum_wall_seconds=86400,python_executable=sys.executable,worker_script=str(worker),working_directory=str(A),worker_sha256=hashlib.sha256(worker.read_bytes()).hexdigest(),controller_user=os.environ['USERDOMAIN']+'\\'+os.environ['USERNAME'])
p=O/'task-request.json';p.write_text(json.dumps(request),encoding='utf8')
q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(A/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(p)],capture_output=True,timeout=40,creationflags=0x08000000)
assert q.returncode==0,q.stderr.decode(errors='replace')
(O/'task-start-result.json').write_bytes(q.stdout)
print(json.dumps(dict(output=str(O),roots=roots,task=json.loads(q.stdout))))
"""
configs=[('11','/home/user/timelearner-refactor','python3'),('12','/home/user/Nmsdk-experiments','python3'),('4','/home/user/Nmsdk-experiments','python3'),('17','/media/user/Data/TimeLearnerRefactor','python3'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,b,py=c
 if h in ('8','14'):
  code=W.replace('host=HOST;B=Path(BASE);', 'host='+repr(h)+';B=Path('+repr(b)+');')
 else:
  name='data4-relocation-ba956d9cac03-20261206'if h=='17'else'data4-storage-ba956d9cac03-20261206'
  code=L.replace('host=HOST;B=Path(BASE);A=B/\'operators\'/ACTOR','host='+repr(h)+';B=Path('+repr(b)+');A=B/\'operators\'/'+repr(name))
 # Only replace bootstrap placeholders, never mutate nested worker placeholders.
 compile(code,'bootstrap','exec')
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if h!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'if h in ('8','14')else'python3 -B -']
 p=subprocess.run(cmd,input=code,capture_output=True,text=True,encoding='utf8',timeout=90)
 (T/('tl-outside-inventory-launch-'+h+'-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
 print(h,p.returncode,p.stdout[-1200:],p.stderr[-1500:],flush=True)
with concurrent.futures.ThreadPoolExecutor(6)as pool:list(pool.map(one,configs))
