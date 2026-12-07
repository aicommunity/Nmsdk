from pathlib import Path
import datetime,io,json,os,sys,unittest,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);M=B/'readbacks'/(q['job_id']+'-gate');V=Path(q['data']);scratch=V/'cache/timelearner'/(q['job_id']+'-metadata-gate');A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert not M.exists()and not scratch.exists()and file_record(C/'gate-worker.py')['sha256']==q['gate_worker_sha256'];assert json.loads((V/'data.root.json').read_bytes())['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');lease=pool.reserve(q['job_id']+'-gate',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(M,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));M.mkdir();vol=None
try:
 vol=volume.reserve(q['job_id']+'-gate-shared',[dict(path=str(scratch),access='write')],ttl_seconds=900,demands=dict(disk_bytes=4*1024**2));scratch.mkdir();stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_generated_metadata');r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=r.testsRun,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),successful=r.wasSuccessful(),log=stream.getvalue());write_json_record(M/'unit-tests.json',tests,output_root=M);assert tests['successful']and tests['testsRun']==14 and not tests['skipped'];rows=[]
 for index in range(16):
  p=scratch/('case-'+str(index)+'.json');value=dict(kind='timelearner_generated_metadata_CIFS_control',index=index,counts=dict(TP=1,FP=1,FN=0,TN=6),payload=('проверка метаданных '*512));receipt=write_json_record(p,value,output_root=scratch);assert json.loads(p.read_bytes())==value and receipt['file']==file_record(p);rows.append(receipt);pool.heartbeat(lease['token'],ttl_seconds=900);volume.heartbeat(vol['token'],ttl_seconds=900)
 assert _source_snapshot(A,q['actor_commit'])==before;write_json_record(M/'terminal.json',dict(execution='completed',unit_tests=tests,real_CIFS_files=16,CIFS_receipts=rows,maximum_strict_capture_attempts=max(r['strict_capture_attempts']for r in rows),new_native_model_calls=0,source_unchanged=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()),output_root=M)
except BaseException as e:
 with(M/'failure.json').open('x')as f:json.dump(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),new_native_model_calls=0),f)
 raise
finally:
 if vol:volume.release(vol['token'],note='Finite new-only CIFS JSON controls closed; no Native model calls.')
 pool.release(lease['token'],note='Generated metadata14 tests and16 real CIFS files gate complete or failed without Native.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'continue-worker.py')])
