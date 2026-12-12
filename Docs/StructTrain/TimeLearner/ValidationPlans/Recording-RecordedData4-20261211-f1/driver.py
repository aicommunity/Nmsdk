import sys,os,json,threading,shutil,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path('/home/user/Nmsdk-experiments');source=Path(q['python_source']);inputs=Path(q['input_root']);archive=Path(q['archive_root']);out=base/'readbacks'/q['job_id'];assert not out.exists()
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest,_artifact_files
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_inventory
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
assert json.loads((inputs/'terminal.json').read_bytes())['execution']=='completed'
assert inspect(base/'controls'/inputs.name/'process')['all_processes_closed']
assert os.sched_getaffinity(0)==set(q['scheduling']['cpu_affinity']) and os.getpriority(os.PRIO_PROCESS,0)==q['scheduling']['nice']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((source,'read'),(control,'read'),(inputs,'read'),(out,'write'))],ttl_seconds=2400,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_new_bytes']))
end=threading.Event();errors=[];vlease=None;accepted=False

def write(name,value):
 with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def guard():
 assert not errors,errors
 assert _allocated_output_bytes(out)<q['maximum_new_bytes'],'recorded_restore_output_budget'
 for p in (base,archive):assert shutil.disk_usage(p).free>=q['minimum_free_bytes'],'recorded_restore_disk_floor'
def watch():
 while not end.wait(5):
  try:
   registry.heartbeat(lease['token'],ttl_seconds=2400)
   if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=2400)
   guard()
  except BaseException as error:
   errors.append(str(error));return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=watch,daemon=True);thread.start()
 before=source_closure(source);assert before['root']['head']==q['source_commit'];guard()
 roots={model+'-'+fmt:inputs/(model+'-'+fmt) for model in ('Classic','Branch') for fmt in ('legacy','nmrec')}
 original={}
 for label,p in roots.items():original[label]=audit_run_manifest(p/'run-manifest.json')
 write('source-audits.json',original)
 captured=tree_primary_bundle.create(roots,out/'captured',maximum_files=10000,maximum_bytes=256*1024**2,allow_internal_file_aliases=True)
 guard();paths={'primary.tar.xz':out/'captured/bundle/primary.tar.xz','bundle.json':out/'captured/bundle/bundle.json','result.json':out/'captured/result.json'}
 assert sum(p.stat().st_size for p in paths.values())<=q['maximum_archive_bytes'],'recorded_archive_budget'
 vlease=volume.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=2400,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 refs={name:external_archive.store(p,archive) for name,p in paths.items()};write('Data4-references.json',refs)
 volume.release(vlease['token'],note='Closed RunManifest6 bundle objects published and SHA readback checked');vlease=None
 cache=out/'archive-cache';(cache/'bundle').mkdir(parents=True)
 for name,ref in refs.items():
  target=cache/name if name=='result.json' else cache/'bundle'/name
  external_archive.materialize(ref,target,archive)
  first=file_record(target);assert file_record(target)==first and first['sha256']==ref['sha256'] and first['size']==ref['bytes']
 restored=tree_primary_bundle.restore(cache/'result.json',out/'restored',restore_links=True);write('restore.json',restored)
 records={};manifests={};audits={}
 for label in roots:
  root=out/'restored'/label
  audits[label]=audit_run_manifest(root/'run-manifest.json');assert audits[label]==original[label]
  for p in _artifact_files(root):
   name=label+'/'+p.relative_to(root).as_posix();r=file_record(p);records[name]=dict(bytes=r['size'],sha256=r['sha256'])
   if p.name=='run-manifest.json':manifests[name]=p.read_bytes()
 included=verify_packaged_run_inventory(records,manifests);assert included['run_snapshots_verified']==4
 write('restored-audits.json',dict(audits=audits,inclusion=included))
 os.environ.update(MPLCONFIGDIR=str(out/'mplconfig'),TMPDIR=str(out/'tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');(out/'tmp').mkdir()
 from Scripts.StructTrain.TimeLearner.calibration_transaction_reports import render_calibration_run
 from Scripts.StructTrain.TimeLearner.recording_storage_stats import measure_container
 plots=[];storage=[]
 for model in ('Classic','Branch'):
  root=out/'restored'/(model+'-nmrec');target=out/('plots-'+model)
  result=render_calibration_run(root/'run-manifest.json',target);assert not list(target.rglob('*.csv')),'recorded_restore_automatic_csv'
  images=[file_record(p) for p in sorted(target.rglob('*.png'))];assert images
  plots.append(dict(model=model,result=result,pngs=images,visual_acceptance_complete=False))
  storage.append(dict(model=model,container=measure_container(root/'native/recording.nmrec')));guard()
 assert source_closure(source)==before and file_record(Path(__file__))['sha256']==q['driver_sha256'];guard()
 write('result.json',dict(execution='completed',run_manifests=4,scorers_equal=True,restore=restored,archive_references=refs,plots=plots,storage=storage,visual_acceptance_complete=False,native_execution=False,scope='published RunManifest6 calibration A/B restore and reanalysis; not complete R1-R4 release',full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:volume.release(vlease['token'],note='Owned Data4 operation closed; failed attempt retained')
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None))
 registry.release(lease['token'],note='Owned synchronous recorded restore and plotting finished')
