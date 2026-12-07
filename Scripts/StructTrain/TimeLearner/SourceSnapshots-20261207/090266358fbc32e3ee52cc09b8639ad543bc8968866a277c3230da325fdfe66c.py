from pathlib import Path
import sys,json,os,datetime,traceback,re,hashlib,subprocess
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');tool=b/'source-physical-DATA-tools-only-bb31';sys.path.insert(0,str(tool));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 root=(b/'jobs/windows-branch-count-two-sweeps-g2').resolve(strict=True);assert root.is_relative_to(b.resolve())
 terminal=json.loads((root/'terminal.json').read_bytes());process=json.loads((root/'train/process-result.json').read_bytes())
 assert terminal['execution']=='completed'and terminal['training_outcome']=='budget_exhausted'
 assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
 frozen={str(p):file_record(p)for p in [root/'terminal.json',root/'train/process-result.json']}
 sources={};native_count=0;total=0
 for directory,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[name for name in dirs if name!='.git']
  for name in dirs:
   p=Path(directory)/name;assert not p.is_symlink()and not p.is_junction()
  for name in names:
   p=Path(directory)/name
   assert not p.is_symlink()and not p.is_junction()
   if not p.is_file():continue
   rel=p.relative_to(root).as_posix();sources['original-run/'+rel]=p;total+=p.stat().st_size
   if rel.startswith('train/native/'):native_count+=1
   assert len(sources)<=10000 and total<8*1024**3
 assert native_count==4791,'original_native_member_count_changed'
 import shutil
 assert shutil.disk_usage(b).free>total*3+16*1024**3
 op=b/'artifact-staging/original-Branch-g2-full-primary-df8';assert not op.exists();op.mkdir(parents=True)
 write(c/'source-inventory.json',dict(original_root=str(root),files=len(sources),native_files=native_count,expanded_bytes=total,source_execution='completed',source_training_outcome='budget_exhausted',numerical_models_executed=False))
 # Read only bounded root-level scalar lines; never hydrate the two-GB JSON.
 state=root/'train/native/train_stopped_state.json';scalars={}
 with state.open('rb')as f:
  head=f.read(4096);f.seek(max(0,state.stat().st_size-8*1024**2));tail=f.read()
 for key,encoded in re.findall(r'^    "(kind|schema_version|sha256|model_revision|actual_model_revision)": ([^\r\n]+)',(head+b'\n'+tail).decode('utf-8',errors='replace'),flags=re.M):
  try:value=json.loads(encoded.rstrip(','))
  except (ValueError,TypeError):continue
  if not isinstance(value,(dict,list)):scalars[key]=value
 write(c/'original-state-envelope-scalars.json',dict(raw_state_bytes=state.stat().st_size,root_scalars=scalars,extraction='bounded native indented root scalar read; not a full schema audit'))
 bundle=create_native_bundle(sources,op/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
 assert len(bundle['members'])==len(sources)and all(file_record(Path(p))==r for p,r in frozen.items())
 archive=op/'package/primary.tar.xz';expected=bundle['archive_sha256'];assert file_record(archive)['sha256']==expected
 write(c/'terminal.json',dict(kind='timelearner_original_Windows_Branch_primary_staging',schema_version=1,execution='completed',source_execution='completed',source_training_outcome='budget_exhausted',original_root=str(root),native_files=native_count,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=expected,archive=file_record(archive),bundle=file_record(op/'package/bundle.json'),every_source_member_hashed_before_and_after=True,source_terminal_records_unchanged=True,original_sources_not_deleted=True,original_models_not_executed=True,M40_publication_pending=True,independent_restore_pending=True,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_not_deleted=True));raise
