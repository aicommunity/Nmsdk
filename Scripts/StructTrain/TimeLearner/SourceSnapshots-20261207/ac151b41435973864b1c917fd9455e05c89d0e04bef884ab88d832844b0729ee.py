from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic20k-primary-archive-20261130';A=B/'source-large-observation-calibration-20261130';sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot

def load(p):return json.loads(Path(p).read_bytes())
def write(p,d):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(d,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
try:
 q=load(C/'request.json');assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerArchive-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'whole-controller-limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,'5b9d6405bd10276372cd9dabb48be0ba950c0de0');science=B/'controls/classic20k-calibration-resume-20261130';assert not live(api,k,load(science/'owner.json'));terminal=load(science/'controller-terminal.json');assert terminal['execution']=='completed'
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 O=B/'jobs/classic20k-primary-archive-20261130';assert not O.exists()and shutil.disk_usage(B).free>=36*1024**3;O.mkdir();files={}
 def tree(prefix,root):
  root=Path(root).resolve(strict=True)
  for p in root.rglob('*'):
   rel=p.relative_to(root)
   if '.git'in rel.parts:continue
   if p.is_file():assert not p.is_symlink()and not p.is_junction();files[prefix+'/'+rel.as_posix()]=p
 matrix=B/'jobs/Win8-Cold-frequency-envelope-v2-fr1621';train=matrix/'Classic-Rs-20000Hz';assert not live(api,k,load(matrix/'owner.json'));owner=load(train/'process/owned-process.json');assert not live(api,k,owner)and _group_closed(api,k,owner)
 roots={'train':train,'baseline':B/'jobs/win8-classic20k-reuse-preparation-fr1698-baseline','confirmation':B/'jobs/classic20k-confirmation-resume-20261130','frozen-test':B/'jobs/classic20k-frozen-test-resume-20261130','preparation':B/'jobs/win8-classic20k-reuse-preparation-fr1698-preparation','declaration':science,'declaration-archive':C}
 for prefix,root in roots.items():tree(prefix,root)
 runtime_path=matrix/'runtime.json';r=load(runtime_path);verify_runtime(r);SDK=Path(r['windows_source_root']);assert source_closure(SDK)==r['source_closure'];tree('SDK-source',SDK);tree('analysis-source',A);tree('native-runtime',Path(r['executable']['path']).parent);files['runtime-manifest.json']=runtime_path
 for role in ['compiler','app_ini']:rec=r[role];assert file_record(Path(rec['path']))==rec;files['build-provenance/'+role+'-'+Path(rec['path']).name]=Path(rec['path'])
 for phase in ['train','baseline','confirmation','frozen-test']:
  root=roots[phase];p=root/'process/owned-process.json';owner=load(p);assert not live(api,k,owner)and _group_closed(api,k,owner)
  for rec in load(root/'process/loaded-files.json'):
   p=Path(rec['path']);assert file_record(p)==rec;files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
  controls=(B/'controls'/root.name)
  if controls.is_dir():tree('stage-controls/'+phase,controls)
 for name in ['owner.json','terminal.json','preflight-accepted.json','native-gates-accepted.json','source-before.json','source-after.json']:files['matrix-declaration/'+name]=matrix/name
 files['matrix-declaration/Classic-Rs-20000Hz-closed.json']=matrix/'Classic-Rs-20000Hz-closed.json';tree('frozen-controls',matrix/'frozen-controls')
 # Keep private control Git objects without retaining arbitrary .git caches.
 import subprocess
 for prefix,root in [('resume',science),('source',B/'controls/win8-classic20k-reuse-preparation-fr1698'),('matrix',B/'controls/Win8-Cold-frequency-envelope-v2-fr1621'),('archive',C)]:
  target=O/(prefix+'-controls.bundle');z=subprocess.run(['git','-C',str(root),'bundle','create',str(target),'HEAD'],capture_output=True,timeout=60);assert z.returncode==0,z.stderr.decode(errors='replace');files['control-Git/'+target.name]=target
 total=sum(p.stat().st_size for p in files.values());assert total<4*1024**3,'expanded_primary_budget';write(O/'input-inventory.json',dict(files=len(files),expanded_bytes=total,new_model_calls=0,source_training_outcome='budget_exhausted',complete_Test=True))
 result=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert result['expanded_bytes']==total;primary=store(O/'bundle/primary.tar.xz',archive);bundle=store(O/'bundle/bundle.json',archive);assert resolve(primary,archive).is_file()and resolve(bundle,archive).is_file();assert _source_snapshot(A,'5b9d6405bd10276372cd9dabb48be0ba950c0de0')==before
 frozen=load(roots['frozen-test']/'terminal.json');receipt=dict(kind='timelearner_actual_Classic20k_frozen_Test_primary',schema_version=1,primary=primary,bundle=bundle,members=len(files),expanded_bytes=total,counts=frozen['counts'],model_revision=frozen['model_revision'],threshold=frozen['threshold'],source_Train_outcome='budget_exhausted',protocol='historical_same_matrix',independent_holdout=False,source_and_actual_loaded_runtime_retained=True,new_Train=False,new_baseline=False,new_model_calls=0,archive_compression_applied=True,independent_restore_and_data_audit_pending=True,scientific_verdict=None)
 write(O/'receipt.json',receipt);friendly=archive/'experiments/2026-11-30/Win8-ClassicRs-20kHz-actual-frozen-Test-20261130.json';friendly.parent.mkdir(exist_ok=True);write(friendly,receipt);assert load(friendly)==receipt;write(C/'terminal.json',dict(execution='completed',receipt=receipt,friendly=str(friendly),friendly_record=file_record(friendly),source_unchanged=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_model_calls=0,no_model_retry=True));traceback.print_exc();raise
