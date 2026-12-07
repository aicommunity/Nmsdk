from pathlib import Path
import sys,json,hashlib,importlib.util,unittest,traceback,os
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
A=Path(q['actor']);B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
pool=lease=None
try:
 assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
 assert hashlib.sha256((C/'restore.py').read_bytes()).hexdigest()==q['restore_sha256']
 spec=importlib.util.spec_from_file_location('declared_restore',C/'restore.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 projection=json.loads((C/'projection.json').read_bytes());restored=mod.restore_repository(A,projection,C)
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 before=_source_snapshot(A,q['actor_commit'])
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(O,'write')]],demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=128*1024**2),ttl_seconds=1200)
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_inhibition_modes')
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 tested=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
 assert result.wasSuccessful() and tested==dict(testsRun=8,failures=0,errors=0,skipped=0),tested
 assert _source_snapshot(A,q['actor_commit'])==before
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid',declaration_tests=tested,source=restored,Native_calls=0,scientific_verdict=None),output_root=O)
except BaseException as e:
 (O/'failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True),ensure_ascii=False,indent=2),'utf8');raise
finally:
 if lease is not None:pool.release(lease['token'],note='Finite8 production declaration checks ended; no Native')
