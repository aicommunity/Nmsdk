from tl_remote_api_20261130 import *
j='M40-six-Ns-original-Train-primary-Win8-archive-20261130';D=T/(j+'-controls');D.mkdir();origin=json.loads(json.loads((T/'tl-cycle-M40-six-Ns-primary-origin-proof-r2-20261130.json').read_bytes())['stdout']);(D/'source-origin-proof.json').write_text(json.dumps(origin,indent=2)+'\n','utf8')
w=r'''from pathlib import Path,PurePosixPath
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;A=Path('D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130');sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
try:
 q=load(C/'request.json');assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];assert file_record(C/'source-origin-proof.json')['sha256']==q['origin_sha256'];proof=load(C/'source-origin-proof.json');assert len(proof['cases'])==6
 api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerArchive-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'whole-controller-limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,q['actor_commit']);archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';shared=Path('//10.245.1.17/disk4tb/TimeLearnerRefactor');assert shared.is_dir()and shutil.disk_usage(B).free>=32*1024**3;O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();results=[];begun=time.monotonic();dependency=archive/'experiments/2026-11-30/M40-BranchRs-PSI25-complete-Train-primary-20261130.json';dr=file_record(dependency);dc=load(dependency);assert resolve(dc['bundle'],archive).is_file()and resolve(dc['primary'],archive).is_file()
 def guard():assert time.monotonic()-begun<60000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3
 def map_record(record):
  rel=PurePosixPath(record['path']).relative_to(PurePosixPath('/media/user/Data/TimeLearnerRefactor'));p=shared.joinpath(*rel.parts);actual=file_record(p);assert actual['sha256']==record['sha256']and actual['size']==record['size'];return p
 for row in proof['cases']:
  guard();name=row['source_job'];assert all(v['all_processes_closed']for v in row['closed_native_groups'].values());R=O/name;R.mkdir();files={};original_records={n:file_record(map_record(r))for n,r in row['source_files'].items()}
  def tree(prefix,root):
   assert root.is_dir()
   for folder,dirs,names in os.walk(root,followlinks=False):
    dirs[:]=sorted(n for n in dirs if n!='.git');assert all(not(Path(folder)/d).is_symlink()for d in dirs)
    for n in sorted(names):
     if n=='.git':continue
     p=Path(folder)/n;assert p.is_file()and not p.is_symlink();files[prefix+'/'+p.relative_to(root).as_posix()]=p
  tree('primary',shared/'readbacks'/name);tree('controls',shared/'requests'/name);tree('controller',shared/'readbacks'/(name+'-controller'));files['source-origin-proof.json']=C/'source-origin-proof.json';files['archive-producer.py']=C/'worker.py';files['archive-declaration.json']=C/'request.json';expanded=sum(p.stat().st_size for p in files.values());assert expanded<=4*1024**3;write(R/'input-inventory.json',dict(members=len(files),expanded_bytes=expanded,source_origin=row));guard();bundle=create_native_bundle(files,R/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert bundle['expanded_bytes']==expanded and bundle['archive_bytes']<=1024**3;guard();primary=store(R/'bundle/primary.tar.xz',archive);reference=store(R/'bundle/bundle.json',archive);assert resolve(primary,archive).is_file()and resolve(reference,archive).is_file();assert all(file_record(map_record(row['source_files'][n]))==r for n,r in original_records.items());assert file_record(dependency)==dr
  receipt=dict(kind='timelearner_closed_original_matched_Ns_Train_primary',schema_version=1,source_job=name,bundle=reference,primary=primary,members=len(files),expanded_bytes=expanded,source_Train_outcome=row['source_Train_outcome'],source_model_revision=row['model_revision'],original_Train_native_groups_observed_closed_on_origin=proof['UTC'],original_kernel_not_reobserved_from_Windows=True,full_original_Train_primary_and_controls_retained=True,SDK_and_loaded_library_bytes_in_this_bundle=False,declared_shared_runtime_bundle=dict(catalogue=dr,bundle=dc['bundle'],primary=dc['primary'],cross_bundle_runtime_closure_verification_pending=True),original_source_files_verified_before_after=True,new_native_model_calls=0,independent_restore_and_data_audit_pending=True,scientific_verdict=None);write(R/'receipt.json',receipt);friendly=archive/'experiments/2026-11-30'/(name+'-original-Train-primary-20261130.json');write(friendly,receipt);assert load(friendly)==receipt;results.append(dict(receipt=receipt,friendly_record=file_record(friendly)));write(C/(name+'-closed.json'),results[-1])
 assert _source_snapshot(A,q['actor_commit'])==before;write(C/'terminal.json',dict(execution='completed',cases=results,source_unchanged=True,SDK_dependency_verification_pending=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0,no_native_retry=True));raise
'''
ast.parse(w,feature_version=(3,13));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_six_closed_Ns_unique_primary_archive',schema_version=1,job_id=j,actor='D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130',actor_commit='5b9d6405bd10276372cd9dabb48be0ba950c0de0',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),origin_sha256=hashlib.sha256((D/'source-origin-proof.json').read_bytes()).hexdigest(),new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=pack_controls(D,'Archive six closed original Ns Train primary data; reuse declared SDK dependency');p.update(q=q,sha256=p['pack_sha256']);prep=json.loads((T/'timelearner-Win8-full-primary-template-controls-20261130.json').read_bytes())['prepare.py'];print(remote('Win8-six-Ns-original-primary-archive-dispatch','8',prep+'\nprepare('+repr(p)+')\n',py='C:/Python313/python.exe'))
