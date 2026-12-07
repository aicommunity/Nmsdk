from pathlib import Path
import sys,json,shutil,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,AR,D=map(Path,[q[k]for k in('base','actor','archive_root','data_root')]);O=B/'readbacks'/q['job_id'];W=Path(q['verified_restoration_source']);K=D/'cache/timelearner'/q['job_id'];assert not O.exists()and W.is_dir()and not K.exists();O.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(A));log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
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
 before=_source_snapshot(A,q['actor_commit']);lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(AR,'read'),(O,'write'),(W,'read')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=256*1024**2));volume=disk.reserve(q['job_id'],[dict(path=str(K),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2))
 catpath=Path(q['catalogue']['path']);assert file_record(catpath)==q['catalogue'];cat=json.loads(catpath.read_bytes());assert cat['members']==407 and cat['production_primary_audits_included']is True and cat['Soma_trials']==cat['LT_trials']==24
 P=W/'package';bundle=json.loads((P/'bundle.json').read_bytes());assert file_record(P/'bundle.json')['sha256']==cat['bundle']['sha256']
 restored=W/'restored'
 from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
 declarations=[dict(root=str(restored),relative_path=n,expected_bytes=r['bytes'],expected_sha256=r['sha256'])for n,r in bundle['members'].items()];verify_closed_namespace(restored,declarations,{})
 proof=dict(kind='independent_closed_restoration_full_rehash',archive_members_verified=len(declarations),source_archive_modified=False,scientific_verdict=None);assert len(declarations)==407
 p=restored/'report/figures/manifest.json';soma=json.loads(p.read_bytes());assert soma['kind']=='timelearner_scientific_trial_figures'and len(soma['figures'])==24
 manifests=[dict(file=file_record(p),figures=24,channel='soma')]
 for phase in ['baseline','confirmation','frozen-test']:
  p=restored/'report'/('LT-branch-rs-con-'+phase+'.json');x=json.loads(p.read_bytes());assert x['kind']=='native_lt_decision_plot_views'and x['declared_trial_count']==len(x['trials'])==8 and x['all_declared_trials_rendered']is True and x['all_observations_complete']is True and not x['unavailable_trials']
  for trial in x['trials']:
   assert trial['observation_complete']is True and trial['observation_valid']is True
   folder=p.with_suffix('')/trial['folder'];assert folder.is_dir()
   for view in trial['views']:
    assert all((folder/name).is_file()for name in view['files'])
  manifests.append(dict(file=file_record(p),figures=8,channel='lt_potential',phase=phase))
 entries=[p.relative_to(restored).as_posix()for p in restored.rglob('*')if p.is_file()];indexes=[n for n in entries if n.endswith('index.html')];assert len(entries)==407 and len(indexes)>=2
 receipt=publish(restored,K,D,entries=entries,indexes=indexes,maximum_bytes=128*1024**2);assert _source_snapshot(A,q['actor_commit'])==before and file_record(catpath)==q['catalogue'];verify_closed_namespace(restored,declarations,{})
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_independent_restored_report_and_complete_cache',catalogue=q['catalogue'],restoration=proof,figure_manifests=manifests,cache=str(K),receipt=receipt,visual_QA_complete=False,new_Native_calls=0,new_Train=False),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,new_Train=False,no_automatic_retry=True),output_root=O);raise
finally:
 if volume:disk.release(volume['token'],note='Independent report restore/cache publication closed; no Native.')
 if lease:main.release(lease['token'],note='Closed independent report restore; original primary retained.')
