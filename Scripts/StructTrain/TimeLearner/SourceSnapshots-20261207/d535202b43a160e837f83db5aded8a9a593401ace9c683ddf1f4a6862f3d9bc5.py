from pathlib import Path
import importlib.util,json,sys,os,time,subprocess,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);sys.path.insert(0,q['actor'])
if len(sys.argv)>1 and sys.argv[1]=='_read':
 import Scripts.StructTrain.TimeLearner
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_catalogue_reader_run',C/'reader-module.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.run(C/'request.json')
else:
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 def require(v,r):
  if not v:raise ValueError(r)
 require(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'queued_reader_worker_changed')
 P=B/'readbacks'/(q['job_id']+'-wait');require(not P.exists(),'queued_reader_fresh_wait');P.mkdir()
 def write(n,v):
  with(P/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2)
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],executable=str(Path(sys.executable).resolve(strict=True))))
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
 write('declaration.json',dict(execution='waiting',predecessor=q['predecessor_unit'],new_Native_calls=0))
 while True:
  require(time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'queued_reader_wait_or_cancel')
  state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',q['predecessor_unit'],'-p','MainPID','-p','InvocationID'],text=True).splitlines())
  require(state['InvocationID']in('',q['predecessor_invocation_id']),'queued_reader_predecessor_unit_reused')
  limits=pool.inspect()
  require(q['maximum_output_bytes']<=limits['capacity']['disk_bytes']and q['memory_bytes']<=limits['capacity']['memory_bytes'],'queued_reader_unrepresentable_capacity')
  mem={k:int(v.split()[0])*1024 for k,v in [l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines()]}
  require(mem['MemAvailable']>=q['memory_bytes']+3*1024**3,'queued_reader_host_headroom')
  if state['MainPID']=='0'and limits['reserved']['slots']==0:break
  time.sleep(5)
 write('terminal.json',dict(execution='completed',predecessor_closed=True,Main_slot_free_before_next_phase=True,new_Native_calls=0))
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),'_read'])
