"""Bounded engineering ownership; no matrix or scientific retry dispatcher."""
import sys,os,time,json,hashlib,subprocess,threading,traceback,gc,shutil
from pathlib import Path
G=1024**3
B=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work');H=Path('/media/user/Data/TimeLearnerRefactor')
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
class Engineering:
 def __init__(self,controls):
  self.c=Path(controls);self.q=read(self.c/'request.json');self.j=self.q['job_id'];self.o=B/'readbacks'/self.j
  assert self.c==B/'controls'/self.j and not self.o.exists()
  assert Path('/proc/self/cgroup').read_text().strip().endswith('/dendr-timelearner2-'+self.j+'.service')
  for n,s in self.q['files'].items():assert hashlib.sha256((self.c/n).read_bytes()).hexdigest()==s
  self.o.mkdir();self.lease=None;self.thread=None;self.stop=threading.Event();self.errors=[];self.native=[]
 def progress(self,**v):
  p=self.o/'progress.pending.json';p.write_bytes((json.dumps(v,allow_nan=False)+'\n').encode());os.replace(p,self.o/'progress.json')
 def begin(self):
  deadline=min(time.monotonic()+3600,time.monotonic()+self.q['technical_deadline_unix']-time.time()-7200)
  for dep in self.q['dependencies']:
   while True:
    self.progress(stage='waiting_for_closed_dependency',dependency=dep)
    r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+dep+'.service','-p','MainPID','-p','ActiveState'],capture_output=True,text=True,check=True,timeout=15)
    h=dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l);p=B/'readbacks'/dep
    if h['MainPID']=='0' and h['ActiveState'] not in ('active','activating','deactivating'):
     assert not (p/'failure.json').exists(),'closed_dependency_failed:'+dep
     t=read(p/'terminal.json');assert t['execution']=='completed' and t['validity']=='valid' and t['source_unchanged'];break
    assert time.monotonic()<deadline,'bounded_dependency_window_exhausted';time.sleep(10)
  self.sdk=B/'sdk'/self.q['build_job'];self.runtime=B/'runtime'/self.q['build_job'];self.cache=B/'build-cache'/self.q['build_job']
  sys.path.insert(0,str(self.sdk));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
  from Scripts.StructTrain.TimeLearner.runtime import source_closure
  from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
  self.registry=Reservations.open_existing(H/'resource-reservations.sqlite3')
  while self.lease is None:
   available=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
   assert time.monotonic()<deadline,'Main_admission_deadline'
   if available<self.q['Main_memory_bytes']+G:time.sleep(5);continue
   try:self.lease=self.registry.reserve('dtl2-'+self.j,[dict(path=str(p),access=a) for p,a in ((self.c,'read'),(self.sdk,'read'),(self.runtime,'read'),(self.cache,'read'),(self.o,'write'))]+[dict(path=p,access='read') for p in self.q.get('extra_read_paths',[])],ttl_seconds=18000,demands=dict(memory_bytes=self.q['Main_memory_bytes'],disk_bytes=24*G,slots=1))
   except ReservationError as e:
    assert str(e) in ('reservation_capacity_exhausted','reservation_resource_conflict');time.sleep(5)
  write(self.o/'reservation.json',self.lease);self.before=source_closure(self.sdk)
  assert self.before==read(B/'readbacks'/self.q['build_job']/'source-before.json')
  self.manifest=read(B/'readbacks'/self.q['build_job']/'NeuroModelerConsole-runtime.json');verify_runtime(self.manifest)
  assert self.manifest['source_closure']==self.before
  write(self.o/'source-before.json',self.before);write(self.o/'runtime.json',self.manifest)
  self.deadline=min(time.monotonic()+14400,time.monotonic()+self.q['technical_deadline_unix']-time.time())
  def beat():
   while not self.stop.wait(10):
    try:self.monitor();self.registry.heartbeat(self.lease['token'],ttl_seconds=18000)
    except BaseException as e:
     self.errors.append(repr(e))
     for p in self.native:
      if (p/'contained/request.json').exists() and not (p/'result.json').exists():(p/'cancel.request').touch(exist_ok=True)
     return
  self.thread=threading.Thread(target=beat,daemon=True);self.thread.start()
 def monitor(self,*_):
  assert not self.errors and time.monotonic()<self.deadline and time.time()<self.q['technical_deadline_unix'],'engineering_wall_or_heartbeat_limit'
  from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
  assert _allocated_output_bytes(self.o)<=24*G and shutil.disk_usage(B).free>=64*G,'engineering_disk_budget'
 def parent_memory(self,amount):
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  assert all(inspect(p/'contained')['all_processes_closed'] for p in self.native if (p/'contained/request.json').exists())
  gc.collect();subprocess.run(['systemctl','--user','set-property','--runtime','dendr-timelearner2-'+self.j+'.service','MemoryMax='+str(amount)],check=True,timeout=15)
 def execute(self,manifest,args,p,seconds,*,cooperative=False):
  from Scripts.StructTrain.TimeLearner.runtime import applied_loader_environment
  from Scripts.StructTrain.TimeLearner.contained_runner import execute
  from Scripts.StructTrain.TimeLearner.contained_process import resource_usage
  self.monitor();assert self.deadline-time.monotonic()>=seconds,'insufficient_engineering_phase_time'
  self.parent_memory(self.q['Main_memory_bytes']-self.q['Native_memory_bytes']);self.native.append(p)
  with applied_loader_environment(manifest):r=execute(manifest,args,Path(manifest['executable']['path']).parent,p,seconds,memory_bytes=self.q['Native_memory_bytes'],tasks=256,cooperative_capture=cooperative,monitor=self.monitor,resource_usage=True)
  write(p.parent/(p.name+'-closed.json'),r)
  assert r['execution']=='completed' and r['returncode']==0 and r['all_processes_closed'] and r['runtime_provenance']=='loaded_files_captured'
  write(p.parent/(p.name+'-resources.json'),resource_usage(p/'contained'))
  self.parent_memory(self.q['Main_memory_bytes']);return r
 def finish(self,results):
  from Scripts.StructTrain.TimeLearner.runtime import source_closure
  assert source_closure(self.sdk)==self.before and not self.errors
  write(self.o/'terminal.json',dict(execution='completed',validity='valid',source_unchanged=True,cases=results,new_runtime_admitted=False,scientific_Train_calls=0,technical_retry_slots_consumed=0))
  self.progress(stage='closed_not_scientifically_admitted',cases=len(results))
 def failure(self,e):write(self.o/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),automatic_retry=False,scientific_Train_calls=0))
 def close(self):
  self.stop.set()
  if self.thread:self.thread.join(timeout=12)
  if self.lease:
   from Scripts.StructTrain.TimeLearner.contained_process import inspect
   own=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')/'cgroup.procs'
   closed=set(map(int,own.read_text().split()))=={os.getpid()} and all(inspect(p/'contained')['all_processes_closed'] for p in self.native if (p/'contained/request.json').exists())
   if closed:self.registry.release(self.lease['token'],note='All engineering children and owned groups closed; preserve outcomes; no scientific admission inferred')
