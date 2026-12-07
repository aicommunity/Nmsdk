from pathlib import Path
import ctypes as C,json,sys,time
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());binding=json.loads((c/'actual-source-binding.json').read_bytes());sys.path.insert(0,q['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
_source_snapshot(Path(q['actor']),q['actor_commit']);source=Path(binding['source_package']['path']);assert file_record(source)==binding['source_package'];out=Path(q['projection_output']);begin=time.monotonic();files={}
for role,key in [('actual-training','original_job_output'),('original-case-controls','original_case'),('original-full-audit-controls','original_audit_control'),('original-pair-declaration','original_pair_controls')]:
 root=Path(binding[key])
 for p in root.rglob('*'):
  relative=p.relative_to(root)
  if '.git'in relative.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink()and not p.is_junction(),'primary_archive_path_alias'
  if p.is_file():files[role+'/'+relative.as_posix()]=p
files['actual-source-binding.json']=c/'actual-source-binding.json';files['queued-controls.bundle']=c/'controls.bundle'
native=json.loads(Path(q['runtime_manifest']['path']).read_bytes());executable=Path(native['executable']['path']);assert file_record(executable)==native['executable'];files['original-native-runtime/'+executable.name]=executable
assert len(files)<30000 and sum(p.stat().st_size for p in files.values())<=16*1024**3,'cap24_primary_archive_size_admission'
packed=create_native_bundle(files,out/'packed-primary',dictionary_bytes=32*1024**2,deduplicate_content=True)
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(out/'primary-pack-result.json',dict(kind='timelearner_cap24_complete_closed_primary_archive_prepared',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed-primary'/n)for n in('bundle.json','primary.tar.xz')},actual_native_executable_included=True,all_operating_system_dependencies_archived=False,external_M40_publication_and_independent_restore_pending=True,source_training_outcome=binding['training_outcome'],source_completed_boundary=binding['completed_boundary'],scientific_verdict=None))
r=project_file(source,out/'physical-model-DATA.json',expected_bytes=binding['source_package']['size'],expected_sha256=binding['source_package']['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);assert r['model_revision']==binding['model_revision']and r['training_certificate_transferred']is False;write(out/'physical-projection.json',r);_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'projection-worker-result.json',dict(execution='completed',source_training_outcome=binding['training_outcome'],source_completed_boundary=binding['completed_boundary'],wall_seconds=time.monotonic()-begin,source_history_retained=True,native_model_executed=False,scientific_verdict=None))
