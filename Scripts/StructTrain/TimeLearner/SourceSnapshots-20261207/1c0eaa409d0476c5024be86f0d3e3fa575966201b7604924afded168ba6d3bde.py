from pathlib import Path
import sys,os,json,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());root=Path(q['source']);sys.path.insert(0,str(root));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,validate_job
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,CRITERION
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(root,q['root_commit']);write(out/'source-before.json',before)
 data=Path(q['source_model']['path']);assert file_record(data)==q['source_model'];model=load(data)
 assert model['source_boundary']['state_kind']=='diagnostic'and model['source_boundary']['model_revision']=='e4f8ed1c32287f77d8770d96423728f02cc983d29c2e84177db35f51823f28b9'
 assert inspect(Path(q['conversion_output'])/'process/contained')['all_processes_closed']
 runtime=load(Path(q['runtime']['path']));assert file_record(Path(q['runtime']['path']))==q['runtime']
 registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3')
 lease=registry.reserve(q['run_id'],[dict(path=str(p),access=a)for p,a in[(root,'read'),(c,'read'),(data.parent.parent,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=4500,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=2*1024**3));write(out/'reservation.json',lease)
 rows=[dict(r,run_id=q['run_id'],trial_id=q['run_id']+'-'+str(i),duration=2.,maximum_samples=4005,reset_policy='reset_per_trial',record_threshold_potential=True)for i,r in enumerate(q['patterns'])]
 job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearnerBranch',implementation_id=model['implementation_id'],maximum_model_ticks=32032,run_id=q['run_id'],coverage_policy='per_trial_windows',criterion=CRITERION,trials=rows,source_model_data=model);job['sha256']=sha(job);validate_job('physical-model-evaluate',job,(model,));write(out/'job.json',job)
 policy=validate_policy(dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True))
 result=run_job('physical-model-evaluate',out/'job.json',data,Path(q['runtime']['path']),out/'run',3600,process_policy=policy,job_source_transport=TRANSPORT)
 assert result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified'];metrics=result['analysis']['metrics'];assert metrics['validity']=='valid'and len(metrics['trials'])==8
 for i in range(8):
  obs=load(out/'run/native'/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
 proposal=propose_physical_same_matrix_threshold(out/'run/native',job,model);write(out/'threshold-proposal.json',proposal)
 assert file_record(data)==q['source_model'];after=_source_snapshot(root,q['root_commit']);assert before==after;write(out/'source-after.json',after)
 write(out/'terminal.json',dict(execution='completed',validity='valid',counts=metrics['pooled_counts'],observations=8,full_windows_complete=True,source_model=q['source_model'],owner_class=job['owner_class'],training_source_outcome='invalid_observation',training_completed=False,diagnostic_only=True,threshold_proposal=proposal,threshold_candidate_not_confirmed=True,frozen_model_verified=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and (not(out/'run/process/contained/request.json').exists()or inspect(out/'run/process/contained')['all_processes_closed']):registry.release(lease['token'],note='Actual Branch diagnostic baseline closed; no Train success inferred')
