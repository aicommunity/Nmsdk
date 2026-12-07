from pathlib import Path
import ctypes as C,json,os,stat,sys,time
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
start=time.monotonic();sources={};closed={};reanalysis=[]
import shutil
assert shutil.disk_usage(c).free>6*1024**3,'collection_disk_headroom'
for case in d['cases']:
 leaf=Path(case['output']);inputs=Path(case['inputs']);job=json.loads((inputs/'job.json').read_bytes());model=json.loads((inputs/'model.json').read_bytes());old=json.loads((leaf/'audit.json').read_bytes());a=audit_execution('physical-model-evaluate',leaf/'native',job,(model,));assert a['metrics']==old['metrics']and a['frozen_model_verified']and len(a['metrics']['trials'])==2 and a['metrics']['model_revision']==d['model_revision']and a['metrics']['effective_threshold']==d['threshold']
 reanalysis.append(dict(id=case['id'],study=case['study'],counts=a['metrics']['pooled_counts'],condition_fingerprint=case['condition_fingerprint'],original_audit=file_record(leaf/'audit.json'),source_native_execution=file_record(leaf/'native/execution.json'),production_primary_reaudit_passed=True))
for prefix,directory in d['roots'].items():
 root=Path(directory).resolve(strict=True);names={}
 for path in sorted(root.rglob('*')):
  relative=path.relative_to(root)
  if '.git'in relative.parts or path.suffix.lower()=='.ps1':continue
  assert not path.is_symlink()and not path.is_junction(),'collection_source_alias'
  if path.is_dir():continue
  assert path.is_file()and stat.S_ISREG(path.stat().st_mode)and'.private.'not in path.name
  size=path.stat().st_size;assert size<=256*1024**2,'collection_file_bound';names[relative.as_posix()]=dict(bytes=size);sources[prefix+'/'+relative.as_posix()]=path
 closed[prefix]=names
assert sum(path.stat().st_size for path in sources.values())<=2*1024**3,'collection_total_bound'
for case in d['cases']:
 assert all('case-'+case['id']+'-job/native/trial-'+str(i)+'.json'in sources for i in range(2))
proof=Path(d['output'])/'closed-primary-reaudit.json';proof.write_text(json.dumps(dict(cases=reanalysis,all_twenty_eight_primary_observations_checked=True,source_training_completed=False,scientific_verdict=None),indent=2)+chr(10));sources['closed-primary-reaudit.json']=proof
bundle=create_native_bundle(sources,Path(d['output'])/'primary-bundle',dictionary_bytes=64*1024**2,deduplicate_content=True)
assert bundle['archive_bytes']<=512*1024**2
for prefix,directory in d['roots'].items():
 root=Path(directory);actual={path.relative_to(root).as_posix():dict(bytes=path.stat().st_size)for path in root.rglob('*')if'.git'not in path.relative_to(root).parts and path.suffix.lower()!='.ps1'and path.is_file()};assert actual==closed[prefix],'collection_namespace_changed'
result=dict(kind='timelearner_complete_Branch_count_predecessor_primary_collection',schema_version=1,source_root=d['source_root'],source_scientific_job=d['source_scientific_job'],model_revision=d['model_revision'],threshold=d['threshold'],declared_cases=14,trials=28,unique_targets=1,unique_foils=7,actual_case_results=reanalysis,protocol_consistency_verified=True,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=bundle['archive_sha256'],archive_path=str(Path(d['output'])/'primary-bundle/primary.tar.xz'),bundle_path=str(Path(d['output'])/'primary-bundle/bundle.json'),source_namespace_unchanged=True,all_member_hashes_checked_after_pack=True,source_files_not_removed=True,seconds=time.monotonic()-start,training_completed=False,new_native_model_run=False,scientific_verdict=None)
(Path(d['output'])/'collection-result.json').write_text(json.dumps(result,indent=2)+chr(10));print(json.dumps(result))
