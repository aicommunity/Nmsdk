from pathlib import Path
import sys,os,ast,json,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
inputs=json.loads((T/'tl-Ns48-reader-inputs-20261202.json').read_bytes());job='Jump12-ClassicNs-pair48-independent-reader-20261202';D=T/(job+'-controls');D.mkdir()
worker='''from pathlib import Path
import sys,os,json,time,traceback,shutil,hashlib,gc,threading,signal,subprocess
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,validate_job
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing

def require(v,why):
 if not v:raise ValueError(why)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
require(C==B/'requests'/q['job_id']and not O.exists(),'Ns48_owned_fresh_output');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;finished=threading.Event();watcher=None;started=time.monotonic();errors=[]
def guard():
 require(not errors,'Ns48_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<q['maximum_wall_seconds'],'Ns48_cancel_or_wall');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'Ns48_disk_or_output');pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not finished.wait(5):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));write(O/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));os.kill(os.getpid(),signal.SIGTERM);return
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Ns48_worker_changed')
 require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes'],'Ns48_initial_disk')
 available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
 require(available>=q['memory_bytes']+3*1024**3,'Ns48_initial_memory')
 paths=[dict(path=str(p),access=a)for p,a in [(O,'write'),(C,'read'),(A,'read')]+[(Path(q[k]['path']).parent,'read')for k in ['catalogue','bundle','primary']]]
 lease=pool.reserve(q['job_id'],coalesce_resource_requests(paths),demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200);write(O/'reservation.json',lease);before=_source_snapshot(A,q['actor_commit']);watcher=threading.Thread(target=watch,daemon=True);watcher.start()
 for k in ['catalogue','bundle','primary']:require(file_record(Path(q[k]['path']))==q[k],'Ns48_source_file_changed:'+k)
 catalog=load(q['catalogue']['path']);require(catalog['kind']=='timelearner_Classic_Ns_two_capacitance_48_primary'and catalog['schema_version']==1 and catalog['members']==1454 and catalog['complete_observations']==48 and catalog['expanded_bytes']==1385065212,'Ns48_catalogue_scope')
 for k in ['bundle','primary']:require(catalog[k]['sha256']==q[k]['sha256']and catalog[k]['bytes']==q[k]['size'],'Ns48_catalogue_object_changed')
 p=O/'inputs';p.mkdir();shutil.copyfile(q['bundle']['path'],p/'bundle.json');shutil.copyfile(q['primary']['path'],p/'primary.tar.xz')
 receipt=restore_native_bundle(p/'bundle.json',O/'restored',compatibility=RETAIN_ALIASES);write(O/'restoration.json',receipt);require(receipt['archive_members_verified']==receipt['retained_regular_files']==1454 and not receipt['omitted_redundant_aliases'],'Ns48_incomplete_restoration')
 bundle=load(p/'bundle.json');require(len(bundle['members'])==1454 and sum(v['bytes']for v in bundle['members'].values())==1385065212,'Ns48_full_inventory_scope')
 rows=[];figures=[];thresholds={}
 for case in catalog['cases']:
  require(case['profile_id']in ['asymrm_c1nf','tau_h0_cquarter']and case['source_training_outcome']=='budget_exhausted'and len(case['phases'])==3,'Ns48_declared_profile_changed')
  for phase in case['phases']:
   native=O/'restored'/phase['native_member_prefix'];job=load(native/'job.json');model=job['source_model_data'];validate_job('physical-model-evaluate',job,(model,));audit=audit_execution('physical-model-evaluate',native,job,(model,));metrics=audit['metrics'];spec,observations=load_physical_model_data_evaluation(native/'evaluation.json')
   require(audit['frozen_model_verified']and len(observations)==8 and metrics['model_revision']==phase['model_revision']and metrics['effective_threshold']==phase['threshold'],'Ns48_model_threshold_or_trial_set_changed')
   counts={k:metrics['pooled_counts'][k]for k in ['TP','FP','FN','TN']};require(counts=={k:phase['counts'][k]for k in counts},'Ns48_derived_counts_differ')
   manifest=native.parent/'run-manifest.json';require(file_record(manifest)['sha256']==phase['manifest']['sha256']and file_record(manifest)['size']==phase['manifest']['size'],'Ns48_retained_manifest_changed')
   timing=summarize_trial_timing(spec,observations,metrics);row=dict(profile_id=case['profile_id'],phase=phase['phase'],counts=counts,model_revision=phase['model_revision'],threshold=phase['threshold'],timing=timing,source_training_outcome=case['source_training_outcome'],original_manifest=phase['manifest'],native_prefix=phase['native_member_prefix'],observations=8,original_runtime_not_reattested=True,new_Native_calls=0);rows.append(row);write(O/(case['profile_id']+'-'+phase['phase']+'-analysis.json'),row)
   if phase['phase']=='frozen-test':
    from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import physical_trial_title
    byid={r['trial_id']:r['classification']for r in metrics['trials']};case_id='classic-ns-'+case['profile_id'];thresholds[case_id]=phase['threshold'];prefix='Classic · Ns · C='+('1 нФ'if case['profile_id']=='asymrm_c1nf'else'0,25 нФ')
    for i,obs in enumerate(observations):
     f=native/('trial-'+str(i)+'.json');card=file_record(f);figures.append(dict(id=case_id+'-'+str(i),case_id=case_id,title=prefix+'\\n'+physical_trial_title(obs),trial_id=obs['trial_id'],sample_id=obs['sample_id'],model_revision=phase['model_revision'],reset_policy=obs['reset_policy'],response=byid[obs['trial_id']],primary=catalog['primary'],observation=dict(path=f.relative_to(O).as_posix(),bytes=card['size'],sha256=card['sha256']),archived_member=f.relative_to(O/'restored').as_posix()))
   del model,job,audit,metrics,spec,observations;gc.collect();guard()
 require(len(rows)==6 and sum(r['observations']for r in rows)==48 and len(figures)==16,'Ns48_incomplete_six_phases')
 write(O/'analysis-completed.json',dict(execution='completed',validity='valid_data_analysis',cases=rows,complete_observations=48,new_Native_calls=0,new_Train=False,new_threshold_selection=False,original_runtime_not_reattested=True,scientific_verdict=None))
 write(O/'figure-sources.json',dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=figures));write(O/'decision-thresholds.json',thresholds)
 os.environ['MPLCONFIGDIR']=str(O/'mpl-config');os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
 charts={}
 try:
  from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
  for source in ['soma','lt_potential']:
   output=O/('figures-'+source);v=render(O/'figure-sources.json',output,channel_source=source,decision_thresholds=thresholds if source=='lt_potential'else None);charts[source]=dict(figures=len(v['figures']),manifest=file_record(output/'manifest.json'),visually_reviewed=False);guard()
 except BaseException as e:
  write(O/'figures-failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),primary_audit_already_completed=True,new_Native_retry=False))
 require(_source_snapshot(A,q['actor_commit'])==before,'Ns48_actor_changed')
 for name,expected in bundle['members'].items():
  r=file_record(O/'restored'/name);require(r['sha256']==expected['sha256']and r['size']==expected['bytes'],'Ns48_restored_member_changed:'+name)
 for k in ['catalogue','bundle','primary']:require(file_record(Path(q[k]['path']))==q[k],'Ns48_final_source_changed:'+k)
 write(O/'Python-final-mapping.json',loaded_process_files(os.getpid(),Path(sys.executable)));guard()
 write(O/'terminal.json',dict(execution='completed',validity='valid_data_analysis',source_catalogue=q['catalogue'],source_bundle=q['bundle'],source_primary=q['primary'],members_verified=1454,complete_observations=48,restoration=file_record(O/'restoration.json'),analysis=file_record(O/'analysis-completed.json'),figures=charts,all_requested_figures_built=len(charts)==2,all_figures_visually_reviewed=False,external_report_cache_publication_pending=True,source_files_unchanged=True,original_runtime_not_reattested=True,new_Native_calls=0,new_Train=False,new_threshold_selection=False,whole_plan_matrix_accepted=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_retry=False));raise
finally:
 finished.set()
 if watcher is not None:watcher.join(timeout=10)
 if lease is not None:pool.release(lease['token'],note='Independent archived DATA reader closed; no Native or external child process started; retain outputs')
'''
# Convert literal newlines inside generated string parameters before AST validation.
worker=worker.replace("newline='\\n'","newline='\\n'")
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_Classic_Ns_archived_pair48_independent_reader',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor='/home/user/Nmsdk-experiments/operators/runtime-transition-policy-adadefa6c125-20261202',actor_commit='adadefa6c12528aa49e271435c392a5db3d4ede6',memory_bytes=6*1024**3,maximum_output_bytes=4*1024**3,maximum_wall_seconds=10800,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),**{k:inputs[k]for k in ['catalogue','bundle','primary']},new_Native_calls=0,new_Train=False,source_corpus_complete_observations=48,figure_scope='all16 frozen Test observations; Soma compartments and actual LT decision signal; baseline and confirmation also independently rescored')
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');v=dict(request=q,launch=control_dispatch('12',q['base'],job,D,memory=q['memory_bytes'],wall=11400));(T/'tl-ClassicNs48-reader-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v,ensure_ascii=False))
