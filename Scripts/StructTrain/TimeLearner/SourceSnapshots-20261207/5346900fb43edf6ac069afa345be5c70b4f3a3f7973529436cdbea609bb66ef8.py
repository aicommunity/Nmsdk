from pathlib import Path
import os,sys,json,subprocess,time,threading,traceback,shutil,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());H=Path(q['home_root']);B=Path(q['registry_root']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=H/'source';build=H/'build';runtime=H/'runtime';logs=H/'logs';assert not O.exists()and all(not p.exists()for p in(S,build,runtime,logs));O.mkdir();logs.mkdir(parents=True);stream=(logs/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=stream;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,snapshot
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
pool=disk=lease=dl=None;child=None;done=threading.Event();errors=[];watcher=None
try:
 def write(n,v):
  with(O/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 def require(v,r):
  if not v:raise ValueError(r)
 require(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'H1_linux_worker_changed')
 require(shutil.disk_usage(H).free>=q['minimum_home_free_bytes']+q['maximum_home_output_bytes'],'H1_linux_home_admission')
 before=_source_snapshot(A,q['actor_commit']);old=Path(q['old_sdk']);oldbefore=source_closure(old)
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(old,'read'),(Path(q['resource_root']),'read'),(Path(q['gtest_source']),'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(H),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_home_output_bytes']));write('reservations.json',dict(main=lease,home=dl))
 def guard():
  require(not errors,'H1_linux_monitor_error:'+repr(errors));require(not(C/'cancel.request').exists(),'H1_linux_cancelled');require(shutil.disk_usage(H).free>=q['minimum_home_free_bytes'],'H1_linux_home_floor');require(shutil.disk_usage(B).free>=8*1024**3,'H1_linux_data_floor');require(_allocated_output_bytes(H)<=q['maximum_home_output_bytes'],'H1_linux_output_bound');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not done.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e))
    if child is not None and child.poll()is None:child.terminate()
 watcher=threading.Thread(target=watch,daemon=True);watcher.start();packets=H/'generated-packets';packets.mkdir();namespace={}
 for rel,commit in q['source_commits'].items():
  guard();tag={'.':'root','Libraries/Nmsdk-PulseLib':'Pulse','Bin':'Bin'}.get(rel)
  if tag:
   projection=json.loads((C/(tag+'-projection.json')).read_bytes());packet_root=C
  else:
   tag=rel.replace('/','-');projection=build_projection(old/rel,commit,q['source_prefixes'][rel],packets/(tag+'.pack'));projection['pack']['path']=tag+'.pack';packet_root=packets
  require(projection['commit']==commit,'H1_linux_projection_commit');result=restore_repository(S if rel=='.'else S/rel,projection,packet_root)
  for name,record in projection['inventory'].items():
   if any(name.startswith(p)if p.endswith('/')else name==p for p in projection['prefixes']):namespace[(rel+'/'if rel!='.'else'')+name]={'bytes':record['bytes'],'sha256':record['sha256']}
  write('source-'+tag+'.json',result)
 closure=source_closure(S);require({('.'if k=='root'else k):v['head']for k,v in closure.items()}==q['source_commits'],'H1_linux_closure_mismatch')
 namespace_file=H/'source-namespace.json';namespace_file.write_text(json.dumps(namespace,sort_keys=True,indent=2)+'\n','utf8');write('source-closure.json',closure)
 def run(label,args,limit):
  global child
  guard();out=logs/(label+'.log');started=time.monotonic()
  with out.open('xb')as f:
   child=subprocess.Popen(args,cwd=H,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','TMPDIR':str(logs)})
   while child.poll()is None:
    guard();require(time.monotonic()-started<limit,'H1_linux_phase_timeout:'+label);time.sleep(2)
   code=child.returncode;child=None
  write(label+'-result.json',dict(returncode=code,wall_seconds=time.monotonic()-started,log=file_record(out)));require(code==0,'H1_linux_phase_failed:'+label)
 command=[q['cmake_command'],'-S',str(S),'-B',str(build),'-G','Unix Makefiles','-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DNMSDK_RESOURCE_ROOT='+q['resource_root']]+['-D'+k+'='+v for k,v in sorted(q['cache_definitions'].items())];write('configure-command.json',command);run('configure',command,900);run('build',[q['cmake_command'],'--build',str(build),'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','2'],21600)
 for file in('NeuroModelerConsole','Test_PulseLib_StorageComponents'):require((runtime/file).is_file(),'H1_linux_missing_target:'+file)
 ini=runtime/'NeuroModelerConsole.ini'
 if ini.exists():(logs/'cmake-generated-original.ini').write_bytes(ini.read_bytes())
 ini.write_bytes(Path(q['original_ini']).read_bytes())
 manifests={}
 for file in('NeuroModelerConsole','Test_PulseLib_StorageComponents'):
  manifest=snapshot(S,runtime/file,ini,build/'CMakeCache.txt');p=logs/(file+'-runtime.json');p.write_text(json.dumps(manifest,indent=2)+'\n','utf8');manifests[file]=file_record(p)
 require(source_closure(S)==closure and source_closure(old)==oldbefore and _source_snapshot(A,q['actor_commit'])==before,'H1_linux_source_changed')
 write('terminal.json',dict(execution='completed',validity='isolated_declared_SDK_built',source_closure=closure,manifests=manifests,namespace=file_record(namespace_file),home_root=str(H),native_acceptance='pending declared12 legacy lifecycle cases and affected healthy reset controls',scientific_Train_added=False,scientific_verdict=None))
except BaseException as e:
 with(O/'failure.json').open('x',encoding='utf8')as f:json.dump(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True),f,indent=2)
 raise
finally:
 done.set()
 if watcher is not None:watcher.join(timeout=15)
 if child is not None and child.poll()is None:
  child.terminate()
  try:child.wait(timeout=20)
  except subprocess.TimeoutExpired:child.kill();child.wait(timeout=10)
 if dl is not None:disk.release(dl['token'],note='private Linux SDK build ended')
 if lease is not None:pool.release(lease['token'],note='private Linux SDK build ended; no scientific Train')
