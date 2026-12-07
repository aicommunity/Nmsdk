from pathlib import Path
import sys,json,threading,traceback
B=Path(CFG['base']);O=Path(CFG['output']);A=Path(CFG['actor']);AR=Path(CFG['archive']);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.migrated_source_retirement import retire_members
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
stop=threading.Event();lease=None;t=None;reg=None
if sys.platform!='win32':
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 reg=Reservations.open_existing(B/'resource-reservations.sqlite3');resources=[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')]+[dict(path=g['root'],access='write')for g in CFG['groups']]
 if CFG['host']=='12':resources.append(dict(path=str(B/'maintenance/PostMigrationClosure-20261207-a1/post-delete-restore-a1'),access='write'))
 lease=reg.reserve(CFG['job'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2))
 def beat():
  while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
 t=threading.Thread(target=beat,daemon=True);t.start()
try:
 ar.resolve(CFG['proof_reference'],AR);groups=list(CFG['groups'])
 if CFG['host']=='12':
  P=B/'maintenance/PostMigrationClosure-20261207-a1/post-delete-restore-a1';restored=json.loads((P/'result.json').read_bytes())
  for row in restored['results']:
   refs=row['restoration']['location']['package_files'];idx=json.loads(ar.resolve(refs['bundle/bundle.json'],AR).read_bytes());groups.append(dict(root=str(P/('host-'+row['host'])/'expanded'),members=idx['members']));groups.append(dict(root=str(P/('host-'+row['host'])/'package'),members={n:dict(bytes=r['bytes'],sha256=r['sha256'])for n,r in refs.items()}))
 results=[]
 for i,g in enumerate(groups):
  root=Path(g['root']);assert root.resolve().is_relative_to((B/'maintenance/PostMigrationClosure-20261207-a1').resolve());members={'cache/'+n:r for n,r in g['members'].items()};r=retire_members(roots={'cache':str(root)},members=members,allowed_roots=[B/'maintenance/PostMigrationClosure-20261207-a1'],journal=O/('cache-'+str(i)+'.jsonl'),is_tracked=lambda _:False,preserved_sources=frozenset(CFG['preserved_sources']),external_source_exemptions=frozenset(CFG['external_exemptions']));assert not r['retained'],r;results.append(dict(root=str(root),**r))
 write_json_record(O/'result.json',dict(kind='TimeLearner_verified_disposable_cache_retirement',host=CFG['host'],results=results,authoritative_proof=CFG['proof_reference'],original_experiment_sources_touched=False),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:
 stop.set()
 if t:t.join(15)
 if lease:reg.release(lease['token'],note='Disposable verification cache retirement closed')
