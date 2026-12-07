from pathlib import Path
import json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.frozen_physical_foil_study import declare_job,condition
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
lease=registry=None;child=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before);nas=Path(q['archive_root']);data=Path(q['data_root']);assert load(data/'data.root.json')['storage_id']==q['storage_id']
 cache=data/'cache/timelearner'/q['run_id'];assert cache.parent.resolve()==cache.parent and not cache.exists()and shutil.disk_usage(data).free>q['minimum_data_free_bytes']+q['maximum_data_output_bytes'];cache.mkdir()
 os.environ.update(MPLCONFIGDIR=str(cache/'mplconfig'),XDG_CACHE_HOME=str(cache/'xdg'),PYTHONDONTWRITEBYTECODE='1')
 import matplotlib
 matplotlib.use('Agg');assert matplotlib.get_backend().lower()=='agg';write(out/'renderer-preflight.json',dict(python=sys.executable,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))
 write(out/'root-admission.json',dict(free_bytes=shutil.disk_usage(out).free,minimum_free_bytes=q['minimum_root_free_bytes'],maximum_metadata_bytes=q['maximum_root_output_bytes'],all_bulk_data_on_Data2=True));assert shutil.disk_usage(out).free>q['minimum_root_free_bytes']+q['maximum_root_output_bytes'],'Elder_root_metadata_admission'
 registry=Reservations.open_existing(Path(q['registry']));lease=registry.reserve(q['run_id'],[dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write')]],ttl_seconds=14400,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=q['maximum_root_output_bytes']));write(out/'reservation.json',lease)
 write(out/'two-device-budgets.json',dict(root=dict(path=str(out),minimum_free_bytes=q['minimum_root_free_bytes'],maximum_output_bytes=q['maximum_root_output_bytes']),Data2=dict(path=str(cache),storage_id=q['storage_id'],minimum_free_bytes=q['minimum_data_free_bytes'],maximum_output_bytes=q['maximum_data_output_bytes']),local_scalar_ledger_does_not_cover_SMB=True))
 catalog=load(resolve(q['primary_catalog'],nas));bundle_path=resolve(catalog['objects']['bundle.json'],nas);archive=resolve(catalog['objects']['primary.tar.xz'],nas);bundle=load(bundle_path);assert catalog['members']==176 and catalog['expanded_bytes']==335671535 and catalog['restore_policy']==ALIAS_ADAPTER
 inclusion=verify_pipeline_archive(archive,bundle,maximum_bytes=q['maximum_data_output_bytes'],compatibility=ALIAS_ADAPTER);write(out/'primary-inclusion.json',inclusion)
 stage=out/'staged';stage.mkdir();(stage/'bundle.json').write_bytes(bundle_path.read_bytes());(stage/'primary.tar.xz').symlink_to(archive);restored=cache/'restored';restoration=restore_native_bundle(stage/'bundle.json',restored,compatibility=ALIAS_ADAPTER);assert restoration['archive_members_verified']==catalog['members']and not restoration['source_archive_modified'];write(out/'restoration.json',restoration)
 run=restored/'study/run';reaudit=audit_run_manifest(run/'run-manifest.json');assert reaudit['run_evidence_consistent'];write(out/'production-reaudit.json',reaudit);manifest=load(run/'run-manifest.json');metrics=manifest['analysis']['metrics'];terminal=load(restored/'study/terminal.json');assert metrics['pooled_counts']==terminal['counts']==catalog['counts']and metrics['validity']=='valid'and metrics['data_only']and manifest['analysis']['frozen_model_verified']
 ref=load(resolve(q['source_reference'],nas));model=load(run/manifest['source_package_path']);original=dict(ref['job_template'],source_model_data=load(resolve(ref['model_data'],nas)));assert original['source_model_data']==model
 original['sha256']=sha(original)
 declaration=load(restored/'study-controls/declaration.json');job,design=declare_job(original,declaration['run_id'],holdout_protocol=declaration['protocol_document']);binding=condition(job,design,load(restored/'study-controls/runtime.json'),declaration);assert job==load(run/'input/job.json')and binding['condition_fingerprint']==declaration['condition_fingerprint']==catalog['condition_fingerprint']
 observations=[load(run/'native'/f'trial-{i}.json')for i in range(8)];target=next(o for o in observations if o['label']=='target');assert observations[5]is target
 old_target=next(load(resolve(r,nas))for r in ref['observations'].values()if load(resolve(r,nas))['label']=='target')
 with trial_response_comparison(model,physical_data=True)as compare:comparison=compare(old_target,target)
 assert comparison==terminal['target_control_comparison']and comparison['response_preserved'];write(out/'target-response-comparison.json',comparison)
 loaded=load(restored/'publisher/all-owned-loaded-files.json')
 for role,records in loaded.items():
  for r in records:assert bundle['members']['actual-loaded-bytes/'+r['sha256']]==dict(bytes=r['size'],sha256=r['sha256'])
 controls={};verified=out/'verified-control-Git';verified.mkdir()
 for role,row in catalog['frozen_control_Git'].items():
  repository=verified/role;repository.mkdir();cb=restored/'control-Git-bundles'/(role+'.bundle')
  for args in [('init',),('config','gc.auto','0'),('config','maintenance.auto','false'),('bundle','verify',str(cb)),('fetch','--no-recurse-submodules',str(cb),'HEAD:refs/heads/captured'),('fsck','--full')]:subprocess.run(['git','-C',str(repository),*args],check=True,capture_output=True)
  assert subprocess.check_output(['git','-C',str(repository),'rev-parse','captured']).decode().strip()==row['commit'];names=subprocess.check_output(['git','-C',str(repository),'ls-tree','-r','--name-only','captured']).decode().splitlines();assert len(names)==row['files']
  for n in names:assert(restored/'control-Git-files'/role/n).read_bytes()==subprocess.check_output(['git','-C',str(repository),'cat-file','blob','captured:'+n])
  controls[role]=dict(commit=row['commit'],tracked_files=len(names),bundle_import_fsck_and_frozen_bytes_equal=True)
 original_hashes={t['pattern_hash']for t in original['trials']};new_hashes={t['pattern_hash']for t in job['trials']if t['label']=='foil'};assert len(new_hashes)==7 and not(new_hashes&original_hashes)
 reader=dict(execution='completed',validity='valid',members=catalog['members'],expanded_bytes=catalog['expanded_bytes'],complete_production_manifest_reaudit=True,counts=metrics['pooled_counts'],original_unique_negative_hashes=len({t['pattern_hash']for t in original['trials']if t['label']=='foil'}),new_unique_negative_hashes=7,disjoint_negative_hashes_verified=True,target_position=5,target_complete_response_preserved=True,control_Git=controls,actual_loaded_file_counts={k:len(v)for k,v in loaded.items()},source_archive_not_modified=True,new_native_execution=False,independence_scope=catalog['independence_scope'],scientific_verdict=None);write(out/'reader-report.json',reader)
 executable=Path(sys.executable).resolve();runtime=dict(schema_version=2,source_closure=dict(kind='owned_python_metadata_projection',root=q['actor_commit'],full_SDK_verified=False),executable=file_record(executable),app_ini=file_record(c/'request.json'),compiler=file_record(executable),resolved_libraries=resolved_libraries(executable),loaded_process_files=None,loader_environment={},build_flags=dict(role='recorded-data Matplotlib renderer',compiler_field_is_Python=True));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'renderer-runtime.json',runtime);last=[0.]
 def monitor(_=None):
  if time.monotonic()-last[0]<2:return
  last[0]=time.monotonic();registry.heartbeat(lease['token'],ttl_seconds=14400);assert shutil.disk_usage(out).free>q['minimum_root_free_bytes']and _allocated_output_bytes(out)<q['maximum_root_output_bytes'];assert shutil.disk_usage(cache).free>q['minimum_data_free_bytes']and _allocated_output_bytes(cache)<q['maximum_data_output_bytes']
 figures=cache/'figures';child=out/'renderer/contained';result=execute(runtime,['-B','-m','Scripts.StructTrain.TimeLearner.physical_data_visual_report','--manifest',str(run/'run-manifest.json'),'--output',str(figures),'--python-source',str(actor),'--archived-source','--compact-views'],actor,out/'renderer',10800,memory_bytes=3*1024**3,tasks=128,monitor=monitor);write(out/'renderer-result.json',result);assert result['execution']=='completed'and result['all_processes_closed']
 report=load(figures/'report.json');assert report['counts']==metrics['pooled_counts']and report['trial_count']==8 and report['all_patterns_and_somas_rendered']and report['native_input_overlay']and report['full_observation_windows']and not report['downsampling']and report['time_view_policy']=='full-window-and-measured-peak-details';assert _source_snapshot(actor,q['actor_commit'])==before;write(out/'source-after.json',before)
 files={p.relative_to(out).as_posix():p for p in out.rglob('*.json')if p.is_file()and not p.is_relative_to(verified)};files.update({'worker.py':c/'worker.py','request.json':c/'request.json'});cb=out/'reader-controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(cb),'HEAD'],check=True,capture_output=True);files['reader-controls.bundle']=cb
 for p in figures.rglob('*'):
  if p.is_file():files['figures/'+p.relative_to(figures).as_posix()]=p
 packed=create_native_bundle(files,cache/'reader-and-gallery-packed',dictionary_bytes=8*1024**2,deduplicate_content=True);monitor();cat=dict(kind='independent_new_negative_holdout_reader_and_full_temporal_gallery',schema_version=1,source_primary=q['primary_catalog'],reader=reader,report=dict(report=file_record(figures/'report.json'),trial_count=8,soma_count=report['soma_count'],full_windows=True,input_overlay=True,downsampling=False,time_view_policy=report['time_view_policy']),objects={n:store(cache/'reader-and-gallery-packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],manual_visual_review_complete=False,new_native_execution=False,scientific_verdict=None)
 target_catalog=nas/q['catalog'];assert not target_catalog.exists();write(target_catalog,cat);assert restored.name=='restored'and restored.parent.resolve()==cache.resolve()and cache.parent.resolve()==(data/'cache/timelearner').resolve();shutil.rmtree(restored)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=store(target_catalog,nas),catalog_path=str(target_catalog),all_primary_members_verified=catalog['members'],counts=metrics['pooled_counts'],recorded_data_gallery=str(figures),temporary_raw_restore_removed=True,manual_visual_review_complete=False,new_native_execution=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None and(child is None or not(child/'request.json').exists()or inspect(child)['all_processes_closed']):registry.release(lease['token'],note='Independent new-negative reader and recorded-data renderer closed; no model rerun')
