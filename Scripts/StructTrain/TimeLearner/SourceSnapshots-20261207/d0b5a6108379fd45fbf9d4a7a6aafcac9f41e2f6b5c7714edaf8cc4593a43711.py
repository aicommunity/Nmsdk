from pathlib import Path
from copy import deepcopy
import ctypes,datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,SDK,arc=map(Path,[q[k]for k in ['base','actor','sdk','archive']]);O=B/'jobs'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.native_characterization import prepare_job as prepare_probe
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_evidence import require

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def progress(**fields):
 p=C/'progress.pending';write(p,dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),**fields));os.replace(p,C/'progress.json')
stop=threading.Event();errors=[];started=time.monotonic();last=[0.];results=[];current=[None]
def guard(state=None):
 require(not errors,'profile_matrix_watchdog_failed:'+repr(errors))
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic();require(time.monotonic()-started<q['whole_wall_seconds'],'profile_matrix_whole_wall_budget');require(not(C/'cancel.request').exists(),'profile_matrix_cancel_requested');require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'profile_matrix_disk_floor');require(live_output_bytes(O)<=q['maximum_output_bytes'],'profile_matrix_output_budget')
 if current[0]is not None:require(live_output_bytes(current[0])<=q['per_case_output_bytes'],'profile_matrix_case_output_budget')
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(C/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return

try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'profile_matrix_worker_or_output_changed');api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearner-BranchNs-storage-pair-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8|0x2000;limits.basic.processes=128;limits.job_memory=11*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'profile_matrix_disk_admission');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'profile_matrix_archive_marker');before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rr=file_record(runtime);require(rr['sha256']==q['runtime_sha256'],'profile_matrix_runtime_changed');rt=load(runtime);require(source_closure(SDK)==rt['source_closure'],'profile_matrix_SDK_changed');old_fingerprint=rt['runtime_fingerprint'];backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py');require((backend['sha256'],backend['size'])==(rt['windows_backend']['sha256'],rt['windows_backend']['size']),'profile_matrix_backend_changed');rt['windows_backend']=backend;rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity']);require(rt['runtime_fingerprint']==old_fingerprint,'profile_matrix_runtime_identity_changed');verify_runtime(rt)
 original=load(C/'original-job.json');declaration=load(C/'declaration.json');profiles={r['id']:r for r in declaration['profiles']};jobs={};cat=arc/q['profile_catalogue']['relative_path'];require(file_record(cat)['sha256']==q['profile_catalogue']['sha256'],'profile_matrix_profile_catalogue_changed');catalogue=load(cat);members=load(resolve(catalogue['bundle'],arc))['members'];resolve(catalogue['primary'],arc)
 for item in q['cases']:
  role=item['profile_id'];case=next(c for c in declaration['cases']if c['profile_id']==role and c['topology']=='Branch');job=load(C/(role+'-job.json'));expected=deepcopy(original);expected['owner_class']='NNeuronTimeLearnerBranch';expected['configuration']['model']=deepcopy(case['native_model_spec']);expected['configuration']['model']['normalization']='N0';expected['configuration']['base_schema_version']=2;expected['configuration']['search']['n0_candidate_repeats']=2;expected['implementation_id']=q['implementation_id'];expected['configuration']['run_id']=q['job_id']+'/'+role;expected['configuration']['protocol_revision']=q['protocol_revision'];expected['profile_archives']=[load(C/(role+'-profile.json'))]
  for i,bound in enumerate(expected['configuration']['search']['bounds']):bound.update(minimum_resistance=86e6,maximum_resistance=86e6,maximum_synapses=(128 if i<3 else 1))
  expected['sha256']=digest({key:value for key,value in expected.items()if key!='sha256'});require(job==expected,'profile_matrix_undeclared_job_edit');validate_job('train',job);rec=file_record(C/(role+'-profile.json'));archived=members['fixture/profiles/'+profiles[role]['recipe']['name']+'.json'];require((rec['sha256'],rec['size'])==(archived['sha256'],archived['bytes']),'profile_matrix_storage_export_changed');require(job['optional_modes']['sync_capacitance_trim']==0 and job['configuration']['model']['normalization']=='N0','profile_matrix_factor_changed');jobs[role]=job
 left,right=[deepcopy(profiles[r['profile_id']]['recipe'])for r in q['cases']]
 for recipe in [left,right]:recipe.pop('name')
 for channel in ['excChannel','inhChannel']:require(left['body'][channel].pop('capacity')==1e-9 and right['body'][channel].pop('capacity')==2.5e-10,'profile_matrix_capacity_changed')
 require(left==right,'profile_matrix_noncapacity_physics_changed');O.mkdir();write(O/'native-runtime.json',rt);write(O/'runtime-rebinding.json',dict(original=rr,new_runtime=file_record(O/'native-runtime.json'),unchanged_runtime_fingerprint=old_fingerprint,backend_bytes_unchanged=True,only_backend_path_rebound=True));write(O/'experiment-declaration.json',dict(kind='timelearner_matched_storage_C_profile_cold_training',topology='Branch',normalization='Ns/native N0',same_candidate_measurements=2,C_trim=False,M=4,frequency_hz=2000,new_fresh_Train_references=True,characterization_observations_not_imported=True,full_primary_audit_pending=True,classification_not_performed=True,scientific_verdict=None));thread=threading.Thread(target=watch,daemon=True);thread.start()
 with _environment({key:rt['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
  write(O/'cli.json',inspect_native_cli(rt,['preflight','train','probe'],evidence_output=O))
  for item in q['cases']:
   role=item['profile_id'];job=jobs[role];case=O/role;case.mkdir();current[0]=case;pre=case/'preflight';pre.mkdir();progress(profile_id=role,phase='native-preflight',completed_cases=len(results));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-preflight',str(C/(role+'-job.json')),'--timelearner-output',str(pre/'native')],Path(rt['executable']['path']).parent,pre/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=900,lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(pre/'process-result.json',r);require(r['execution']=='completed'and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured','profile_matrix_preflight_failed');audit=audit_execution('preflight',pre/'native',job);write(pre/'audit.json',audit);initial=load(pre/'native/initial-state.json');require(initial['training_started']is False and initial['dynamics_checkpoint']is False and initial['configuration_sha256']==digest(job['configuration']),'profile_matrix_not_cold');require(len(initial['parameters'])==4 and all(p['length']==1 and p['resistance']==86e6 and p['synapses']==1 for p in initial['parameters']),'profile_matrix_initial_parameters_changed');nodes=initial['identity']['model']['nodes'];require(not any(n['path']=='$.LTMembrane'or'.LTMembrane.'in n['path']for n in nodes)and all(n['frequency_hz']=='2000'for n in nodes),'profile_matrix_LT_or_frequency_changed');write(case/'cold-start-accepted.json',dict(actual_initial=file_record(pre/'native/initial-state.json'),native_effective_graph_verified=True,training_started=False,reference_observations_imported=False,scientific_verdict=None));del initial,r,audit;gc.collect()
   readiness=[]
   for i in range(4):
    dest=case/('reference-readiness-'+str(i));dest.mkdir();probe=prepare_probe(job,i,q['job_id']+'/'+role+'/readiness/'+str(i),maximum_wall_seconds=180);write(dest/'job.json',probe);progress(profile_id=role,phase='native-assigned-reference-readiness',input_index=i,completed_cases=len(results));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-probe',str(dest/'job.json'),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',memory_bytes=4*1024**3,maximum_processes=64,maximum_wall_seconds=300,lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(dest/'process-result.json',r);require(r['execution']=='completed'and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured','profile_matrix_probe_execution_failed');a=audit_execution('probe',dest/'native',probe);write(dest/'audit.json',a);readiness.append(a['observation_complete']and a['observation_valid']);del a,probe,r;gc.collect();guard()
   if not all(readiness):
    row=dict(profile_id=role,execution='not_started',training_outcome=None,validity='invalid_assigned_reference_readiness',readiness=readiness,new_Train=False,scientific_verdict=None);results.append(row);write(case/'terminal.json',row);continue
   dest=case/'train';dest.mkdir();progress(profile_id=role,phase='native-cold-train',completed_cases=len(results));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(C/(role+'-job.json')),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=q['per_case_native_wall_seconds'],lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(dest/'process-result.json',r);require(r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured','profile_matrix_Train_group_or_capture_failed');p=dest/'native/execution.json';ex=load(p)if p.is_file()else None
   if ex is not None:require(ex['sha256']==digest({key:value for key,value in ex.items()if key!='sha256'})and ex['job_sha256']==job['sha256'],'profile_matrix_execution_binding_changed')
   row=dict(profile_id=role,execution=r['execution'],training_outcome=ex.get('training_outcome')if ex else None,execution_record=file_record(p)if ex else None,completed_boundary=ex.get('completed_boundary')if ex else None,new_Train=True,full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(row);write(case/'terminal.json',row);del r,ex;gc.collect();guard()
 require(_source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr and source_closure(SDK)==rt['source_closure']and not errors,'profile_matrix_source_or_runtime_changed');write(C/'terminal.json',dict(execution='completed',cases=results,same_runtime_used=True,new_cold_Train_attempts=sum(r['new_Train']for r in results),full_primary_audit_pending=True,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(C/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,completed_cases=results,no_automatic_Native_retry=True));raise
finally:stop.set()
