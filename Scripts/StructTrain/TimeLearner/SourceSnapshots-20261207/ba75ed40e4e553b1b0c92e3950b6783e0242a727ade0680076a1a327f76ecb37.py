from pathlib import Path
import datetime,json,os,sys,time,traceback,shutil
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=json.loads((c/'request.json').read_bytes());queue=b/'controls/windows-large-Branch-frozen-eight-di34';out=b/'jobs/windows-large-branch-data3-eight-di34';start=time.monotonic()
 while True:
  terminal=(queue/'terminal.json').is_file()or(queue/'exception.json').is_file()
  qp=queue/'queue-owner.json';closed=qp.is_file()and not live(api,k,json.loads(qp.read_bytes()))
  owners=list(out.rglob('owned-process.json'))
  if terminal and closed and owners and all(not live(api,k,json.loads(p.read_bytes()))for p in owners):break
  assert time.monotonic()-start<7200,'existing_evaluation_not_closed_within_archive_observation_budget'
  time.sleep(5)
 assert shutil.disk_usage(b).free>8*1024**3
 files={};roots={}
 for rel in request['roots']:
  root=b/rel;assert root.resolve(strict=True)==root and root.is_relative_to(b)
  roots[rel]=str(root)
  for p in root.rglob('*'):
   assert not p.is_symlink() and not p.is_junction(),'archive_source_alias'
   if p.is_file():files[rel+'/'+p.relative_to(root).as_posix()]=p
 write(c/'source-files.json',{name:dict(path=str(p),bytes=p.stat().st_size)for name,p in files.items()})
 package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
 t=json.loads((out/'terminal.json').read_bytes())if(out/'terminal.json').is_file()else None
 write(c/'terminal.json',dict(kind='timelearner_Windows_closed_large_DATA3_and_native43_primary_prepared',schema_version=1,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),native_model_jobs_started=0,archived_evaluation=t,members=len(files),expanded_bytes=package['expanded_bytes'],primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),all_native_source_owners_closed=True,source_files_unchanged=True,source_data_deleted=False,external_archive_publication_pending=True,independent_restoration_verified=False,scientific_verdict=None))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),source_data_deleted=False,scientific_verdict=None));raise
