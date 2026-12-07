from pathlib import Path
import sys,json,shutil,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,AR,D=map(Path,[q[k]for k in('base','actor','archive_root','data_root')]);O=B/'readbacks'/q['job_id'];W=Path('/home/user/TimeLearnerCadenceOutputs')/q['job_id'];K=D/'cache/timelearner'/q['job_id'];assert not O.exists()and not W.exists()and not K.exists();O.mkdir();W.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(A));log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.report_cache import publish
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'closed-cadence-data2-volume-20261201.sqlite3');lease=volume=None
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'] and shutil.disk_usage(B).free>=8*1024**3+256*1024**2
 before=_source_snapshot(A,q['actor_commit']);lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(AR,'read'),(O,'write'),(W,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=256*1024**2));volume=disk.reserve(q['job_id'],[dict(path=str(K),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2))
 catpath=Path(q['catalogue']['path']);assert file_record(catpath)==q['catalogue'];cat=json.loads(catpath.read_bytes());assert cat['members']==407 and cat['production_primary_audits_included']is True and cat['Soma_trials']==cat['LT_trials']==24
 P=W/'package';P.mkdir()
 for key,name in [('bundle','bundle.json'),('primary','primary.tar.xz')]:
  source=resolve(cat[key],AR,data_root=D);shutil.copyfile(source,P/name);r=file_record(P/name);assert r['sha256']==cat[key]['sha256']and r['size']==cat[key]['bytes']
 restored=W/'restored';proof=restore_native_bundle(P/'bundle.json',restored,compatibility=RETAIN_ALIASES);assert proof['archive_members_verified']==407
 manifests=[]
 for p in restored.rglob('*.json'):
  x=json.loads(p.read_bytes())
  if isinstance(x,dict)and x.get('kind')=='timelearner_scientific_trial_figures':
   assert len(x['figures'])==24;manifests.append(dict(file=file_record(p),figures=24))
 assert len(manifests)==2,manifests
 entries=[p.relative_to(restored).as_posix()for p in restored.rglob('*')if p.is_file()];indexes=[n for n in entries if n.endswith('index.html')];assert len(entries)==407 and len(indexes)>=2
 receipt=publish(restored,K,D,entries=entries,indexes=indexes,maximum_bytes=128*1024**2);assert _source_snapshot(A,q['actor_commit'])==before and file_record(catpath)==q['catalogue']
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_independent_restored_report_and_complete_cache',catalogue=q['catalogue'],restoration=proof,figure_manifests=manifests,cache=str(K),receipt=receipt,visual_QA_complete=False,new_Native_calls=0,new_Train=False),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,new_Train=False,no_automatic_retry=True),output_root=O);raise
finally:
 if volume:disk.release(volume['token'],note='Independent report restore/cache publication closed; no Native.')
 if lease:main.release(lease['token'],note='Closed independent report restore; original primary retained.')
