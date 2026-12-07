from tl_remote_api_20261130 import *
import importlib.util
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
w=r'''from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
errors=[];stop=threading.Event();started=time.monotonic()
def guard():
 if errors:raise RuntimeError('publication_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>18000:raise RuntimeError('publication_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('publication_cancel_requested')
 if shutil.disk_usage(B).free<32*1024**3:raise RuntimeError('publication_disk_floor')
 total=sum(p.stat().st_size for p in O.rglob('*')if p.is_file())
 if total>2*1024**3:raise RuntimeError('publication_output_budget')
def watch():
 while not stop.wait(15):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(C/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerReportPublication-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=4*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];SC=B/'controls'/q['source_gallery'];S=B/'jobs'/q['source_gallery'];terminal=load(SC/'terminal.json');assert terminal['execution']=='completed'and terminal['full_soma_trials']==terminal['LT_trials']==283 and not live(api,k,load(SC/'owner.json'));source_catalogue=arc/q['catalogue_relative'];sr=file_record(source_catalogue);assert sr['sha256']==q['catalogue_sha256']and terminal['source_catalogue']['sha256']==sr['sha256'];before=_source_snapshot(A,q['actor_commit']);assert shutil.disk_usage(B).free>34*1024**3;O.mkdir();thread=threading.Thread(target=watch,daemon=True);thread.start();files={};records={}
 for folder,dirs,names in os.walk(S):
  dirs[:]=sorted(d for d in dirs if d!='mpl-config');assert all(not(Path(folder)/d).is_symlink()for d in dirs)
  for name in sorted(names):
   path=Path(folder)/name;assert path.is_file()and not path.is_symlink();key='report/'+path.relative_to(S).as_posix();files[key]=path;records[key]=file_record(path)
 for name in ['worker.py','request.json','terminal.json','owner.json']:
  files['original-producer/'+name]=SC/name
 files['producer/worker.py']=C/'worker.py';files['producer/request.json']=C/'request.json';expanded=sum(p.stat().st_size for p in files.values());assert expanded<2*1024**3;write(O/'source-inventory.json',dict(files=records,expanded_bytes=expanded,full_soma_trials=283,LT_trials=283,manual_visual_QA_pending=True));files['source-inventory.json']=O/'source-inventory.json';guard();body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc)
 for name,r in records.items():assert file_record(files[name])==r
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(source_catalogue)==sr and not errors;receipt=dict(kind='timelearner_Classic_Ns_Win8_all33_temporal_report',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=sr,source_gallery_terminal=file_record(SC/'terminal.json'),cadence_conditions=32,new_foil_conditions=1,Soma_trials=283,LT_trials=283,renderer_batches=[256,27],manual_visual_QA_pending=True,independent_report_restore_pending=True,shared_uncompressed_viewer_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');p.write_bytes(raw);previous=None
 for attempt in range(6):
  try:
   record=file_record(p);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==previous:break
   previous=record
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_report_catalogue_not_settled')
 write(C/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,local_gallery=str(S/'index.html'),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=repr(e),type=type(e).__name__,traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));traceback.print_exc();raise
finally:stop.set()
'''
j='ClassicNsGen-Win8-all33-Soma-LT-report-publication-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,13));(D/'worker.py').write_text(w,'utf8');old=json.loads((T/'classic-nsgen-all33-Soma-LT-gallery-win8-20261130-r2-controls/request.json').read_bytes());q={k:v for k,v in old.items()if k in ['base','actor','actor_commit','archive_marker_sha256','catalogue_relative','catalogue_sha256']};q.update(job_id=j,source_gallery=old['job_id'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'))
