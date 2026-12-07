from pathlib import Path
import sys,json,os,datetime,traceback
sys.dont_write_bytecode=True;source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source));out=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-primary-fp38');case=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9');log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 stat=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=stat[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.external_archive import store
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 state=inspect(case/'run/process/contained');assert state['all_processes_closed'];terminal=json.loads((case/'terminal.json').read_bytes());assert terminal['all_eight_waveforms_and_events_preserved']and terminal['source_unchanged'];nas=Path('/mnt/nmsdk-structtrain-archive');loaded=json.loads((case/'run/process/loaded-files.json').read_bytes());binary_objects=[]
 for record in loaded:
  f=Path(record['path']);assert file_record(f)==record;binary_objects.append(dict(file=record,object=store(f,nas)))
 write(out/'loaded-file-objects.json',binary_objects);sources={'loaded-file-objects.json':out/'loaded-file-objects.json','producer.py':Path(__file__)};aliases=[]
 for f in case.rglob('*'):
  logical='baseline/'+f.relative_to(case).as_posix()
  if f.is_symlink():
   target=f.resolve(strict=True);assert f.name=='NeuroModeler.INFO'and target.parent==f.parent and target.is_relative_to(case)and target.is_file()and not target.is_symlink();aliases.append(dict(path=logical,original_link=str(f.readlink()),resolved=file_record(target),archived_as_regular_bytes=True));sources[logical]=target
  elif f.is_file():sources[logical]=f
 write(out/'glog-aliases.json',aliases);sources['glog-aliases.json']=out/'glog-aliases.json';packed=create_native_bundle(sources,out/'packed',deduplicate_content=True,dictionary_bytes=8*1024**2);objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};record=dict(kind='timelearner_Jump12_closed_eight_response_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects=objects,all_native_groups_closed=True,counts=terminal['counts'],all_eight_responses_preserved_on_producer=True,all_loaded_file_bytes_preserved=True,new_training=False,independent_restoration_pending=True,scientific_verdict=None);catalog=nas/'experiments/2026-11-26/Jump12-baseline-collected-primary-fp38.json';write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members']),independent_restoration_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
