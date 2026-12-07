from tl_remote_api_20261130 import *
W=r'''from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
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
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=q['floor']+1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');roots=[Path(p)for p in q['source_directories']];resources=[dict(path=str(p),access='read')for p in [A,C,*roots]]+[dict(path=str(O),access='write')];lease=pool.reserve(q['job_id'],resources,ttl_seconds=600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

def guard():assert not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=q['floor']and _allocated_output_bytes(O)<=1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'};closures={};records={}
 for n,p in enumerate(roots):
  assert p.is_dir()and p.resolve(strict=True)==p
  for folder,dirs,names in os.walk(p,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git');assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for name in sorted(names):
    if name=='.git':continue
    f=Path(folder)/name;assert f.is_file()and not f.is_symlink();files['source-'+str(n)+'/'+f.relative_to(p).as_posix()]=f
 for raw in q['contained_groups']:
  p=Path(raw);r=inspect(p);assert r['all_processes_closed'];closures[raw]=r
 for raw in q['closed_owner_files']:
  owner=load(Path(raw));assert owner['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip();stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']
 for raw in q['terminal_files']:
  p=Path(raw);v=load(p);assert v.get('execution')=='completed';records[raw]=file_record(p)
 write(O/'native-closures-and-terminals.json',dict(groups=closures,terminals=records,source_directories=q['source_directories']));files['native-closures-and-terminals.json']=O/'native-closures-and-terminals.json';expanded=sum(p.stat().st_size for p in files.values());assert expanded<=q['maximum_expanded_bytes'];write(O/'input-inventory.json',dict(members=len(files),expanded_bytes=expanded,all_original_sources_retained=True));guard();bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert bundle['expanded_bytes']==expanded and bundle['archive_bytes']<=1024**3;primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);assert resolve(primary,arc).is_file()and resolve(reference,arc).is_file()and _source_snapshot(A,q['actor_commit'])==before
 for raw,r in records.items():assert file_record(Path(raw))==r
 receipt=dict(kind=q['catalogue_kind'],schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=expanded,source_directories=q['source_directories'],original_native_groups_reobserved_closed=True,actual_source_terminals_verified=True,full_sources_retained=True,SDK_included=q['SDK_included'],SDK_dependency=q.get('SDK_dependency'),independent_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/q['catalogue_relative'];write(p,receipt);fr=settled(p,encoded(receipt));write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_retry=True,sources_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Full closed original source archive published or failed without repeating Native.')
'''
ast.parse(W,feature_version=(3,10))
B='/media/user/Data/TimeLearnerRefactor';j='M40-three-GenNs-search-policies-original-Train-archive-20261130';names=['stockgen-ns-branch-geometry2-m40-20261130','stockgen-ns-classic-roundrobin1-m40-20261130','stockgen-ns-classic-geometry2-m40-20261130'];roots=[];groups=[];terminals=[]
for n in names:
 roots.extend([B+'/readbacks/'+n,B+'/readbacks/'+n+'-controller',B+'/requests/'+n]);groups.extend([B+'/readbacks/'+n+'-controller/process/contained']+[B+'/readbacks/'+n+'/'+v+'/process/contained'for v in ['preflight','factor-preflight','train']]);terminals.append(B+'/readbacks/'+n+'/terminal.json')
q=dict(kind='timelearner_full_closed_search_policy_Train_primary_archive',schema_version=1,job_id=j,unit='timelearner-'+j,base=B,actor=B+'/operators/matrix-python-guard89-0a0d-20261129',actor_commit='0a0d7c2344512fa214e89adb254b2c562fec1e71',source_directories=roots,contained_groups=groups,closed_owner_files=[],terminal_files=terminals,floor=16*1024**3,archive='/media/user/Data/Nmsdk-StructTrainExpArchive',maximum_expanded_bytes=4*1024**3,catalogue_kind='timelearner_three_Gen_Ns_search_policy_original_Train_primary',catalogue_relative='experiments/2026-11-30/M40-three-GenNs-search-policies-original-Train-primary-20261130.json',SDK_included=False,SDK_dependency='experiments/2026-11-30/M40-BranchRs-PSI25-complete-Train-primary-20261130.json',new_native_model_calls=0);D=T/(j+'-controls');D.mkdir();(D/'worker.py').write_text(W,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('17',B,j,D,memory=2*1024**3,wall=19000))
