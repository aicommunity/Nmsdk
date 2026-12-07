from tl_remote_api_20261130 import *
import importlib.util,shutil
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
old=T/'classic-rs-traversal-matched-cold-pair-win14-20261130-controls';j='Win14-ClassicRs-roundrobin-cold-full-primary-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir()
def git(*args):return subprocess.check_output(['git','-C',str(old),*args])
head=git('rev-parse','HEAD').decode().strip();git('bundle','create',str(D/'parent-controls.bundle'),'HEAD');files={}
for name in git('ls-tree','-r','--name-only','HEAD').decode().splitlines():
 raw=git('show','HEAD:'+name);files[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
w=r'''from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,sys,threading,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
stop=threading.Event();errors=[];started=time.monotonic()
def guard():
 if errors:raise RuntimeError('archive_watchdog_failed:'+repr(errors))
 if(C/'cancel.request').exists():raise RuntimeError('archive_cancel_requested')
 if time.monotonic()-started>18000:raise RuntimeError('archive_wall_budget')
 if shutil.disk_usage(B).free<32*1024**3:raise RuntimeError('archive_disk_floor')
 if sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>128*1024**2:raise RuntimeError('archive_output_budget')
def watch():
 while not stop.wait(15):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(C/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerClosedTrainArchive-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=4*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];parent=B/'controls'/q['parent_job'];case=B/'jobs'/q['parent_job']/'round-robin';terminal=load(case/'terminal.json');assert terminal['native_execution']=='completed'and terminal['full_primary_audit_pending'];closures={}
 for phase in ['preflight','train']:
  owned=load(case/phase/'process/owned-process.json');assert _group_closed(api,k,owned);closures[phase]=owned
 before=_source_snapshot(A,q['actor_commit']);rt=load(parent/'..'/q['source_runtime_control']/'runtime.json');assert source_closure(Path(q['sdk']))==rt['source_closure'];O.mkdir();thread=threading.Thread(target=watch,daemon=True);thread.start();files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','parent-control-Git.bundle':C/'parent-controls.bundle'}
 for name,expected in q['parent_tracked_files'].items():
  p=parent/name;actual=file_record(p);assert actual['size']==expected['bytes']and actual['sha256']==expected['sha256'];files['parent-controls/'+name]=p
 for role,root in [('closed-case',case),('SDK',Path(q['sdk'])),('python-source',A)]:
  for folder,dirs,names in os.walk(root):
   dirs[:]=sorted(d for d in dirs if d!='.git');assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for name in names:
    if name=='.git':continue
    p=Path(folder)/name;assert p.is_file()and not p.is_symlink();files[role+'/'+p.relative_to(root).as_posix()]=p
 for phase in ['preflight','train']:
  for rec in load(case/phase/'process/loaded-files.json'):
   p=Path(rec['path']);r=file_record(p);assert r['size']==rec['size']and r['sha256']==rec['sha256'];files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 for role in ['executable','compiler','app_ini']:
  rec=rt[role];p=Path(rec['path']);r=file_record(p);assert r['size']==rec['size']and r['sha256']==rec['sha256'];files['runtime-build/'+role+'-'+p.name]=p
 write(O/'closure.json',dict(closed_groups=closures,parent_controller_remains_active=True,only_first_closed_case_archived=True,full_primary_audit_pending=True));files['closure.json']=O/'closure.json';write(O/'runtime.json',rt);files['runtime.json']=O/'runtime.json';assert sum(p.stat().st_size for p in files.values())<=4*1024**3;guard();body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert body['archive_bytes']<=128*1024**2;receipt=dict(kind='timelearner_Classic_Rs_round_robin_closed_cold_case',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],parent_control_commit=q['parent_control_commit'],original_terminal=terminal,closed_native_groups_reobserved=True,parent_sequential_control_untouched=True,full_primary_audit_pending=True,classification_not_performed=True,SDK_included=True,new_native_calls=0,scientific_verdict=None);p=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');p.write_bytes(raw);previous=None
 for i in range(6):
  try:
   rec=file_record(p);assert rec['size']==len(raw)and rec['sha256']==hashlib.sha256(raw).hexdigest()
   if rec==previous:break
   previous=rec
  except(OSError,ValueError,RuntimeError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_archive_catalogue_not_settled')
 assert _source_snapshot(A,q['actor_commit'])==before and all(_group_closed(api,k,o)for o in closures.values());write(C/'terminal.json',dict(execution='completed',catalogue=rec,receipt=receipt,new_native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));traceback.print_exc();raise
finally:stop.set()
'''
ast.parse(w,feature_version=(3,14));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,base='C:/Projects/TimeLearnerWorker',actor='C:/Projects/TimeLearnerWorker/source-generated-catalogue-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',sdk='C:/Projects/TimeLearnerWorker/source-tl0d-20261130',parent_job='classic-rs-traversal-matched-cold-pair-win14-20261130',source_runtime_control='classic-nsgen-cap32-win14-actual-test-20261130-frozen-test',parent_control_commit=head,parent_tracked_files=files,archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('14',q['base'],j,D,q['actor'],'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))
