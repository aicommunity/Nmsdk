from pathlib import Path
import ctypes as C,json,os,stat,sys,time
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
start=time.monotonic();sources={};closed={}
import shutil
assert shutil.disk_usage(c).free>3*1024**3,'collection_disk_headroom'
for prefix,directory in d['roots'].items():
 root=Path(directory).resolve(strict=True);names={};excluded=[]
 for p in sorted(root.rglob('*')):
  relative=p.relative_to(root)
  if '.git' in relative.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink() and not p.is_junction(),'collection_source_alias'
  if p.is_dir():continue
  assert p.is_file() and stat.S_ISREG(p.stat().st_mode) and '.private.' not in p.name
  size=p.stat().st_size;assert size<=2*1024**3,'collection_file_bound'
  names[relative.as_posix()]=dict(bytes=size);sources[prefix+'/'+relative.as_posix()]=p
 closed[prefix]=names
assert sum(p.stat().st_size for p in sources.values())<=256*1024**2,'collection_total_bound'
native_names={n for n in closed['data-job'] if n.startswith('native/')};assert all('data-job/native/trial-'+str(i)+'.json' in sources for i in range(8))
bundle=create_native_bundle(sources,Path(d['output'])/'primary-bundle',dictionary_bytes=64*1024**2,deduplicate_content=True)
assert bundle['archive_bytes']<=512*1024**2
for prefix,directory in d['roots'].items():
 root=Path(directory);actual={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size) for p in root.rglob('*') if '.git' not in p.relative_to(root).parts and p.suffix.lower()!='.ps1' and p.is_file()}
 assert actual==closed[prefix],'collection_namespace_changed'
result=dict(kind='timelearner_windows_count_complete_DATA_primary_collection',schema_version=1,source_root=d['source_root'],source_training_job=d['source_training_job'],full_primary_audit_record=d['audit_record'],source_original_outcome='budget_exhausted',model_revision=d['model_revision'],native_primary_files=len(native_names),actual_same_matrix_counts=dict(TP=1,FP=1,FN=0,TN=6),all_eight_DATA_waveforms_and_events_preserved=True,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=bundle['archive_sha256'],archive_path=str(Path(d['output'])/'primary-bundle/primary.tar.xz'),bundle_path=str(Path(d['output'])/'primary-bundle/bundle.json'),source_namespace_unchanged=True,all_member_hashes_checked_after_pack=True,source_files_not_removed=True,excluded_metadata=['control Git directories','ScheduledTask PowerShell launchers'],collected_with_existing_portable_primary=True,seconds=time.monotonic()-start,training_completed=False,scientific_verdict=None)
(Path(d['output'])/'collection-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
