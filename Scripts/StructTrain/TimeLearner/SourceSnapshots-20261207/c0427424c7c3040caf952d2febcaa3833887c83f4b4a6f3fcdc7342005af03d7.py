from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid,msvcrt,gc
sys.dont_write_bytecode=True
B=Path('D:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());SDK=Path(q['sdk']);A=Path(q['actor']);HEAD=q['actor_commit'];sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def settled_catalogue_record(p,receipt):
 expected=(json.dumps(receipt,indent=2,allow_nan=False)+'\n').encode('utf8');previous=None
 for attempt in range(6):
  try:
   current=file_record(p);assert current['size']==len(expected)and current['sha256']==hashlib.sha256(expected).hexdigest()
   if current==previous:return current
   previous=current
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 raise RuntimeError('owned_catalogue_did_not_settle')

host_lock=None
try:
 q=load(C/'request.json');assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerArchive-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=32;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'whole-controller-limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,HEAD);science=B/'controls'/q['source_science_job'];assert not live(api,k,load(science/'owner.json'));assert load(science/'controller-terminal.json')['execution']=='completed'
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';assert shutil.disk_usage(B).free>=32*1024**3
 host_lock=(B/'locks/worker.lock').open('a+b');host_lock.seek(0)
 if(B/'locks/worker.lock').stat().st_size==0:host_lock.write(b'0');host_lock.flush();host_lock.seek(0)
 msvcrt.locking(host_lock.fileno(),msvcrt.LK_NBLCK,1)
 O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();files={}
 def tree(prefix,root):
  root=Path(root).resolve(strict=True)
  for p in root.rglob('*'):
   rel=p.relative_to(root)
   if '.git'in rel.parts:continue
   if p.is_file():assert not p.is_symlink()and not p.is_junction();files[prefix+'/'+rel.as_posix()]=p
 roots={phase:B/'jobs'/(q['source_science_job']+'-'+phase)for phase in ['conversion','baseline','threshold','confirmation','frozen-test']}
 for phase,root in roots.items():
  tree(phase,root);tree('stage-controls/'+phase,B/'controls'/root.name)
  owner_path=root/'process/owned-process.json';owner=load(owner_path);assert not live(api,k,owner)and _group_closed(api,k,owner)
  for rec in load(root/'process/loaded-files.json'):
   p=Path(rec['path']);assert file_record(p)==rec;files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 source_admission=load(science/'source-admission.json');files['DATA-source/actual-solo-DATA.json']=Path(source_admission['actual_DATA']['path']);prep=B/'jobs'/(q['source_science_job']+'-preparation');tree('source-preparation',prep);tree('declaration',science);tree('archive-declaration',C)
 dependency=archive/q['source_Train_primary_catalogue']['relative_path'];dr=file_record(dependency);assert dr['sha256']==q['source_Train_primary_catalogue']['sha256'];dc=load(dependency);resolve(dc['bundle'],archive);resolve(dc['primary'],archive);assert source_admission['original_primary_catalogue']['sha256']==dr['sha256']and source_admission['original_full_primary_audit_passed'];write(O/'source-dependency.json',dict(catalogue=dr,receipt=dc,SDK_sources_included=dc['SDK_included'],source_Train_outcome=q['source_Train_outcome']))
 model=load(roots['frozen-test']/'native/job.json')['source_model_data'];other=load(roots['confirmation']/'native/job.json')['source_model_data'];assert model==other;pairs=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   proof=compare(load(roots['confirmation']/'native'/('trial-'+str(i)+'.json')),load(roots['frozen-test']/'native'/('trial-'+str(i)+'.json')));assert proof['response_preserved'];pairs.append(dict(trial=i,result=proof))
 write(O/'confirmation-Test-pairs.json',dict(pairs=pairs,all_8_responses_preserved=True));write(O/'actual-model-parameters.json',dict(parameters=model['parameters'],model_revision=model['model_revision'],original_training_outcome=q['source_Train_outcome'],completed_boundary=False));del model,other;gc.collect()
 for name in ['source-dependency.json','confirmation-Test-pairs.json','actual-model-parameters.json']:files['audit/'+name]=O/name

 runtime_path=science/'native-runtime.json';runtime=load(runtime_path);verify_runtime(runtime);assert source_closure(SDK)==runtime['source_closure'];tree('analysis-source',A);files['runtime-manifest.json']=runtime_path
 for role in ['compiler','app_ini']:
  rec=runtime[role];actual=file_record(Path(rec['path']));assert all(actual[key]==rec[key]for key in ('sha256','size'));files['build-provenance/'+role+'-'+Path(rec['path']).name]=Path(rec['path'])
 files['source-Train-origin-closure.json']=C/'source-Train-origin-closure.json'
 for prefix,root in [('science',science),('archive',C)]:
  target=O/(prefix+'-controls.bundle');z=subprocess.run(['git','-c','safe.directory='+str(root),'-C',str(root),'bundle','create',str(target),'HEAD'],capture_output=True,timeout=60);assert z.returncode==0,z.stderr.decode(errors='replace');files['control-Git/'+target.name]=target
 expanded=sum(p.stat().st_size for p in files.values());assert expanded<6*1024**3
 write(O/'inventory.json',dict(members=len(files),expanded_bytes=expanded,new_native_model_calls=0,source_Train_full_primary_pending=True))
 bundle_data=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert bundle_data['expanded_bytes']==expanded;primary=store(O/'bundle/primary.tar.xz',archive);bundle=store(O/'bundle/bundle.json',archive);assert resolve(primary,archive).is_file()and resolve(bundle,archive).is_file();assert _source_snapshot(A,HEAD)==before
 final=load(roots['frozen-test']/'terminal.json');assert final['complete_observations']==8 and final['frozen_model_verified']and final['native_execution_verified'];assert all(final['counts'][key]==n for key,n in q['expected_frozen_counts'].items())
 receipt=dict(kind=q['receipt_kind'],schema_version=1,bundle=bundle,primary=primary,members=len(files),expanded_bytes=expanded,counts=final['counts'],model_revision=final['model_revision'],threshold=final['threshold'],source_Train_outcome=q['source_Train_outcome'],source_actual_model_epoch=q['source_actual_model_epoch'],evaluation_role='diagnostic_stopped_Train',protocol='historical_same_matrix',independent_holdout=False,actual_recognition_and_evaluation_runtime_retained=True,full_original_Train_primary_archival_pending=False,SDK_sources_retained_in_source_Train_dependency=True,confirmation_Test_8_pairs_preserved=True,source_Train_primary_catalogue=q['source_Train_primary_catalogue'],original_Train_source_retained=True,new_Train=False,new_native_model_calls=0,archive_compression_applied=True,independent_restore_and_data_audit_pending=True,scientific_verdict=None)
 friendly=archive/'experiments/2026-12-01'/q['catalogue_name'];write(friendly,receipt);assert load(friendly)==receipt;write(C/'terminal.json',dict(execution='completed',receipt=receipt,friendly_record=settled_catalogue_record(friendly,receipt),source_unchanged=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 V=Path(q['data']);assert load(V/'data.root.json')['storage_id']==q['data_storage_id'];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');import matplotlib;matplotlib.use('Agg');plans=[];br=file_record(O/'bundle/bundle.json');catrec=file_record(friendly)
 for phase in ['baseline','confirmation','frozen-test']:
  plans.append(dict(id=phase,scale_group='c-on-'+('high-threshold'if phase=='baseline'else'calibrated'),title_mode='pattern',context_title='Classic · Rs · разрешена настройка ёмкости · '+('высокий порог'if phase=='baseline'else'подтверждение порога'if phase=='confirmation'else'фиксированная проверка'),native_directory=str((roots[phase]/'native').resolve(strict=True)),bundle=br,primary=primary,primary_member_prefix=phase+'/native',source_catalog=dict(relative_path='experiments/2026-12-01/'+q['catalogue_name'],bytes=catrec['size'],sha256=catrec['sha256'])))
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=plans));prepared=prepare(O/'gallery-plan.json',O/'prepared');assert prepared['observations']==24;figures=render(O/'prepared/sources.json',O/'figures');assert len(figures['figures'])==24;cache=V/'cache/timelearner'/q['job_id'];assert not cache.exists();cache.mkdir(parents=True);inventory={}
 for p in (O/'figures').rglob('*'):
  if p.is_file():
   name=p.relative_to(O/'figures').as_posix();r=file_record(p);target=cache/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target);inventory[name]=dict(bytes=r['size'],sha256=r['sha256'])
 assert sum(r['bytes']for r in inventory.values())<=q['maximum_cache_bytes']
 for _ in range(2):
  for name,r in inventory.items():
   current=file_record(cache/name);assert current['size']==r['bytes']and current['sha256']==r['sha256']
  time.sleep(2)
 assert _source_snapshot(A,HEAD)==before and source_closure(SDK)==runtime['source_closure']and shutil.disk_usage(B).free>=32*1024**3 and live_output_bytes(O)<=1024**3;cache_record=write_json_record(cache/'cache.json',dict(kind='timelearner_Classic_Rs_COn_24_soma_response_cache',schema_version=1,source_catalogue=catrec,Soma_trials=24,cache_inventory=inventory,cache_read_passes=2,manual_visual_QA_pending=True,source_Train_outcome=q['source_Train_outcome'],working_algorithm_criterion_met=False,new_Train=False),output_root=V)['file'];write(C/'gallery-terminal.json',dict(execution='completed',primary_catalogue=catrec,cache=cache_record,shared_viewer=str(cache/'index.html'),Soma_trials=24,manual_visual_QA_pending=True,new_native_calls=0))
except BaseException as e:
 write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0,no_model_retry=True));traceback.print_exc();raise

finally:
 if host_lock:
  try:host_lock.seek(0);msvcrt.locking(host_lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:host_lock.close()
