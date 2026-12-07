from pathlib import Path
import sys,os,json,time,subprocess,traceback,shutil
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());root=Path(q['source']);sys.path.insert(0,str(root));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run as export
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,validate_job
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import CRITERION
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(root,q['root_commit']);write(out/'source-before.json',before)
 baseline=Path(q['baseline']);deadline=time.monotonic()+4200
 while not(baseline/'terminal.json').is_file():
  assert time.monotonic()<deadline and not(baseline/'failure.json').exists(),'baseline_failed_or_wait_budget'
  time.sleep(10)
 terminal=load(baseline/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['observations']==8 and terminal['diagnostic_only']
 assert inspect(baseline/'run/process/contained')['all_processes_closed'];proposal=load(baseline/'threshold-proposal.json');write(out/'baseline-proposal.json',proposal)
 if proposal['status']!='candidate':
  write(out/'terminal.json',dict(execution='completed',validity='valid',result='no_threshold_candidate',proposal=proposal,baseline_counts=terminal['counts'],source_training_outcome='invalid_observation',diagnostic_only=True,scientific_verdict=None));raise SystemExit(0)
 registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3');deadline=time.monotonic()+4200
 while registry.inspect()['reserved']['slots']:
  assert time.monotonic()<deadline;time.sleep(5)
 assert shutil.disk_usage(out).free>6*1024**3
 plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=q['recognition_model'],runtime_manifest=q['runtime'],sdk_source=str(root),python_source=str(root),controls=q['threshold_controls'],inputs=q['threshold_inputs'],output=q['threshold_output'],job_id='branch-count24-threshold-fr457',threshold=proposal['threshold'])
 write(out/'threshold-plan.json',plan);prepare_threshold(out/'threshold-plan.json');controls=Path(q['threshold_controls']);(controls/'.gitattributes').write_bytes(b'* -text\n')
 for args in[['init','-b','codex/Branch-count24-threshold-fr457'],['config','gc.auto','0'],['config','maintenance.auto','false'],['config','user.name','TimeLearner Agent'],['config','user.email','timelearner@local'],['add','.'],['commit','-m','Declare one native threshold candidate from complete stopped-model Same-Matrix baseline']]:subprocess.run(['git','-C',str(controls),*args],check=True,capture_output=True)
 export(controls);export_terminal=load(Path(q['threshold_output'])/'terminal.json');assert export_terminal['physical_roundtrip_verified']and not export_terminal['calibration_confirmed']
 data=Path(q['threshold_output'])/'native/model.json';model=load(data);model_record=file_record(data);runid='branch-count24-diagnostic-confirmation-fr457'
 rows=[dict(r,run_id=runid,trial_id=runid+'-'+str(i),duration=2.,maximum_samples=4005,reset_policy='reset_per_trial',record_threshold_potential=True)for i,r in enumerate(q['patterns'])]
 job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearnerBranch',implementation_id=model['implementation_id'],maximum_model_ticks=32032,run_id=runid,coverage_policy='per_trial_windows',criterion=CRITERION,trials=rows,source_model_data=model);job['sha256']=sha(job);validate_job('physical-model-evaluate',job,(model,));write(out/'job.json',job)
 runtime=load(Path(q['runtime']['path']));lease=registry.reserve(runid,[dict(path=str(p),access=a)for p,a in[(root,'read'),(c,'read'),(data.parent.parent,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=4500,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=2*1024**3));write(out/'reservation.json',lease)
 policy=validate_policy(dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True))
 result=run_job('physical-model-evaluate',out/'job.json',data,Path(q['runtime']['path']),out/'run',3600,process_policy=policy,job_source_transport=TRANSPORT)
 assert result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified'];metrics=result['analysis']['metrics'];assert metrics['validity']=='valid'and len(metrics['trials'])==8
 for i in range(8):
  obs=load(out/'run/native'/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
 assert file_record(data)==model_record;after=_source_snapshot(root,q['root_commit']);assert before==after;write(out/'source-after.json',after)
 write(out/'terminal.json',dict(execution='completed',validity='valid',counts=metrics['pooled_counts'],observations=8,full_windows_complete=True,threshold=proposal['threshold'],actual_native_confirmation_complete=True,source_training_outcome='invalid_observation',training_completed=False,diagnostic_only=True,protocol='historical_same_matrix',independent_positive_holdout=False,frozen_model_verified=True,source_model=model_record,scientific_verdict=None))
except SystemExit:raise
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and (not(out/'run/process/contained/request.json').exists()or inspect(out/'run/process/contained')['all_processes_closed']):registry.release(lease['token'],note='One actual stopped Branch threshold confirmation closed; no Train completion inferred')
