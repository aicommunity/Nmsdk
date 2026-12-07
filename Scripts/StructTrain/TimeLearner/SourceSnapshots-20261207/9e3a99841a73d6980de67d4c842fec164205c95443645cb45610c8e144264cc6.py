from pathlib import Path
import hashlib,json,sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-physical-DATA-tools-only-bb31';out=b/'jobs/windows-physical-projection-direct-bb33';control=b/'controls/windows-physical-projection-direct-bb33';op=b/'archives/physical-projection-bb34';assert not op.exists();op.mkdir(parents=True)
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
terminal=json.loads((out/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['physical_DATA1_prepared']
result=json.loads((out/'process-result.json').read_bytes());assert result['all_processes_closed']and result['execution']=='completed'
files={'projection/'+p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()}
files.update({'controls/request.json':control/'request.json'})
assert all(not p.is_symlink()and not p.is_junction()for p in files.values());assert sum(p.stat().st_size for p in files.values())<64*1024**2
package=create_native_bundle(files,op/'package',dictionary_bytes=32*1024**2,deduplicate_content=True);restored=restore_native_bundle(op/'package/bundle.json',op/'independently-restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==len(files)
model=json.loads((out/'model-data.json').read_bytes());limits=json.loads((out/'process/limits-after.json').read_bytes())
r=dict(kind='timelearner_actual_large_physical_projection_archive',schema_version=1,archive=str(op/'package/primary.tar.xz'),bundle=str(op/'package/bundle.json'),archive_bytes=package['archive_bytes'],expanded_bytes=package['expanded_bytes'],members=len(files),restored_members=restored['archive_members_verified'],archive_sha256=hashlib.sha256((op/'package/primary.tar.xz').read_bytes()).hexdigest(),bundle_sha256=hashlib.sha256((op/'package/bundle.json').read_bytes()).hexdigest(),model_sha256=terminal['projection']['output']['sha256'],model_bytes=terminal['projection']['output']['size'],source_bytes=671057982,source_boundary=model['source_boundary'],model_revision=model['model_revision'],parameters=model['parameters'],frequency_hz=model['configuration']['model']['frequency_hz'],wall_seconds=result['wall_seconds'],peak_job_memory_bytes=limits['peak_job_memory_bytes'],memory_limit_bytes=limits['memory_bytes'],complete_source_history_archived=False,native_import_verified=False,source_unchanged=True,source_Train_restarted=False,scientific_verdict=None)
(op/'record.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
