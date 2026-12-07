from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-L8-complete-available-primary-publish-20261203-r1';D=T/(job+'-controls');D.mkdir()
worker=r'''from pathlib import Path
import os,sys,json,time,traceback,subprocess,stat,shutil
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,DATA=map(Path,[q[k]for k in('base','actor','data_root')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.closed_primary_bundle import collect
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
p=d=l=dl=None;begun=time.monotonic();last=[0.]
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic();req(time.monotonic()-begun<q['maximum_wall_seconds']and not(C/'cancel.request').exists(),'L8_primary_cancel_or_wall');req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'L8_primary_disk_floor_or_output')
 if l:p.heartbeat(l['token'],ttl_seconds=1800)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1800)
def root_record(name):
 R=B/'readbacks'/name;req(R.resolve(strict=True)==R,'L8_primary_source_alias');files={};links={}
 for folder,dirs,names in os.walk(R,followlinks=False):
  req(not any((Path(folder)/n).is_symlink()for n in dirs),'L8_primary_directory_alias')
  for n in names:
   path=Path(folder)/n;rel=path.relative_to(R).as_posix();mode=path.lstat().st_mode
   if stat.S_ISLNK(mode):req(n in ALIASES,'unsupported_L8_source_alias');links[rel]=dict(link_not_followed=True,link_text=os.readlink(path))
   else:
    req(stat.S_ISREG(mode),'special_L8_source_entry');rec=file_record(path);files[rel]=dict(bytes=rec['size'],sha256=rec['sha256'])
  guard()
 return dict(directory=str(R),prefix=name,files=files,links=links)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'L8_primary_control_changed');_data_root(DATA);before=_source_snapshot(A,q['actor_commit']);result=B/'readbacks'/q['recognition_job']/'terminal.json';r=json.loads(result.read_bytes());req(r['execution']=='completed'and r['complete_observations']==16 and r['source_failure_preserved'],'L8_recognition_not_completed');req(all(x['complete_observations']==8 and x['frozen_model_verified']for x in r['phases']),'L8_full_windows_required');req(shutil.disk_usage(B).free>=36*1024**3,'L8_primary_whole_party_disk_admission')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');resources=[dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(O,'write'),*((B/'readbacks'/n,'read')for names in q['parts'].values()for n in names)]];l=p.reserve(q['job_id'],resources,ttl_seconds=1800,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=4*1024**3));dl=d.reserve(q['job_id'],[dict(path=str(DATA/'archive'),access='write')],ttl_seconds=1800,demands=dict(disk_bytes=4*1024**3));write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 parts={}
 for part,names in q['parts'].items():
  guard();write('progress.pending.json',dict(phase='inventory-and-pack',part=part,completed_parts=len(parts)));os.replace(O/'progress.pending.json',O/'progress.json');roots=[root_record(n)for n in names];units=[]
  for root in roots:
   R=Path(root['directory'])
   for path in sorted(R.rglob('owned-unit.json')):
    state=inspect(path.parent);req(state['all_processes_closed'],'L8_source_group_live');units.append(dict(directory=str(path.parent),binding=state['binding']))
  manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(B),roots=roots,closed_units=units,bounds=dict(maximum_file_bytes=3*1024**3,maximum_total_bytes=24*1024**3,maximum_archive_bytes=2*1024**3),scientific_verdict=None);write(part+'-source-manifest.json',manifest);bundle=collect(manifest,O/(part+'-primary'),guard,lambda n,v:write(part+'-'+n,v));objects={n:store_data2(O/(part+'-primary')/n,DATA)for n in('bundle.json','primary.tar.xz')}
  for ref in objects.values():resolve(ref,data_root=DATA)
  parts[part]=dict(objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],source_manifest=file_record(O/(part+'-source-manifest.json')),source_native_groups_checked=len(units));write(part+'-published.json',parts[part])
 controls={};gitrefs={}
 for n in q['control_jobs']:
  R=B/'requests'/n
  if not R.is_dir():continue
  head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True,timeout=60).strip();dest=O/(n+'-controls.bundle');subprocess.run(['git','-C',str(R),'bundle','create',str(dest),head],check=True,capture_output=True,timeout=180);controls['control-Git/'+dest.name]=dest;gitrefs[n]=dict(commit=head,bundle=file_record(dest))
 for n in ('request.json','worker.py'):controls['archive-controls/'+n]=C/n
 for n in ('Jump12-L8-DATA4-audit-import-prepare-20261203-r1','Jump12-L8-DATA4-audit-import-prepare-20261203-r2','Jump12-L8-actual-DATA4-native-import-executor-20261203-r1'):
  R=B/'readbacks'/n
  if R.is_dir():
   for path in R.rglob('*'):
    if path.is_file()and not path.is_symlink():controls['preserved-preparation-failures/'+n+'/'+path.relative_to(R).as_posix()]=path
 controlbody=create_native_bundle(controls,O/'controls-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);controlobjects={n:store_data2(O/'controls-primary'/n,DATA)for n in('bundle.json','primary.tar.xz')};parts['controls']=dict(objects=controlobjects,members=len(controlbody['members']),expanded_bytes=controlbody['expanded_bytes'],Git_controls=gitrefs)
 for ref in controlobjects.values():resolve(ref,data_root=DATA)
 catalogue=dict(kind='timelearner_L8_complete_available_primary',schema_version=1,parts=parts,source_Train_job=q['source_job'],recognition_job=q['recognition_job'],source_Train_Native_execution='process_error_oom_kill',source_Train_runtime_capture='incomplete_loaded_files',source_training_outcome='budget_exhausted',full_final_Train_history_package_available=False,all_available_source_bytes_retained=True,actual_recognition_observations=24,actual_confirmation_and_Test=r['phases'],source_failure_preserved=True,training_certificate_transferred=False,independent_holdout=False,new_Train=False,new_Native_calls=0,source_files_deleted=False,scientific_verdict=None);write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',DATA);req(_source_snapshot(A,q['actor_commit'])==before,'L8_archive_actor_changed');guard();write('terminal.json',dict(execution='completed',validity='valid_available_primary_bytes_and_native_group_closure',catalogue=ref,parts=parts,original_outcomes_preserved=True,independent_reader_complete=False,new_Native_calls=0,new_Train=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Native_calls=0,source_files_deleted=False));raise
finally:
 if dl:d.release(dl['token'],note='L8 all-available source/native-recognition external primary publication ended')
 if l:p.release(l['token'],note='L8 complete source/raw/diagnostic recognition byte collection ended; no Native repeated')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());a=['classic-rs-cold32-snapshot-r6-jump12-20261202','Jump12-L8-actual-DATA4-native-import-20261203-r1','Jump12-L8-actual-DATA4-baseline8-20261203-r1','Jump12-L8-native-threshold-candidate-20261203-r1-native'];b=['Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','Jump12-L8-DATA4-audit-import-prepare-20261203-r3','Jump12-L8-actual-DATA4-native-import-executor-20261203-r2','Jump12-L8-native-threshold-candidate-20261203-r1'];q=dict(job_id=job,unit='timelearner-'+job.lower(),base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/physical-recovery-fde41fcaf141-20261203',actor_commit='fde41fcaf141222e5b364b64ba40fdbf6a9501c8',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',source_job=a[0],recognition_job=b[0],parts=dict(source_import_baseline_threshold=a,confirmation_Test_and_readers=b),control_jobs=a+b+[a[-1][:-7],'Jump12-L8-DATA4-audit-import-prepare-20261203-r1','Jump12-L8-DATA4-audit-import-prepare-20261203-r2','Jump12-L8-actual-DATA4-native-import-executor-20261203-r1'],worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),maximum_wall_seconds=10800);q['control_jobs']=list(dict.fromkeys(q['control_jobs']));(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('12',q['base'],job,D,memory=4*1024**3,wall=11000,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
