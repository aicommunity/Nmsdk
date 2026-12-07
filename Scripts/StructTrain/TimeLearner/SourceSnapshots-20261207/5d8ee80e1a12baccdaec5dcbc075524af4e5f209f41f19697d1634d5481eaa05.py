from pathlib import Path
import os,sys,json,shutil,subprocess,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];allowed=Path('/home/user/TimeLearnerCadenceOutputs');items=[];old_free=shutil.disk_usage(B).free
for name in q['closed_cache_jobs']:
 Q=B/'requests'/name/'request.json';old=json.loads(Q.read_bytes());P=Path(old['source_root']);source_job=old['source_job'];receipt=json.loads((B/'readbacks'/name/'terminal.json').read_bytes());K=Path(receipt['cache']);assert P==allowed/source_job and P.resolve(strict=True)==P and P.parent==allowed and not P.is_symlink()and K.is_relative_to(Path(q['data'])/'cache/timelearner')
 assert file_record(K/'cache.json')==receipt['receipt'];cache=json.loads((K/'cache.json').read_bytes());assert cache['full_destination_read_passes']==2 and cache['all_local_file_links_resolve']is True and cache['source_root']==str(P)
 assert 'MainPID=0' in subprocess.check_output(['systemctl','--user','show','tl-'+source_job+'.service','-p','MainPID'],text=True)
 terminal=json.loads((B/'readbacks'/source_job/'terminal.json').read_bytes());assert terminal['validity']=='valid'and terminal['observations']in(8,16)
 items.append((P,K,cache,receipt))
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(Path(q['actor']),'read'),(C,'read'),(O,'write')]+[(p,'write')for p,_,_,_ in items]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**2))
try:
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);events=[]
 for P,K,cache,receipt in items:
  assert all(not p.is_symlink()for p in P.rglob('*'));files={p.relative_to(P).as_posix():p for p in P.rglob('*')if p.is_file()};assert set(files)==set(cache['files'])
  for name,p in files.items():
   expected=cache['files'][name]
   for path in[p,K/name]:
    record=file_record(path);assert dict(bytes=record['size'],sha256=record['sha256'])==expected,(str(path),'confirmed duplicate bytes changed')
  pool.heartbeat(lease['token'],ttl_seconds=1200);assert P.parent==allowed and P.resolve(strict=True).parent==allowed
  events.append(dict(retired=str(P),verified_complete_cache=str(K),cache_receipt=receipt['receipt'],files=len(files),expanded_bytes=sum(r['bytes']for r in cache['files'].values()),canonical_primary_not_modified=True))
 for P,_,_,_ in items:shutil.rmtree(P)
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before
 write_json_record(O/'terminal.json',dict(execution='completed',confirmed_derived_duplicates_only=True,events=events,free_before=old_free,free_after=shutil.disk_usage(B).free,source_Native_data_deleted=False,new_Native_calls=0,new_Train=False),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True),output_root=O);raise
finally:pool.release(lease['token'],note='Only four byte-verified fresh derived renderer duplicates retired; complete caches and original archives remain.')
