from pathlib import Path
import sys,os,json,hashlib,unittest,traceback,multiprocessing

def run():
 C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
 def write(n,v):
  with(O/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2)
 for r in q['source_files']:
  raw=(C/r['path']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 sys.path.insert(0,str(C/'source'))
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
 try:
  lease=pool.reserve(q['job_id'],[dict(path=str(C),access='read'),dict(path=str(O),access='write')],ttl_seconds=300,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));write('reservation.json',lease)
  suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_idle_capacity_resize');result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);assert not multiprocessing.active_children()
  report=dict(execution='completed',testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),source_root_commit=q['source_root_commit'],source_files=q['source_files'],new_Native_calls=0,production_worker_capacities_changed=False,scientific_verdict=None);write('result.json',report)
  assert result.testsRun==5 and result.wasSuccessful()and not result.skipped
  write('terminal.json',dict(report,validity='valid_idle_capacity_resize_contracts'))
 except BaseException as e:
  write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
 finally:
  if lease and not multiprocessing.active_children():pool.release(lease['token'],note='metadata API tests ended; all test children joined')

if __name__=='__main__':run()
