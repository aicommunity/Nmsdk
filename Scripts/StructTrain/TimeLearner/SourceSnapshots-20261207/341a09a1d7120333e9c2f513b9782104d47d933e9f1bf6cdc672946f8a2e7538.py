from pathlib import Path
import os,subprocess,json,hashlib,time,base64,sys
T=Path(os.environ['TEMP']).resolve();P=T/'tl-local-metrics-report-cache-package-20261206-a1/payload'
index=json.loads((P/'bundle/bundle.json').read_bytes())
SSH=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=6','-J','user@10.245.1.12','user@10.245.1.17']
BASE='/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-a1/publications/local-metrics-report-cache-a1'
BOOT=r'''
from pathlib import Path
import sys,base64,json
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);O.mkdir(parents=True,exist_ok=False)
code=base64.b64decode(CODE).decode();compile(code,str(O/'worker.py'),'exec');(O/'worker.py').write_text(code,encoding='utf8')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
runtime=dict(schema_version=2,source_closure=dict(kind='closed_archive_object_receive',commit='ae918ee33d04135bb4e0938351d68f4785c3b0b3'),executable=file_record(Path(sys.executable)),app_ini=file_record(O/'worker.py'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='archive-object-receive',native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(O/'worker.py')],str(A),O/'contained',memory_bytes=512*1024**2,tasks=32,maximum_wall_seconds=7200)
print(json.dumps(dict(output=str(O),binding=binding)))
'''
WORKER=r'''
from pathlib import Path
import sys,threading,json
cfg=CONFIG;B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(cfg['control']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.archive_receive import receive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve(cfg['job'],[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=2*cfg['expected']['bytes']+32*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:result=receive(O,AR,cfg['expected'],reg,lease['token'],source=cfg['source'],startup_seconds=120,idle_seconds=120)
finally:stop.set();t.join(15);reg.release(lease['token'],note='Owned exact closed archive object receive completed or failed; original source retained')
print(json.dumps(result),flush=True)
'''
def remote(code):
 p=subprocess.run(SSH+['python3 -B -'],input=code,capture_output=True,text=True,timeout=60)
 if p.returncode:raise RuntimeError(p.stderr[-2000:])
 return json.loads(p.stdout)
def poll(o):
 return remote("from pathlib import Path\nimport json\nO=Path("+repr(o)+")\nx={}\nfor n in ['result.json','failure.json','ready.json']:\n p=O/n\n if p.is_file():x[n]=json.loads(p.read_bytes())\nprint(json.dumps(x))\n")
results=[]
for i,name in enumerate(['result.json','bundle/bundle.json','bundle/primary.tar.xz']):
 source=P/name;sha=index['archive_sha256']if name.endswith('.xz')else hashlib.sha256(source.read_bytes()).hexdigest()
 cfg=dict(control=BASE+'/'+str(i),job='M40-local-metrics-cache-receive-'+str(i)+'-20261206-a1',expected=dict(sha256=sha,bytes=source.stat().st_size),source=dict(host='local-Windows',path=str(source),logical_name=name,kind='closed_lossless_local_metrics_report_cache',sources_retained=True))
 code=WORKER.replace('CONFIG',repr(cfg));compile(code,'worker','exec')
 start=remote(BOOT.replace('OUTPUT',repr(cfg['control'])).replace('CODE',repr(base64.b64encode(code.encode()).decode())))
 (T/f'tl-local-metrics-cache-Data4-receive-{i}-launch-20261206.json').write_text(json.dumps(start),encoding='utf8')
 status={}
 for _ in range(60):
  status=poll(cfg['control'])
  if status:break
  time.sleep(1)
 if 'failure.json'in status:raise RuntimeError(status['failure.json'])
 if 'result.json'not in status:
  ready=status.get('ready.json');assert ready,('receiver_not_ready',status)
  writer="from pathlib import Path\nimport os,sys,stat,json\np=Path("+repr(ready['pipe'])+")\ns=p.lstat();assert stat.S_ISFIFO(s.st_mode)and str(s.st_dev)=="+repr(ready['dev'])+"and str(s.st_ino)=="+repr(ready['ino'])+"\nn=0\nwith p.open('wb',buffering=0)as out:\n while b:=sys.stdin.buffer.read(1024**2):\n  n+=len(b)\n  if n>"+str(cfg['expected']['bytes'])+":raise ValueError('transport_excess_bytes')\n  out.write(b)\nassert n=="+str(cfg['expected']['bytes'])+"\nprint(json.dumps({'written_bytes':n}))\n"
  command='python3 -B -c "exec(bytes.fromhex(\''+writer.encode().hex()+'\'))"'
  with source.open('rb')as stream:
   p=subprocess.run(SSH+[command],stdin=stream,capture_output=True,timeout=7200)
  (T/f'tl-local-metrics-cache-Data4-receive-{i}-transport-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))),encoding='utf8')
  assert p.returncode==0,p.stderr[-2000:]
 for _ in range(600):
  status=poll(cfg['control'])
  if 'result.json'in status or'failure.json'in status:break
  time.sleep(2)
 if 'failure.json'in status:raise RuntimeError(status['failure.json'])
 assert 'result.json'in status,status
 results.append(dict(logical_name=name,result=status['result.json'],control=cfg['control']))
 (T/'tl-local-metrics-cache-Data4-publication-progress-20261206.json').write_text(json.dumps(dict(objects=results),ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(results[-1]),flush=True)
print('ALL_LOCAL_METRICS_CACHE_OBJECTS_PUBLISHED',flush=True)
