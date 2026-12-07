from pathlib import Path
import os,sys,json,hashlib,ast,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='m40-inhibition-classicns-both-recognition-20261203-r1';D=T/(job+'-controls');D.mkdir()
worker=r'''from pathlib import Path
import os,sys,json,time,traceback,shutil,subprocess,gc
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,SDK=map(Path,[q[k]for k in('base','actor','source','sdk')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,prepare_threshold,run as native_edit
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.windows_closed_training_recognition import evaluation_condition
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
p=l=None;groups=[];owned=[O];begun=time.monotonic();last=[0.]
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def save(path,v):
 with path.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def git(D,*args):
 r=subprocess.run(['git','-C',str(D),*args],capture_output=True,timeout=120)
 if r.returncode:raise ValueError('inhibition_recognition_git:'+r.stderr.decode('utf8',errors='replace')[-1000:])
 return r.stdout
def guard(_=None):
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic();req(time.monotonic()-begun<q['maximum_wall_seconds']and not(C/'cancel.request').exists(),'inhibition_recognition_cancel_or_whole_wall');req(shutil.disk_usage(B).free>=8*1024**3 and sum(_allocated_output_bytes(x)for x in owned if x.exists())<=q['maximum_output_bytes'],'inhibition_recognition_disk_floor_or_output')
 if l is not None:p.heartbeat(l['token'],ttl_seconds=1200)
def edit(phase,source,threshold=None):
 name=q['job_id']+'-'+phase;CC=B/'requests'/name;I=B/'readbacks'/(name+'-inputs');P=B/'readbacks'/name;owned.extend([CC,I,P]);plan=dict(kind='timelearner_prepared_physical_conversion_plan'if phase=='conversion'else'timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=file_record(source),runtime_manifest=file_record(Path(q['runtime'])),sdk_source=str(SDK),python_source=str(A),controls=str(CC),inputs=str(I),output=str(P),job_id=name)
 if phase=='conversion':plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
 else:plan['threshold']=threshold
 save(O/(phase+'-plan.json'),plan);(prepare_conversion if phase=='conversion'else prepare_threshold)(O/(phase+'-plan.json'));spec=json.loads((CC/'specification.json').read_bytes());spec['disk']=dict(minimum_free_bytes=8*1024**3,maximum_output_bytes=128*1024**2);(CC/'specification.json').write_text(json.dumps(spec,indent=2)+'\n','utf8');(CC/'.gitattributes').write_bytes(b'* -text\n')
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Native identity import or explicit threshold; preserved8GiB data floor and8GiB Native')]:git(CC,*args)
 write(phase+'-controls.json',dict(commit=git(CC,'rev-parse','HEAD').decode().strip(),specification=file_record(CC/'specification.json')));groups.append(P/'process/contained');native_edit(CC,cancel_file=C/'cancel.request');term=json.loads((P/'terminal.json').read_bytes());req(term['physical_roundtrip_verified']and not term['calibration_confirmed']and inspect(P/'process/contained')['all_processes_closed'],'actual_native_import_or_threshold_not_verified');guard();return P/'native/model.json'
def evaluate(phase,M):
 global l
 guard();model=json.loads(M.read_bytes());bound=file_record(M);job=job_for(dict(q=dict(job_id=q['job_id'],patterns=patterns)),phase,model);jp=O/(phase+'-job.json');save(jp,job);condition=evaluation_condition(dict(job_id=q['job_id'],expected_job_sha256=sourcejob['sha256'],native_evaluation_wall_seconds=q['native_wall_seconds']),job,rt);write(phase+'-condition.json',condition)
 l=p.reserve(q['job_id']+'-'+phase,[dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(SDK,'read'),(S,'read'),(M.parent,'read'),(Path(rt['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=q['maximum_output_bytes']));write(phase+'-reservation.json',l);P=O/phase;groups.append(P/'process/contained');write('progress.pending.json',dict(phase=phase,wall_seconds=time.monotonic()-begun));os.replace(O/'progress.pending.json',O/'progress.json')
 result=run_job('physical-model-evaluate',jp,M,Path(q['runtime']),P,q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=guard)
 req(result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified']and len(result['analysis']['metrics']['trials'])==8 and inspect(P/'process/contained')['all_processes_closed']and file_record(M)==bound,'inhibition_recognition_actual_phase_incomplete');item=dict(phase=phase,counts=result['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],effective_threshold=result['analysis']['metrics']['effective_threshold'],complete_observations=8,frozen_model_verified=True,run_manifest=file_record(P/'run-manifest.json'),condition_fingerprint=condition['fingerprint'],scientific_verdict=None);write(phase+'-result.json',item);p.release(l['token'],note='Completed actual inhibition recognition phase; Native group closed');l=None;del model,job,result;gc.collect();return item
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'inhibition_recognition_worker_changed');before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(B).free>=8*1024**3+q['maximum_output_bytes'],'inhibition_whole_party_disk_admission');rt=json.loads(Path(q['runtime']).read_bytes());req(source_closure(SDK)==rt['source_closure'],'inhibition_original_SDK_changed');p=Reservations.open_existing(B/'resource-reservations.sqlite3')
 for n,rec in q['auditor_original_records'].items():
  actual=file_record(C/('auditor-'+n));req(actual['size']==rec['size']and actual['sha256']==rec['sha256'],'original_full_audit_Git_carrier_changed')
 full=json.loads((C/'auditor-full-primary-audit.json').read_bytes());proof=json.loads((C/'auditor-terminal.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());process=json.loads((S/'train/process/result.json').read_bytes());req(full['training_audit']['model_revision']==ex['model_revision']and full['training_outcome']==ex['training_outcome']=='invalid_observation'and proof['full_native_Train_audit_passed']and not ex['completed_boundary'],'original_Train_audit_or_outcome_changed');req(process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'and inspect(S/'train/process/contained')['all_processes_closed'],'source_Train_Native_not_closed')
 sourcejob=json.loads((S/'train-job.json').read_bytes());patterns=json.loads((C/'patterns.json').read_bytes());write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));write('source-proof.json',dict(execution=file_record(S/'train/native/execution.json'),physical_DATA4=q['source_DATA4'],training_outcome=ex['training_outcome'],completed_boundary=False,source_controller_JSON_failure_retained=True,full_audit_original_records=q['auditor_original_records'],original_Native_group_closed=True,new_Train=False))
 F=Path(q['source_DATA4']['path']);req(file_record(F)==q['source_DATA4'],'actual_source_DATA4_changed');project=project_file(F,O/'solo-DATA.json',expected_bytes=q['source_DATA4']['size'],expected_sha256=q['source_DATA4']['sha256'],maximum_source_bytes=8*1024**2,maximum_output_bytes=16*1024**2);write('projection.json',project);req(project['model_revision']==ex['model_revision'],'projected_wrong_model')
 M=edit('conversion',O/'solo-DATA.json');baseline=evaluate('baseline',M);bm=json.loads(M.read_bytes());bj=json.loads((O/'baseline-job.json').read_bytes());proposal=propose_physical_same_matrix_threshold(O/'baseline/native',bj,bm);write('threshold-proposal.json',proposal);del bm,bj;gc.collect();confirmation=None
 if proposal['status']=='candidate':M=edit('threshold',M,proposal['threshold']);confirmation=evaluate('confirmation',M)
 Test=evaluate('frozen-test',M);req(_source_snapshot(A,q['actor_commit'])==before and source_closure(SDK)==rt['source_closure']and file_record(F)==q['source_DATA4'],'inhibition_recognition_sources_changed')
 write('terminal.json',dict(execution='completed',validity='valid_diagnostic_recognition',case_id=q['case_id'],baseline=baseline,proposal=proposal,confirmation=confirmation,Test=Test,source_training_outcome=ex['training_outcome'],completed_training_boundary=False,source_controller_JSON_failure_retained=True,protocol='historical_same_matrix',independent_holdout=False,training_certificate_transferred=False,all_owned_Native_groups_closed=True,new_Train=False,primary_publication_pending=True,figures_pending=True,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False));raise
finally:
 if l is not None and all(not(g/'request.json').exists()or inspect(g)['all_processes_closed']for g in groups):p.release(l['token'],note='Inhibition recognition owner ended with original source statuses retained')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());F=T/'tl-M40-ClassicNs-audit-Git-carrier-20261203';records=json.loads((F/'original-records.json').read_bytes())
for n in records:shutil.copyfile(F/n,D/('auditor-'+n))
shutil.copyfile(T/'win14-inhibition-branchns-both-recognition-20261203-r1-prepare-controls/patterns.json',D/'patterns.json')
old=json.loads((T/'Worker4-inhibition-ClassicNs-retained-Train-full-audit-20261203-r1-controls/request.json').read_bytes());source=old['source'];q=dict(job_id=job,unit='timelearner-'+job,base='/media/user/Data/TimeLearnerRefactor',actor='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203',actor_commit='a95ea782c641c5f39c886106b803f2b7fa33124d',sdk='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/source',runtime='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/logs/NeuroModelerConsole-runtime.json',source=source,source_DATA4=old['source_binding']['snapshot_records'][0],auditor_original_records=records,case_id='Classic-Ns-Gen-both',worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),native_wall_seconds=7200,maximum_wall_seconds=30000,maximum_output_bytes=256*1024**2,controller_memory_bytes=1024**3,new_Train=False);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('17',q['base'],job,D,memory=1024**3,wall=30600,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
