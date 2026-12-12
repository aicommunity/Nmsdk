import sys,json,time,cProfile,pstats,io,threading,shutil,traceback
from pathlib import Path
c=Path(__file__).parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['python_source']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
b=Path('/home/user/Nmsdk-experiments');out=b/'readbacks'/q['job_id'];assert not out.exists()
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((source,'read'),(c,'read'),(Path(q['input_root']),'read'),(out,'write'))],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=32*1024**2))
end=threading.Event();errors=[];accepted=False
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
def guard():
 assert not errors and _allocated_output_bytes(out)<24*1024**2 and shutil.disk_usage(b).free>=16*1024**3
def beat():
 while not end.wait(3):
  try:registry.heartbeat(lease['token'],ttl_seconds=600);guard()
  except BaseException as e:errors.append(str(e));return
def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2)
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=beat,daemon=True);thread.start();before=source_closure(source);assert before['root']['head']==q['source_commit']
 rows=[]
 for fmt in ('legacy','nmrec'):
  path=Path(q['input_root'])/('pair-3-'+fmt)/'run-manifest.json';prof=cProfile.Profile();at=time.monotonic();prof.enable();result=audit_run_manifest(path);prof.disable();elapsed=time.monotonic()-at
  stream=io.StringIO();pstats.Stats(prof,stream=stream).sort_stats('cumulative').print_stats(70)
  (out/(fmt+'-profile.txt')).write_text(stream.getvalue());prof.dump_stats(str(out/(fmt+'.prof')));rows.append(dict(format=fmt,seconds=elapsed,result=result));guard()
 assert source_closure(source)==before;guard();write('result.json',dict(rows=rows,scientific_verdict=None,full_R1_R4_acceptance=False));accepted=True
except BaseException as e:
 write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 write('terminal.json',dict(execution='completed' if accepted else 'failed',scientific_verdict=None,full_R1_R4_acceptance=False));registry.release(lease['token'],note='Owned read-only profiling finished')
