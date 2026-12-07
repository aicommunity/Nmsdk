from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');hidden=importlib.util.module_from_spec(spec);spec.loader.exec_module(hidden)
j='win8-report-cache-timing-proof-archive-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=r'''from pathlib import Path
import os,sys,json,subprocess,hashlib,ctypes,msvcrt,shutil,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
host_lock=None
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists();api,k=_kernel();gate=B/'controls'/q['gate'];cache=B/'controls'/q['cache_job'];assert load(gate/'terminal.json')['testsRun']==20 and load(cache/'terminal.json')['execution']=='completed'and not live(api,k,load(gate/'owner.json'))and not live(api,k,load(cache/'owner.json'));assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']and shutil.disk_usage(B).free>=32*1024**3+128*1024**2 and shutil.disk_usage(arc).free>=8*1024**3+64*1024**2
 whole=api.create_job(None,'Local\\TimeLearner-report-proof-archive');api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8|0x2000;limits.basic.processes=64;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())),C);host_lock=(B/'locks/worker.lock').open('a+b');host_lock.seek(0);msvcrt.locking(host_lock.fileno(),msvcrt.LK_NBLCK,1);O.mkdir(parents=True);before=_source_snapshot(A,q['actor_commit']);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for name in ['worker.py','request.json','test-runner.py','launch.json','terminal.json']:
  if(gate/name).is_file():files['gate-controls/'+name]=gate/name
 for name in ['worker.py','request.json','launch.json','terminal.json']:files['cache-controls/'+name]=cache/name
 M=B/'readbacks'/q['gate'];files['gate/test-report.json']=M/'test-report.json'
 for folder in ['two-targets-fixture','two-targets-figures']:
  for p in (M/folder).rglob('*'):
   if p.is_file():files[folder+'/'+p.relative_to(M/folder).as_posix()]=p
 for name,root in [('gate',gate),('cache',cache)]:
  packet=O/(name+'-controls.bundle');subprocess.run(['git','-c','safe.directory='+str(root),'-C',str(root),'bundle','create',str(packet),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120);files['control-Git/'+packet.name]=packet
 terminal=load(cache/'terminal.json')
 for item in terminal['reports']:
  record=item['new_cache'];path=Path(record['path']);assert file_record(path)==record;files['cache-descriptors/'+item['report']+'.json']=path
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert _source_snapshot(A,q['actor_commit'])==before;receipt=dict(kind='timelearner_report_cache_and_target_timing_verified_proof',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_root_commit=q['actor_commit'],testsRun=20,skipped=0,errors=0,failures=0,two_actual_target_figures=True,new_cache_reports=terminal['reports'],new_native_model_calls=0,scientific_verdict=None);catalogue=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(C/'terminal.json',dict(execution='completed',catalogue=catalogue,receipt=receipt),C)
except BaseException as e:write(C/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),Native_calls=0),C);raise
finally:
 if host_lock:
  try:host_lock.seek(0);msvcrt.locking(host_lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:host_lock.close()
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,base='D:/Projects/TimeLearnerWorker',actor='D:/Projects/TimeLearnerWorker/source-report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',archive='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',gate='win8-report-cache-and-target-timing-gate-20261201',cache_job='win8-link-complete-88-and-con24-caches-20261201',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(json.dumps(hidden.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'),indent=2))
