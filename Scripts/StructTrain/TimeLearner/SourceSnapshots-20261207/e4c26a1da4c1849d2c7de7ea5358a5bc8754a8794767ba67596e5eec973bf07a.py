from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,threading,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner import stock_gen_psi_coordinator as subject
from Scripts.StructTrain.TimeLearner.external_archive import resolve
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def load(p):return json.loads(Path(p).read_bytes())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and shutil.disk_usage(B).free>=16*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2));O.mkdir();write(O/'reservation.json',lease)
try:
 before=_source_snapshot(A,q['actor_commit']);write(O/'source-before.json',before)
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_stock_gen_psi_coordinator')
 def ids(s):
  for t in s:
   if isinstance(t,unittest.TestSuite):yield from ids(t)
   else:yield t.id()
 assert sorted(ids(suite))==q['expected_test_ids']
 with(O/'unittest.log').open('x',encoding='utf8')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 validation=dict(testsRun=result.testsRun,errors=len(result.errors),failures=len(result.failures),skipped=len(result.skipped),successful=result.wasSuccessful());write(O/'validation.json',validation);assert validation==dict(testsRun=len(q['expected_test_ids']),errors=0,failures=0,skipped=0,successful=True)
 archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'and shutil.disk_usage(archive).free>=16*1024**3
 c=subject.Coordinator.__new__(subject.Coordinator);c.q=dict(job_id=q['job_id']+'-real-CIFS',limits=dict(maximum_archive_new_bytes=1024**2,archive_min_free_bytes=16*1024**3));c.archive=archive;c.request_record=file_record(C/'request.json');c.guard=lambda:pool.heartbeat(lease['token'],ttl_seconds=600);c.mutex=threading.RLock();c.archive_references={};c.archive_published_bytes=0;c.archive_inflight_bytes=0;c.archive_started=None
 raw=(json.dumps(dict(kind='timelearner_generated_catalogue_administrative_validation',source_tool_commit=q['actor_commit'],new_native_model_calls=0,scientific_verdict=None),indent=2)+'\n').encode('utf8');path=archive/'staging'/(c.q['job_id']+'-root-placement-'+c.request_record['sha256'][:16]+'.json');assert not path.exists()
 with path.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 captured,reference=c._archive_generated_catalogue(path,raw);assert captured['sha256']==hashlib.sha256(raw).hexdigest()and resolve(reference,archive).read_bytes()==raw and path.read_bytes()==raw
 write(O/'real-CIFS-validation.json',dict(reference=reference,captured=captured,capture_attempts=c.generated_catalogue_capture_attempts,known_bytes_verified=True,new_native_model_calls=0,Root_release_attempted=False))
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'source-after.json',before);write(O/'terminal.json',dict(execution='completed',validation=validation,real_CIFS_validation=True,source_unchanged=True,new_native_model_calls=0,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0));raise
finally:pool.release(lease['token'],note='Coordinator publication contracts and byte-known generated-catalogue readback ended; no model execution.')
