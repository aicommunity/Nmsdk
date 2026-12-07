from pathlib import Path
import os,sys,json,ast,hashlib,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s=r'''from pathlib import Path
import sys,json,subprocess,shutil
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
B=Path('/media/user/Data/TimeLearnerRefactor');j='M40-inhibition-BranchNs-Off-retained-recognition-20261203-r2';O=B/'readbacks'/j;state=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state;failure=json.loads((O/'failure.json').read_bytes());assert'inhibition_recognition_disk_floor_or_output'in failure['reason'];assert inspect(O/'confirmation/process/contained')['all_processes_closed']
assert not(O/'frozen-test/process/contained/request.json').exists()and not(O/'frozen-test/native/execution.json').exists()
P=B/'readbacks'/(j+'-threshold');assert inspect(P/'process/contained')['all_processes_closed'];model=P/'native/model.json';paths=dict(confirmation=O/'confirmation-result.json',confirmation_job=O/'confirmation-job.json',confirmation_execution=O/'confirmation/native/execution.json',confirmation_manifest=O/'confirmation/run-manifest.json',model=model,original_failure=O/'failure.json')
confirm=json.loads(paths['confirmation'].read_bytes());assert confirm['complete_observations']==8 and confirm['frozen_model_verified'];assert shutil.disk_usage(B).free>=8*1024**3+512*1024**2
print(json.dumps(dict(old_output=str(O),records={k:file_record(v)for k,v in paths.items()},confirmation_group=inspect(O/'confirmation/process/contained'),Test_model_not_started=True,metadata_free_bytes=shutil.disk_usage(B).free,prior_allocated_outputs=dict(controller=_allocated_output_bytes(O),threshold=_allocated_output_bytes(P),threshold_inputs=_allocated_output_bytes(B/'readbacks'/(j+'-threshold-inputs'))))))
'''
proof=remote('M40-BranchNs-Off-completed-confirmation-boundary','17',s);(T/'tl-M40-BranchNs-Off-confirmation-boundary-proof-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
old=T/'M40-inhibition-BranchNs-Off-retained-recognition-20261203-r2-controls';q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8');start=w.index(" prior=q['prior_boundary_records']");end=w.index('\nexcept BaseException as e:',start)
body=r''' prior=q['prior_boundary_records'];conf=q['prior_confirmation_records']
 for key,rec in prior.items():req(file_record(Path(rec['path']))==rec,'prior_baseline_boundary_changed:'+key)
 for key,rec in conf.items():req(file_record(Path(rec['path']))==rec,'prior_confirmation_boundary_changed:'+key)
 req(inspect(Path(q['prior_confirmation_output'])/'confirmation/process/contained')['all_processes_closed'],'prior_confirmation_group_not_closed');baseline=json.loads(Path(prior['baseline_result']['path']).read_bytes());proposal=json.loads(Path(prior['threshold_proposal']['path']).read_bytes());confirmation=json.loads(Path(conf['confirmation']['path']).read_bytes());M=Path(conf['model']['path']);model=json.loads(M.read_bytes());cj=json.loads(Path(conf['confirmation_job']['path']).read_bytes())
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
 reaudit=audit_execution('physical-model-evaluate',Path(q['prior_confirmation_output'])/'confirmation/native',cj,(model,));req(reaudit['frozen_model_verified']and reaudit['metrics']['validity']=='valid'and reaudit['metrics']['pooled_counts']==confirmation['counts'],'prior_confirmation_full_audit_changed');write('confirmation-boundary-recovery-audit.json',reaudit);req(confirmation['complete_observations']==8 and proposal['status']=='candidate','complete_prior_confirmation_required');del model,cj,reaudit;gc.collect()
 write('completed-boundaries-reused.json',dict(baseline_records=prior,confirmation_records=conf,Train_not_repeated=True,baseline_not_repeated=True,confirmation_not_repeated=True,prior_Test_Native_not_started=True));Test=evaluate('frozen-test',M)
 req(_source_snapshot(A,q['actor_commit'])==before and source_closure(SDK)==rt['source_closure']and file_record(F)==q['source_DATA4'],'Test_recovery_sources_changed')
 for rec in list(prior.values())+list(conf.values()):req(file_record(Path(rec['path']))==rec,'prior_completed_boundary_changed_after_Test')
 write('terminal.json',dict(execution='completed',validity='valid_diagnostic_recognition',case_id=q['case_id'],baseline=baseline,proposal=proposal,confirmation=confirmation,Test=Test,source_training_outcome=ex['training_outcome'],completed_training_boundary=False,source_controller_JSON_failure_retained=q['source_controller_JSON_failure_retained'],protocol='historical_same_matrix',independent_holdout=False,training_certificate_transferred=False,all_owned_Native_groups_closed=True,new_Train=False,new_baseline=False,new_confirmation=False,reused_completed_baseline=q['prior_output'],reused_completed_confirmation=q['prior_confirmation_output'],original_failed_attempts_preserved=True,primary_publication_pending=True,figures_pending=True,scientific_verdict=None))
'''
w=w[:start]+body+w[end:];ast.parse(w,feature_version=(3,10));job='M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3';D=T/(job+'-controls');D.mkdir();(D/'worker.py').write_bytes(w.encode())
for p in old.iterdir():
 if p.is_file()and(p.name=='patterns.json'or p.name.startswith('auditor-')):shutil.copyfile(p,D/p.name)
q.update(job_id=job,unit='tl-'+job,maximum_output_bytes=512*1024**2,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),prior_confirmation_output=proof['old_output'],prior_confirmation_records=proof['records'],completed_confirmation_not_repeated=True,purpose='Only the missing frozen Test after complete baseline and complete actual threshold confirmation. Old disk-admission/output-limit refusals retained; no completed Native phase is repeated.',measured_prior_allocated_outputs=proof['prior_allocated_outputs'])
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('17',q['base'],job,D,memory=1024**3,wall=30600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,prior_allocated_outputs=proof['prior_allocated_outputs'])))
