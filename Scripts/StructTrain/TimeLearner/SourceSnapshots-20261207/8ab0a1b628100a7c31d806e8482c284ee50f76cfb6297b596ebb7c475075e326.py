from pathlib import Path
import json,os,sys,time,traceback,subprocess
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());actor=Path(q['actor']);b=Path(q['base']);out=Path(q['output']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,status
from Scripts.StructTrain.TimeLearner.owned_python_job import run,_source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,snapshot
from Scripts.StructTrain.TimeLearner.linux_count_training import declared_count_job,context,launch
from Scripts.StructTrain.TimeLearner.input_traversal import KIND,POLICY
def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',_identity())
try:
 registry=Reservations.open_existing(b/'resource-reservations.sqlite3');prior=Path(q['prior_owner']);identity=read(prior);begun=time.monotonic()
 while _same_process(identity)or registry.inspect()['reserved']['slots']:
  assert time.monotonic()-begun<28800 and not(c/'cancel.request').exists(),'traversal_wait_budget_or_cancel';assert read(prior)==identity;time.sleep(15)
 _source_snapshot(actor,q['commit']);assert all(file_record(Path(r['path']))==r for r in q['inputs'])
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 validation_path=b/'readbacks/Linux-traversal-declarations-elder-du39/worker/validation/result.json';validation=read(validation_path);assert validation['executed_tests']==23 and validation['assertion_status']=='passed' and not validation['skipped'] and not validation['failures'] and not validation['errors'];assert inspect(b/'readbacks/Linux-traversal-declarations-elder-du39/process/contained')['all_processes_closed']
 gate=read(b/'readbacks/traversal-native213-elder-dv7/terminal.json');state=status(b/'readbacks/s07-traversal-native213-elder-dv7-controller');assert gate['SDK_validated'] and gate['selected_tests']==213 and not state['supervisor_live']and state['outer']['all_processes_closed']and state['result']['outer_closed'],'fresh_SDK213_not_admitted'
 name='classic-candidate-round-robin-q3-cold-elder-dv31';cold=b/'requests'/name;assert not cold.exists();cold.mkdir();(cold/'input').mkdir();old=b/'requests/classic-n0-length-policy0-elder-dh3'
 for n in('original-job.json','original-initial-state.json'):(cold/'input'/n).write_bytes((old/'input'/n).read_bytes())
 sdk=Path(q['sdk']);rt=b/'runtime-traversal-native213-elder-dv7';runtime=snapshot(sdk,rt/'NeuroModelerConsole',rt/'NeuroModelerConsole.ini',b/'build-traversal-native213-elder-dv7/CMakeCache.txt');assert runtime['source_closure']['root']['head']=='d2c7487a88a5c1c372f825dc708a543c03234fcb' and runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='e36996cd53a545782b54c76d610162c602567399';write(cold/'runtime.json',runtime)
 original=read(cold/'input/original-job.json');spec=read(old/'request.json');spec.update(schema_version=3,job_id=name,run_id=name,tool_commit=q['commit'],sdk_source=str(sdk),runtime=file_record(cold/'runtime.json'),original_job=file_record(cold/'input/original-job.json'),original_initial_state=file_record(cold/'input/original-initial-state.json'),maximum_n0_length_proposals=0,input_traversal=dict(kind=KIND,schema_version=1,policy=POLICY,candidates_per_visit=3,maximum_seed_elements=131072),operation='train');assert spec['disk']==dict(minimum_free_bytes=16*1024**3,maximum_output_bytes=8*1024**3);spec['disk']['minimum_free_bytes']=8*1024**3;write(cold/'request.json',spec)
 plan=context(cold/'request.json');declared=declared_count_job(original,spec);assert plan['job']==declared;write(cold/'declared-job.json',declared)
 baseline=read(old/'input/declared-policy0.json');changed=json.loads(json.dumps(declared));changed['configuration']['run_id']=baseline['configuration']['run_id'];changed['configuration']['search'].pop('input_traversal');changed['sha256']=baseline['sha256'];assert changed==baseline,'unexpected_Cold_protocol_physics_budget_change'
 write(cold/'pairing.json',dict(kind='timelearner_declared_candidate_round_robin_cold_experiment',schema_version=1,source_Rs_job=file_record(cold/'input/original-job.json'),source_cold_state=file_record(cold/'input/original-initial-state.json'),prior_count_Sequential_job=file_record(old/'input/declared-policy0.json'),declared_job_sha256=declared['sha256'],same_configuration_except_run_id_and_traversal=True,new_SDK_not_same_executable_as_historical_Sequential=True,causal_same_binary_A_B_claimed=False,candidates_per_visit=3,CapturedPerInput_unchanged=True,training_started=False,scientific_verdict=None))
 (cold/'.gitattributes').write_bytes(b'* -text\n')
 def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cold),*args],stderr=subprocess.PIPE).decode().strip()
 git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('add','-f','.');git('commit','-qm','Declare cold Classic candidate round robin q3 on admitted SDK with unchanged physical source and global budgets');commit=git('rev-parse','HEAD');git('bundle','create',str(cold/'controls.bundle'),'--all')
 launch_result=launch(cold/'request.json');write(out/'training-dispatch.json',dict(dispatch=launch_result,controls_commit=commit,controls_bundle=file_record(cold/'controls.bundle'),request=file_record(cold/'request.json'),pairing=file_record(cold/'pairing.json')));write(out/'terminal.json',dict(execution='dispatched',tests_passed=23,SDK_gate=213,training_dispatch=launch_result,full_primary_audit_required=True,physical_outcome_not_yet_known=True,scientific_verdict=None))
except BaseException as e:write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),prior_experiments_not_restarted=True,scientific_verdict=None));raise
