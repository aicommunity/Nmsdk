from pathlib import Path
import hashlib,json,os,shutil,socket,subprocess,sys
b=Path('/home/user/timelearner-refactor');s=b/'source-terminal-export-linux-a1';root='bd9ea23aedd3520c2695fc6cb1d083921053f888'
sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_data_checks import validate_request,_bound_runtime,resources
from Scripts.StructTrain.TimeLearner.finite_train import preflight_jobs
from Scripts.StructTrain.TimeLearner.runtime import snapshot,applied_loader_environment,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
name='s11-bounded-n4-classic-on-elder-a1';repo=b/'requests/bounded-terminal-science-classic-a1'
if repo.exists():
 print(json.dumps(dict(prepared=False,reason='existing_declaration_requires_readback',job=name)));raise SystemExit(0)
native=b/'readbacks/s05-terminal-export-linux-elder-a1'
if not (native/'terminal.json').is_file():
 print(json.dumps(dict(prepared=False,reason='native108_not_final_yet',scientific_verdict=None)));raise SystemExit(0)
terminal=json.loads((native/'terminal.json').read_bytes())
assert terminal['built'] and terminal['actual_audited_assertion_passed_cpp_cases']==108 and not terminal['actual_audited_failed_cpp_ids']
assert source_closure(s)['root']==dict(head=root,status='')
oldcontrol=b/'requests/terminal-science-classic-on-a1/Docs/StructTrain/TimeLearner/Experiments/TerminalScienceABN4Elder-20261119'
oldrequest=json.loads((oldcontrol/'request.json').read_bytes());oldbytes=Path(oldrequest['inputs'][0]['path']).read_bytes();old=json.loads(oldbytes)
assert old['sha256']=='4cdd99d830998d49960ddd3f430527d2185d9c40211e1efdcd0c6b7f98aa9ab1'
job=json.loads(oldbytes);configuration=job['configuration'];assert configuration['maximum_wall_seconds']==84600. and configuration['schema_version']==9
configuration['run_id']='bounded-terminal-science/n4/classic/20261120/a1/on'
configuration['protocol_revision']='bounded-wall3600-terminal-export-v1'
configuration['maximum_wall_seconds']=3600.
job.pop('sha256');job['sha256']=canonical_model_sha256(job)
check=json.loads(json.dumps(job));check.pop('sha256');check['configuration']['run_id']=old['configuration']['run_id'];check['configuration']['protocol_revision']=old['configuration']['protocol_revision'];check['configuration']['maximum_wall_seconds']=old['configuration']['maximum_wall_seconds']
assert check=={k:v for k,v in old.items() if k!='sha256'}
control=repo/'Docs/StructTrain/TimeLearner/Experiments/BoundedTerminalScienceClassicA1-20261120';control.mkdir(parents=True)
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
jobpath=control/'classic-on-job.json';write(jobpath,job);rawjob=jobpath.read_bytes()
existing=json.loads((native/'terminal-export-recovery-native108-runtime.json').read_bytes());rt=b/'runtime-terminal-export-linux-a1'
with applied_loader_environment(existing):runtime=snapshot(s,rt/'NeuroModelerConsole',rt/'NeuroModelerConsole.ini',b/'build-terminal-export-linux-a1/CMakeCache.txt')
verify_runtime(runtime);assert runtime['source_closure']['root']['head']==root and runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='1c8d0112061cb9025ef9205b0d8d735d62fcbe39'
write(control/'runtime.json',runtime);r=json.loads(json.dumps(oldrequest));r.update(job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=root,source=dict(path=str(s),commit=root),runtime_manifest=dict(path=str(control/'runtime.json'),sha256=hashlib.sha256((control/'runtime.json').read_bytes()).hexdigest()),inputs=[dict(name='classic-on-job.json',path=str(jobpath),sha256=hashlib.sha256(rawjob).hexdigest(),bytes=len(rawjob))],limits=dict(memory_bytes=8*1024**3,tasks=128,maximum_wall_seconds=7260,leaf_memory_bytes=8*1024**3,leaf_tasks=128,leaf_wall_seconds=7200,reservation_memory_bytes=16*1024**3),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=4*1024**3))
validate_request(r);preflight_jobs(r);_bound_runtime(r);write(control/'request.json',r);resources(r,runtime,control/'request.json')
write(control/'declaration.json',dict(kind='timelearner_bounded_N4_science_condition',schema_version=1,source_root=root,source_pulse='1c8d0112061cb9025ef9205b0d8d735d62fcbe39',source_rdk='561986e9f336ee5914e2d119de90b005e06f3639',source_original_job_sha256=old['sha256'],original_job_file_sha256=hashlib.sha256(oldbytes).hexdigest(),job_sha256=job['sha256'],physics_profiles_initial_model_search_and_tolerances_unchanged=True,changed_job_fields=['configuration.run_id','configuration.protocol_revision','configuration.maximum_wall_seconds','sha256'],search_wall_seconds=3600,process_wall_seconds=7200,terminal_selection_wall_seconds=30,maximum_model_seconds=configuration['maximum_model_seconds'],future_launch_requires_native108_and_full_Console16_pass_and_whole_process_closure=True,not_an_original_84600_second_reproduction=True,stopped_model_is_diagnostic_only=True,subsequent_evaluation_requires_actual_saved_model=True,required_test_patterns=8,calibration_protocol='Historical Same-Matrix, threshold candidate confirmed by actual native execution; full responses and actual inputs required',runtime_fingerprint=runtime['runtime_fingerprint'],scientific_verdict=None))
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=120).decode().strip()
git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('add','-f','.');git('commit','-qm','Declare bounded N4 Classic science with immutable original physics and independent export allowance')
print(json.dumps(dict(prepared=True,started=False,job=name,request=str(control/'request.json'),controls=git('rev-parse','HEAD'),source_root=root,runtime_fingerprint=runtime['runtime_fingerprint'],changed_job_fields=['run_id','protocol_revision','maximum_wall_seconds','sha256'],search_wall_seconds=3600,process_wall_seconds=7200,disk_free=shutil.disk_usage(b).free,required_free=sum(r['disk'].values()),scientific_verdict=None)))
