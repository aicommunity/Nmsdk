from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
def settled(p,raw):
 previous=None
 for i in range(6):
  try:
   v=file_record(p);assert v['size']==len(raw)and v['sha256']==hashlib.sha256(raw).hexdigest()
   if previous==v:return v
   previous=v
  except(OSError,ValueError,RuntimeError):previous=None
  time.sleep(2)
 raise RuntimeError('owned_new_catalogue_not_stable')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=q['floor']+q['maximum_archive_bytes']
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');roots=[Path(p)for p in q['source_directories']];resources=[dict(path=str(p),access='read')for p in [A,C,*roots]]+[dict(path=str(O),access='write')];lease=pool.reserve(q['job_id'],coalesce_resource_requests(resources),ttl_seconds=600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_archive_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

heartbeat_lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('archive_watchdog_failed:'+repr(errors))
 if time.monotonic()-begun>18000:raise RuntimeError('archive_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('archive_cancel_requested')
 if shutil.disk_usage(B).free<q['floor']:raise RuntimeError('archive_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_archive_bytes']:raise RuntimeError('archive_output_budget')
 with heartbeat_lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'};closures={};records={};aliases=[]
 for n,p in enumerate(roots):
  assert p.is_dir()and p.resolve(strict=True)==p
  for folder,dirs,names in os.walk(p,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git');assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for name in sorted(names):
    if name=='.git':continue
    f=Path(folder)/name;assert f.is_file()
    if f.is_symlink():
     target=f.resolve(strict=True);assert f.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and f.parent.name=='EventsLog'and f.parent.parent.name=='native.events-log'and target.parent==f.parent and target.name.startswith('NeuroModeler.')and not target.is_symlink();aliases.append(dict(path=str(f),original_link_text=os.readlink(f),target=file_record(target),regular_member_preserves_bytes_not_link_semantics=True))
    files['source-'+str(n)+'/'+f.relative_to(p).as_posix()]=f
 for raw in q['contained_groups']:
  p=Path(raw);r=inspect(p);assert r['all_processes_closed'];closures[raw]=r
 for raw in q['closed_owner_files']:
  owner=load(Path(raw));assert owner['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip();stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']
 for raw in q['terminal_files']:
  p=Path(raw);v=load(p);assert v.get('execution')=='completed';records[raw]=file_record(p)
 for raw in q['source_directories']:
  root=Path(raw)
  for f in root.rglob('loaded-files.json'):
   loaded=load(f)
   for rec in loaded:
    p=Path(rec['path']);actual=file_record(p);assert all(actual[z]==rec[z]for z in('size','sha256'));files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 runtime=load(Path(q['runtime']))
 for role in ['executable','app_ini','compiler']:
  rec=runtime[role];p=Path(rec['path']);actual=file_record(p);assert all(actual[z]==rec[z]for z in('size','sha256'));files['runtime-build/'+role+'-'+p.name]=p
 control_bindings=[]
 for index,raw in enumerate(q['control_roots']):
  root=Path(raw)
  def git(*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT,timeout=90)
  head=git('rev-parse','HEAD').decode().strip();tracked=git('ls-tree','-r','--name-only','HEAD').decode().splitlines()
  for rel in tracked:assert (root/rel).read_bytes()==git('show','HEAD:'+rel)
  dest=O/('control-'+str(index)+'.bundle');git('bundle','create',str(dest),'HEAD');files['control-Git/'+dest.name]=dest;control_bindings.append(dict(path=str(root),commit=head,tracked_bytes_verified=len(tracked)))
 write(O/'control-Git-bindings.json',control_bindings);files['control-Git-bindings.json']=O/'control-Git-bindings.json'
 write(O/'native-closures-and-terminals.json',dict(groups=closures,terminals=records,source_directories=q['source_directories'],observed_glog_symlinks_archived_as_regular=aliases));files['native-closures-and-terminals.json']=O/'native-closures-and-terminals.json';expanded=sum(p.stat().st_size for p in files.values());assert expanded<=q['maximum_expanded_bytes'];write(O/'input-inventory.json',dict(members=len(files),expanded_bytes=expanded,all_original_sources_retained=True));guard();bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert bundle['expanded_bytes']==expanded and bundle['archive_bytes']<=q['maximum_archive_bytes'];primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);assert resolve(primary,arc).is_file()and resolve(reference,arc).is_file()and _source_snapshot(A,q['actor_commit'])==before
 for raw,r in records.items():assert file_record(Path(raw))==r
 for alias in aliases:assert os.readlink(alias['path'])==alias['original_link_text']and file_record(Path(alias['path']).resolve(strict=True))==alias['target']
 receipt=dict(kind=q['catalogue_kind'],schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=expanded,source_directories=q['source_directories'],original_native_groups_reobserved_closed=True,actual_source_terminals_verified=True,full_sources_retained=True,glog_alias_compatibility='retain-regular-glog-aliases-v1',glog_alias_count=len(aliases),SDK_included=q['SDK_included'],SDK_dependency=q.get('SDK_dependency'),independent_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/q['catalogue_relative'];write(p,receipt);fr=settled(p,encoded(receipt));write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_native_retry=True,sources_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Full closed original source archive published or failed without repeating Native.')
