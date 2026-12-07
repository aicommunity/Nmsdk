from pathlib import Path
import sys,os,json,time,hashlib,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,run_job
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');begun=time.monotonic();prerequisite=Path(q['prerequisite'])
 while not(prerequisite/'terminal.json').is_file():
  assert not(prerequisite/'failure.json').exists()and time.monotonic()-begun<7200;time.sleep(10)
 assert load(prerequisite/'terminal.json')['validity']=='valid';z=load(prerequisite/'owner.json')
 try:old_live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:old_live=False
 assert not old_live
 base=Path('/home/user/Nmsdk-experiments');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');cp=nas/'experiments/2026-11-27/M40-Classic-Count8-recognition16-primary-fr517.json';raw=cp.read_bytes();assert len(raw)==9828 and hashlib.sha256(raw).hexdigest()=='54bdee06361776eb48675b27a816189c6969127507b30541d17a104455b95418';catalog=json.loads(raw);assert catalog['members']==332 and catalog['observations']==16;assert shutil.disk_usage(out).free>catalog['expanded_bytes']+4*1024**3;package=out/'package';package.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
 restoration=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==332;write(out/'restoration.json',restoration);root=out/'restored';data=root/'threshold/native/model.json';model=load(data);model_record=file_record(data);assert model['schema_version']==3 and model['model_revision']=='8d66abe56a9ce8468e3888834b32017f23fc724d70cd2cd7a33ffe678797d226'
 original=root/'confirmation/native';original_job=load(original/'job.json');original_audit=audit_execution('physical-model-evaluate',original,original_job,(model,));assert original_audit['frozen_model_verified'];assert all(original_audit['metrics']['pooled_counts'][k]==v for k,v in dict(TP=1,FP=1,FN=0,TN=6).items());write(out/'source-confirmation-audit.json',original_audit)
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 sdk_before=_source_snapshot(Path(q['sdk']),'eab050bdaa969bc9fdfd36e0a4e6f33cad0e1c2c');write(out/'sdk-before.json',sdk_before);runtime=load(Path(q['runtime']['path']));assert source_closure(Path(q['sdk']))==runtime['source_closure'];assert file_record(Path(q['runtime']['path']))==q['runtime'];available=int(next(v.split()[1]for v in Path('/proc/meminfo').read_text().splitlines()if v.startswith('MemAvailable:')))*1024;assert available>14*1024**3
 registry=Reservations.open_existing(base/'resource-reservations.sqlite3');lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(source,'read'),(Path(q['sdk']),'read'),(c,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=16000,demands=dict(slots=1,memory_bytes=14*1024**3,disk_bytes=3*1024**3));write(out/'reservation.json',lease);rows=[]
 for phase,patterns in [('control',q['control_patterns']),('third-pulse',q['patterns'])]:
  directory=out/phase;directory.mkdir();job=job_for(dict(q=dict(job_id=q['job_id'],patterns=patterns)),phase,model);job['maximum_model_ticks']=4004*len(patterns);job.pop('sha256');job['sha256']=sha(job);write(directory/'job.json',job)
  fields=dict(algorithm=dict(implementation_id=model['implementation_id'],native_executable_sha256=runtime['executable']['sha256']),model_spec=dict(physical_model_revision=model['model_revision']),storage_profiles=dict(physical_model_document_sha256=model['sha256']),initial_state=dict(source_model_sha256=model['sha256'],dynamics='native_reset_per_trial'),training_plan=dict(new_training=False,source_training_outcome='budget_exhausted'),input_data=dict(patterns=patterns),presentation_protocol=dict(frequency_hz=2000,duration_seconds=2.,reset_policy='reset_per_trial'),calibration_spec=dict(protocol='fixed_from_prior_historical_same_matrix',threshold=q['threshold'],new_threshold_selection=False,source_catalog=q['catalog']),evaluation_spec=dict(criterion=job['criterion'],coverage_policy=job['coverage_policy'],new_negative_evaluation=phase=='third-pulse',new_positive_generalization=False),execution_policy=dict(native_memory_bytes=8*1024**3,native_wall_seconds=7200,automatic_retry=False),randomness_spec=dict(stochastic_source_declared=False));artifacts={key:artifact(key,value)for key,value in fields.items()};condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256']for k,v in artifacts.items()});condition.resolve({v['sha256']:v for v in artifacts.values()});assert ConditionSpec.loads(condition.dumps())==condition;write(directory/'condition.json',dict(condition=condition.to_object(),fingerprint=condition.fingerprint,artifacts=artifacts))
  policy=validate_policy(dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True));result=run_job('physical-model-evaluate',directory/'job.json',data,Path(q['runtime']['path']),directory/'run',7200,process_policy=policy,job_source_transport=TRANSPORT);assert result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified'];assert len(result['analysis']['metrics']['trials'])==len(patterns)
  for i in range(len(patterns)):
   obs=load(directory/'run/native'/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
  assert inspect(directory/'run/process/contained')['all_processes_closed']and file_record(data)==model_record
  if phase=='control':
   with trial_response_comparison(model,physical_data=True)as compare:comparisons=[compare(load(original/('trial-'+str(i)+'.json')),load(directory/'run/native'/('trial-'+str(i)+'.json')))for i in range(8)]
   write(directory/'comparisons.json',comparisons);assert all(r['response_preserved']for r in comparisons)
  loaded=load(directory/'run/process/loaded-files.json');folder=out/'actual-native-loaded-bytes';folder.mkdir(exist_ok=True)
  for r in loaded:
   assert file_record(Path(r['path']))==r;p=folder/r['sha256']
   if not p.exists():shutil.copyfile(r['path'],p)
   a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
  row=dict(phase=phase,observations=len(patterns),counts=result['analysis']['metrics']['pooled_counts'],frozen_model_verified=True);write(directory/'terminal.json',row);rows.append(row)
 assert _source_snapshot(Path(q['sdk']),'eab050bdaa969bc9fdfd36e0a4e6f33cad0e1c2c')==sdk_before;write(out/'sdk-after.json',sdk_before);after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after');write(out/'terminal.json',dict(execution='completed',validity='valid',rows=rows,observations=16,source_model=model_record,new_Train=False,new_calibration=False,heldout_negative_patterns=7,known_negative_controls=0,positive_target_previously_seen=True,full_primary_archival_pending=True,all_temporal_figures_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and all(not(out/phase/'run/process/contained/request.json').exists()or inspect(out/phase/'run/process/contained')['all_processes_closed']for phase in ['control','third-pulse']):registry.release(lease['token'],note='Fixed model control and predeclared second pulse evaluation closed')
