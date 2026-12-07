from pathlib import Path
import os,sys,json,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);B=Path(q['base'])
if q.get('prepare_actor'):
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 O=B/'readbacks'/(q['job_id']+'-source-preparation');O.mkdir();pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 lease=pool.reserve(q['job_id']+'-source-preparation',[dict(path=str(p),access=a)for p,a in [(Path(q['bootstrap_actor']),'read'),(C,'read'),(A,'write'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
 try:
  result=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C)
  assert result['commit']==q['actor_commit']
  write_json_record(O/'terminal.json',dict(execution='completed',source=result,new_Native_calls=0),output_root=O)
 finally:pool.release(lease['token'],note='Current primary collector source restored; its own publication reservation follows.')
os.execv(sys.executable,[sys.executable,'-B',str(A/'Scripts/StructTrain/TimeLearner/acceptance_primary.py'),str(C/'request.json')])
