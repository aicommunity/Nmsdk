from tl_remote_api_20261130 import *
import importlib.util,sys
sys.path.insert(0,'E:/Science-Repo/nmsdk-probe-budget-boundary')
from Scripts.StructTrain.TimeLearner.input_traversal import declare_input_traversal_job,POLICY
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
old=T/'classic-rs-traversal-matched-cold-pair-win14-20261130-controls';q=json.loads((old/'request.json').read_bytes());j='classic-rs-roundrobin-q4-cold-win14-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for name in ['original-job.json','original-initial-state.json','original-origin.json']:(D/name).write_bytes((old/name).read_bytes())
original=json.loads((D/'original-job.json').read_bytes());job=declare_input_traversal_job(original,j+'-round-robin-q4',policy=POLICY,candidates_per_visit=4);(D/'round-robin-q4-job.json').write_text(json.dumps(job,indent=2)+chr(10),'utf8')
old_rr=json.loads((old/'round-robin-job.json').read_bytes())
def common(v):
 import copy
 v=copy.deepcopy(v);v.pop('sha256');v['configuration'].pop('run_id');v['configuration']['search']['input_traversal'].pop('candidates_per_visit');return v
assert common(job)==common(old_rr)
protocol=dict(kind='timelearner_Classic_Rs_quantum_one_vs_four_cold_followup',schema_version=1,only_scientific_factor='candidates_per_visit',old_quantum=1,new_quantum=4,common_job_without_run_id_and_quantum_sha256=digest(common(job)),same_original_cold_graph_required=True,same_runtime_required=True,unchanged_maximum_candidates_per_input=job['configuration']['search']['maximum_candidates_per_input'],motivation='Three distinct same-context lengths are required by ProposeMeasuredLength; quantum one clears local points on every changed-background re-entry.',old_observation_not_proof_of_global_infeasibility=True,require_old_case_full_primary_audit=True,parent_pair_must_complete_and_all_native_groups_close=True,source_training_outcome_not_reclassified=True,classification_not_performed=True,scientific_verdict=None);(D/'protocol.json').write_text(json.dumps(protocol,indent=2)+chr(10),'utf8')
w=(old/'worker.py').read_text('utf8');w=w.replace('from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel','from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel\nfrom Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed\nfrom Scripts.StructTrain.TimeLearner.external_archive import resolve',1);w=w.replace("for role,policy in [('round-robin',POLICY),('sequential','sequential')]:","for role,policy in [('round-robin-q4',POLICY)]:",1).replace("for role in ['round-robin','sequential']:","for role in ['round-robin-q4']:",1).replace('policy=policy,candidates_per_visit=1','policy=policy,candidates_per_visit=4',1).replace('new_cold_Train_attempts=2','new_cold_Train_attempts=1',1)
needle="assert shutil.disk_usage(B).free>q['minimum_free_bytes']+q['maximum_output_bytes'];before=";assert w.count(needle)==1
barrier=r'''parent=B/'controls'/q['awaited_parent'];previous=B/'jobs'/q['awaited_parent'];arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];(C/'progress.json').write_text(json.dumps(dict(phase='waiting-for-parent-and-primary-audit',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
 while True:
  guard()
  if time.monotonic()-started>q['maximum_wait_seconds']:raise RuntimeError('declared_parent_wait_budget')
  if (parent/'failure.json').exists():raise RuntimeError('parent_failed_no_automatic_new_Train')
  catalogue=arc/q['required_reader_catalogue']
  if(parent/'terminal.json').is_file()and catalogue.is_file():
   terminal=load(parent/'terminal.json');assert terminal['execution']=='completed'and terminal['new_cold_Train_attempts']==2
   reader=load(catalogue);assert reader['full_primary_audit_passed']and reader['training_outcome']=='budget_exhausted';source=reader['source_catalogues']['primary'];assert source['sha256']==q['required_old_primary_catalogue_sha256'];root=load(resolve(reader['bundle'],arc));assert root['archive_sha256']==reader['primary']['sha256']
   owned=[load(previous/role/phase/'process/owned-process.json')for role in ['round-robin','sequential']for phase in ['preflight','train']]
   if all(_group_closed(api,k,v)for v in owned):
    write(C/'dependency-acceptance.json',dict(parent_terminal=file_record(parent/'terminal.json'),independent_reader_catalogue=file_record(catalogue),old_full_primary_audit_passed=True,previous_native_groups_reobserved_closed=True,new_cold_Train_not_a_retry=True));break
  time.sleep(20)
 assert shutil.disk_usage(B).free>q['minimum_free_bytes']+q['maximum_output_bytes'];before='''
w=w.replace(needle,barrier,1);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,whole_wall_seconds=76000,maximum_wait_seconds=40000,maximum_output_bytes=3*1024**3,awaited_parent=q['job_id'],required_reader_catalogue='experiments/2026-11-30/Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-r2.json',required_old_primary_catalogue_sha256='55a07e8c7b1481753170eab1f0a1c8ddf14788565e7428a12c4d0d7eae88698a',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('14',q['base'],j,D,q['actor'],'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))
