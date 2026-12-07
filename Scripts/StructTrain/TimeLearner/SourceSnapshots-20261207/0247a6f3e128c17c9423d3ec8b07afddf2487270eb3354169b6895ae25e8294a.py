
from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A));O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
from Scripts.StructTrain.TimeLearner.prepared_count_training import worker_resource_limits,factor_control_job
from Scripts.StructTrain.TimeLearner.cold_budget import declare_candidate_limit
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
rows=[];begun=time.monotonic();api=k=None
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=12*1024**3, 'insufficient_available_physical_for_native_and_controller'
 whole=api.create_job(None,'Local\\TimeLearnerCountMatrix-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=12*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(O/'limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(O/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(A,q['actor_commit']);ready=B/'jobs/win14-sdk-tl0d-closed-audit-20261130';assert not live(api,k,load(ready/'owner.json'));r=load(ready/'terminal.json');assert r['closed_build_audit_passed']and r['Console_CLI_checked']and r['runtime_fingerprint']==q['runtime_fingerprint']
 runtime_path=ready/'Console-runtime.json';assert file_record(runtime_path)['sha256']==q['runtime_manifest_sha256'];runtime=load(runtime_path);SDK=Path(runtime['windows_source_root']);assert source_closure(SDK)==runtime['source_closure'];assert Path(runtime['executable']['path']).name=='NeuroModelerConsole.exe'
 archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 worker=A/'Scripts/StructTrain/TimeLearner/prepared_count_training.py';assert file_record(worker)['sha256']==q['production_worker_sha256'];assert runtime['windows_backend']==file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py')
 assert shutil.disk_usage(B).free>=32*1024**3+len(q['cases'])*q['maximum_case_output_bytes'];plans=[]
 for row in q['cases']:
  name=q['job_id']+'-'+row['topology'].lower()+'-cap'+str(row['candidates']);D=B/'controls'/name;output=B/'jobs'/name;assert not D.exists()and not output.exists();D.mkdir();(D/'.gitattributes').write_text('* -text\n');(D/'.gitignore').write_text('input-source/initial-state.json\n');inputs=D/'input-source';inputs.mkdir();src=q['sources'][row['topology']]
  for key,n in [('job','original-job.json'),('initial_state','initial-state.json')]:
   record=src[key];rel=Path(record['path']).relative_to('/media/user/Data/TimeLearnerRefactor');shared=Path('//10.245.1.17/disk4tb/TimeLearnerRefactor').joinpath(*rel.parts);actual=file_record(shared);assert (actual['size'],actual['sha256'])==(record['size'],record['sha256']);shutil.copyfile(shared,inputs/n);assert file_record(inputs/n)['sha256']==record['sha256']
  original=load(inputs/'original-job.json');initial=load(inputs/'initial-state.json');assert initial['configuration_sha256']==canonical_model_sha256(original['configuration']);assert initial['identity']['sha256']==src['model_revision']
  job=declare_candidate_limit(original,run_id='Win14-NsGen-cold/'+row['topology']+'-cap'+str(row['candidates']),candidates_per_input=row['candidates']);validate_job('train',job);factor=factor_control_job(job);validate_job('preflight',factor);write(D/'job.json',job);write(D/'factor-job.json',factor);shutil.copyfile(runtime_path,D/'runtime.json')
  spec=dict(kind='timelearner_count_candidate_limit_training',schema_version=2,python_source=str(A),python_root=q['actor_commit'],sdk_source=str(SDK),original_job=file_record(inputs/'original-job.json'),source_initial_state=file_record(inputs/'initial-state.json'),job_file=file_record(D/'job.json'),factor_job_file=file_record(D/'factor-job.json'),run_id=job['configuration']['run_id'],maximum_synapses=128,maximum_candidates_per_input=row['candidates'],output=str(output),worker_sha256=q['production_worker_sha256'],native_memory_bytes=8*1024**3,preflight_memory_bytes=8*1024**3,native_wall_seconds=39600,preflight_wall_seconds=900,minimum_free_bytes=32*1024**3,maximum_output_bytes=q['maximum_case_output_bytes'])
  worker_resource_limits(spec);write(D/'specification.json',spec);write(D/'scientific-purpose.json',dict(role='cross_runtime_platform_control'if row['candidates']==8 else'local_candidate_cap_intervention',topology=row['topology'],profile='stock_Gen',normalization='Ns',frequency_hz=2000,input_pulses=4,pattern_span_seconds=.480,source=src,local_candidates= row['candidates'],source_local_candidates=8,all_global_budgets_and_tolerances_preserved=True,independent_stochastic_repetition=False,part_of_original_12_condition_M40_block=False,new_cold_Train=True,scientific_verdict=None))
  for args in [['git','init','-q',str(D)],['git','-C',str(D),'add','.'],['git','-C',str(D),'commit','-qm','Declare '+row['topology']+' stock Gen Ns cap'+str(row['candidates'])+' on verified Windows14 SDK0d']]:
   z=subprocess.run(args,capture_output=True,timeout=60);assert z.returncode==0,z.stderr.decode(errors='replace')
  plans.append(dict(case=row,controls=str(D),output=str(output),control_commit=subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip(),specification=file_record(D/'specification.json'),job_sha256=job['sha256'],original_cold_model_revision=src['model_revision']))
 write(O/'declared-cases.json',dict(cases=plans,new_native_model_calls_so_far=0,matched_12_condition_block=False,platform_and_budget_controls=True))
 for plan in plans:
  assert time.monotonic()-begun<q['maximum_wall_seconds']and not(C/'cancel.request').exists();assert shutil.disk_usage(B).free>=32*1024**3+q['maximum_case_output_bytes'];assert source_closure(SDK)==runtime['source_closure']
  name=Path(plan['controls']).name;write(O/'progress.pending',dict(stage='native-cold-preflight-and-Train',case=name,completed_cases=len(rows)));os.replace(O/'progress.pending',O/'progress.json');D=Path(plan['controls']);output=Path(plan['output'])
  with (O/(name+'-stdout.log')).open('xb')as stdout,(O/(name+'-stderr.log')).open('xb')as stderr:
   z=subprocess.run([sys.executable,'-B','-X','utf8','-m','Scripts.StructTrain.TimeLearner.prepared_count_training','--controls',str(D)],cwd=A,stdout=stdout,stderr=stderr,timeout=43200,creationflags=0x08000000)
  owners={}
  for p in output.rglob('owned-process.json'):
   owner=load(p);assert not live(api,k,owner)and _group_closed(api,k,owner);owners[str(p.relative_to(output))]=owner
  result=dict(plan,returncode=z.returncode,all_recorded_native_groups_closed=True,owners=owners,original_training_outcome_not_reclassified=True)
  if z.returncode==0:
   terminal=load(output/'terminal.json');assert terminal['execution']=='completed';result['terminal']=terminal;result['initial_model_verified_against_M40']=load(output/'cold-start-comparison.json');result['factor_control']=load(output/'preflight-accepted.json')
  else:
   result['exception']=load(output/'exception.json')if(output/'exception.json').exists()else dict(reason='native_worker_exit_'+str(z.returncode));result['scientific_verdict']=None
  rows.append(result);write(O/(name+'-closed.json'),result)
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'actor-after.json',before);assert source_closure(SDK)==runtime['source_closure']
 write(O/'terminal.json',dict(execution='completed',cases=rows,closed_cases=len(rows),valid_native_executions=sum(x['returncode']==0 for x in rows),source_unchanged=True,full_primary_audits_pending=True,recognition_pending=True,scientific_worker_admitted=False,matched_12_condition_block=False,independent_stochastic_repetitions=False,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),closed_cases=rows,no_automatic_model_retry=True));raise
