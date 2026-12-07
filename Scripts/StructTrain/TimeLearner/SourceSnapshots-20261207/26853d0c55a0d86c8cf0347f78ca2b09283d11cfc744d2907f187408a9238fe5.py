from pathlib import Path
import os,sys,json,ast,hashlib,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s=r'''from pathlib import Path
import json,sys,subprocess,shutil
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
B=Path('/media/user/Data/TimeLearnerRefactor');old=B/'readbacks/M40-inhibition-BranchNs-Off-retained-recognition-20261203-r1';off=B/'readbacks/M40-offload-closed-ClassicRs-fr1110-cache-20261203-r1';term=json.loads((off/'terminal.json').read_bytes());assert term['execution']=='completed'and term['two_complete_stable_readbacks']and term['primary_archive_objects_changed']is False
for job in(old.name,off.name):
 state=subprocess.check_output(['systemctl','--user','show','tl-'+job,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
failure=json.loads((old/'failure.json').read_bytes());assert 'physical_export_disk_admission'in failure['reason'];assert inspect(old/'baseline/process/contained')['all_processes_closed']
threshold=B/'readbacks'/(old.name+'-threshold');assert not(threshold/'process/contained/request.json').exists()and not(threshold/'native/execution.json').exists()
model=B/'readbacks'/(old.name+'-conversion')/'native/model.json';paths=dict(baseline_result=old/'baseline-result.json',baseline_job=old/'baseline-job.json',baseline_execution=old/'baseline/native/execution.json',baseline_manifest=old/'baseline/run-manifest.json',baseline_model=model,threshold_proposal=old/'threshold-proposal.json',original_failure=old/'failure.json')
baseline=json.loads(paths['baseline_result'].read_bytes());proposal=json.loads(paths['threshold_proposal'].read_bytes());assert baseline['complete_observations']==8 and baseline['frozen_model_verified']and proposal['status']=='candidate';assert shutil.disk_usage(B).free>=8*1024**3+256*1024**2
print(json.dumps(dict(old_output=str(old),offload_terminal=term,offload_terminal_record=file_record(off/'terminal.json'),records={k:file_record(v)for k,v in paths.items()},baseline_group=inspect(old/'baseline/process/contained'),threshold_model_edit_not_started=True,metadata_free_bytes=shutil.disk_usage(B).free)))
'''
proof=remote('M40-BranchNs-Off-resume-boundary-proof','17',s)
(T/'tl-M40-BranchNs-Off-resume-boundary-proof-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
old=T/'M40-inhibition-BranchNs-Off-retained-recognition-20261203-r1-controls';q=json.loads((old/'request.json').read_bytes());original=(old/'worker.py').read_text('utf8');start=original.index("try:\n req(file_record(C/'worker.py')");boundary=original.index(" M=edit('conversion',F);baseline=",start);tail=original.index('\nexcept BaseException as e:',boundary)
body=r''' prior=q['prior_boundary_records']
 for key,rec in prior.items():req(file_record(Path(rec['path']))==rec,'prior_completed_boundary_changed:'+key)
 req(inspect(Path(q['prior_output'])/'baseline/process/contained')['all_processes_closed'],'prior_baseline_group_not_closed');baseline=json.loads(Path(prior['baseline_result']['path']).read_bytes());M=Path(prior['baseline_model']['path']);bm=json.loads(M.read_bytes());bj=json.loads(Path(prior['baseline_job']['path']).read_bytes())
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
 reaudit=audit_execution('physical-model-evaluate',Path(q['prior_output'])/'baseline/native',bj,(bm,));req(reaudit['frozen_model_verified']and reaudit['metrics']['validity']=='valid'and reaudit['metrics']['pooled_counts']==baseline['counts'],'prior_baseline_full_audit_changed');write('baseline-boundary-recovery-audit.json',reaudit)
 proposal=propose_physical_same_matrix_threshold(Path(q['prior_output'])/'baseline/native',bj,bm);req(proposal==json.loads(Path(prior['threshold_proposal']['path']).read_bytes())and proposal['status']=='candidate','prior_threshold_candidate_changed');write('reused-baseline-proof.json',dict(records=prior,all8_observations_reaudited=True,baseline_not_repeated=True,threshold_model_edit_not_started_in_prior_attempt=True,original_failure_preserved=prior['original_failure']));del bm,bj,reaudit;gc.collect()
 M=edit('threshold',M,proposal['threshold']);confirmation=evaluate('confirmation',M);Test=evaluate('frozen-test',M)
 req(_source_snapshot(A,q['actor_commit'])==before and source_closure(SDK)==rt['source_closure']and file_record(F)==q['source_DATA4'],'recognition_recovery_sources_changed')
 for key,rec in prior.items():req(file_record(Path(rec['path']))==rec,'prior_completed_boundary_changed_after:'+key)
 write('terminal.json',dict(execution='completed',validity='valid_diagnostic_recognition',case_id=q['case_id'],baseline=baseline,proposal=proposal,confirmation=confirmation,Test=Test,source_training_outcome=ex['training_outcome'],completed_training_boundary=False,source_controller_JSON_failure_retained=q['source_controller_JSON_failure_retained'],protocol='historical_same_matrix',independent_holdout=False,training_certificate_transferred=False,all_owned_Native_groups_closed=True,new_Train=False,new_baseline=False,reused_completed_baseline=q['prior_output'],original_failed_attempt_preserved=True,primary_publication_pending=True,figures_pending=True,scientific_verdict=None))
'''
w=original[:boundary]+body+original[tail:];job='M40-inhibition-BranchNs-Off-retained-recognition-20261203-r2';D=T/(job+'-controls');D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode())
for p in old.iterdir():
 if p.is_file()and(p.name=='patterns.json'or p.name.startswith('auditor-')):shutil.copyfile(p,D/p.name)
q.update(job_id=job,unit='tl-'+job,maximum_output_bytes=256*1024**2,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),prior_output=proof['old_output'],prior_boundary_records=proof['records'],source_Train_not_repeated=True,completed_baseline_not_repeated=True,resource_recovery=proof['offload_terminal_record'],purpose='Continue from a fully audited completed baseline boundary after disk-admission refusal. Only threshold edit, real confirmation and frozen Test are new Native calls; original Train and8 baseline observations retained.')
q.pop('output_admission_basis',None);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('17',q['base'],job,D,memory=1024**3,wall=30600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
