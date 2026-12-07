from pathlib import Path
import json,os,sys,hashlib,traceback,unittest,subprocess,shutil
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());actor=Path(q['actor']);sys.path.insert(0,str(actor));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def sdk_snapshot():
 root=Path(q['sdk']);heads={}
 for name in ['.','Libraries/Nmsdk-PulseLib','Rdk','Bin']:
  p=root/name;heads[name]=dict(HEAD=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD']).decode().strip(),status=subprocess.check_output(['git','-C',str(p),'status','--porcelain','--ignore-submodules=all']).decode())
 assert all(not v['status']for v in heads.values());return heads
def own_loaded(label):
 rows=[];dest=out/'actual-reader-loaded-bytes';dest.mkdir(exist_ok=True);paths=set()
 for line in Path('/proc/self/maps').read_text().splitlines():
  fields=line.split(maxsplit=5)
  if len(fields)==6 and fields[5].startswith('/'):
   p=Path(fields[5]).resolve(strict=True)
   if p in paths:continue
   paths.add(p)
   with p.open('rb')as stream:magic=stream.read(4)
   if magic!=b'\x7fELF':continue
   record=file_record(p);raw=p.read_bytes();assert len(raw)==record['size']and hashlib.sha256(raw).hexdigest()==record['sha256'];target=dest/record['sha256']
   if not target.exists():target.write_bytes(raw)
   rows.append(record)
 write(out/(label+'-loaded-files.json'),rows)
registry=lease=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before);sdk_before=sdk_snapshot();write(out/'sdk-before.json',sdk_before);own_loaded('before')
 assert sdk_before['.']['HEAD']==q['sdk_commit']and file_record(Path(q['runtime']['path']))==q['runtime']
 fixture=Path(q['fixtures']);index=load(fixture/'index.json');assert file_record(fixture/'index.json')==q['fixture_index'];os.environ['TIMELEARNER_LINUX_DATA_OWNER_FIXTURES']=str(fixture)
 registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3');runtime=load(Path(q['runtime']['path']));lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(actor,'read'),(Path(q['sdk']),'read'),(c,'read'),(fixture,'read'),(Path(runtime['executable']['path']).parent,'read'),(out,'write')]],ttl_seconds=12000,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=2*1024**3));write(out/'reservation.json',lease)
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_actual_linux_DATA_owner');result=unittest.TextTestRunner(verbosity=2).run(suite);tests=dict(tests_run=result.testsRun,failures=[dict(id=t.id(),traceback=e)for t,e in result.failures],errors=[dict(id=t.id(),traceback=e)for t,e in result.errors],skipped=[dict(id=t.id(),reason=e)for t,e in result.skipped]);write(out/'unit-tests.json',tests);assert result.wasSuccessful()and result.testsRun==4 and not result.skipped
 rows=[]
 for topology in ['Classic','Branch']:
  data=Path(index['models'][topology]['path']);assert file_record(data)==index['models'][topology];model=load(data);p=dict(q=dict(job_id=q['job_id']+'-'+topology.lower(),patterns=q['patterns']));job=job_for(p,'baseline',model);directory=out/topology;directory.mkdir();write(directory/'job.json',job)
  policy=validate_policy(dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True));run=run_job('physical-model-evaluate',directory/'job.json',data,Path(q['runtime']['path']),directory/'run',5400,process_policy=policy,job_source_transport=TRANSPORT)
  assert run['execution']=='completed'and run['validity']=='valid'and run['analysis']['frozen_model_verified'];metrics=run['analysis']['metrics'];assert metrics['validity']=='valid'and len(metrics['trials'])==8
  comparisons=[]
  with trial_response_comparison(model,physical_data=True)as compare:
   for i in range(8):
    original=load(fixture/topology/('trial-'+str(i)+'.json'));observed=load(directory/'run/native'/('trial-'+str(i)+'.json'));assert observed['complete']and observed['valid']and not observed['censored']and len(observed['samples'])==4001;comparisons.append(compare(original,observed))
  write(directory/'comparison.json',comparisons)
  loaded=load(directory/'run/process/loaded-files.json');dest=out/'actual-native-loaded-bytes';dest.mkdir(exist_ok=True)
  for r in loaded:
   assert file_record(Path(r['path']))==r;raw=Path(r['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];target=dest/r['sha256']
   if not target.exists():target.write_bytes(raw)
  assert inspect(directory/'run/process/contained')['all_processes_closed']and file_record(data)==index['models'][topology]
  rows.append(dict(topology=topology,owner_class=job['owner_class'],observations=8,counts=metrics['pooled_counts'],all_full_responses_preserved=all(r['response_preserved']for r in comparisons),model=index['models'][topology],loaded_files=len(loaded)))
  write(directory/'terminal.json',rows[-1]);assert rows[-1]['all_full_responses_preserved']
 after=_source_snapshot(actor,q['actor_commit']);assert before==after;write(out/'source-after.json',after);sdk_after=sdk_snapshot();assert sdk_before==sdk_after;write(out/'sdk-after.json',sdk_after);own_loaded('after')
 write(out/'terminal.json',dict(execution='completed',validity='valid',unit_tests=tests,rows=rows,observations=16,all_full_responses_preserved=True,new_Train=False,new_calibration=False,source_training_outcomes_remain_unfinished=True,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and all(not(out/t/'run/process/contained/request.json').exists()or inspect(out/t/'run/process/contained')['all_processes_closed']for t in ['Classic','Branch']):registry.release(lease['token'],note='Owner-correction validation and replay closed; no Train or calibration authority created')
