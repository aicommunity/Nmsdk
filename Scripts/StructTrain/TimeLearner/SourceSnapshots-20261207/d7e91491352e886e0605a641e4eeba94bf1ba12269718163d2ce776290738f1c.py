from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-L8-primary-controls-and-catalogue-recovery-20261203-r1';D=T/(job+'-controls');D.mkdir()
worker=r'''from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,DATA=map(Path,[q[k]for k in('base','actor','data_root')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.contained_process import inspect
p=d=l=dl=None
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def command(args):
 r=subprocess.run(args,capture_output=True,timeout=180)
 if r.returncode:raise ValueError('L8_controls_Git:'+r.stderr.decode('utf8',errors='replace')[-2000:])
 return r.stdout
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'L8_control_archive_worker_changed');_data_root(DATA);old=B/'readbacks'/q['source_collector'];oq=json.loads((B/'requests'/q['source_collector']/'request.json').read_bytes());req(command(['git','-C',str(B/'requests'/q['source_collector']),'rev-parse','HEAD']).decode().strip()==q['source_collector_commit'],'L8_original_collector_commit_changed');req(shutil.disk_usage(B).free>=33*1024**3,'L8_controls_disk_admission')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(A,'read'),(B/'requests','read'),(old,'read'),(O,'write'),*((B/'readbacks'/n,'read')for n in oq['additional_closed_metadata_roots'])]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=512*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(DATA/'archive'),access='write')],ttl_seconds=1800,demands=dict(disk_bytes=512*1024**2));write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 parts={};closures=[]
 for part in oq['parts']:
  published=old/(part+'-published.json');value=json.loads(published.read_bytes());manifest=json.loads((old/(part+'-source-manifest.json')).read_bytes())
  for u in manifest['closed_units']:
   state=inspect(u['directory']);req(state['all_processes_closed']and state['binding']==u['binding'],'L8_old_Native_group_changed');closures.append(dict(directory=u['directory'],observation=state))
  for ref in value['objects'].values():resolve(ref,data_root=DATA)
  parts[part]=dict(value,accepted_source_collection_receipt=file_record(published))
 write('fresh-Native-closure.json',dict(groups=closures,new_Native_calls=0))
 files={};gitrefs={}
 for n in list(dict.fromkeys(oq['control_jobs']+[q['source_collector']])):
  R=B/'requests'/n
  if not R.is_dir():continue
  head=command(['git','-C',str(R),'rev-parse','HEAD']).decode().strip();dest=O/(n+'-controls.bundle');command(['git','-C',str(R),'bundle','create',str(dest),'HEAD']);req(command(['git','-C',str(R),'rev-parse','HEAD']).decode().strip()==head,'L8_control_HEAD_changed');command(['git','-C',str(R),'bundle','verify',str(dest)]);files['control-Git/'+dest.name]=dest;gitrefs[n]=dict(commit=head,bundle=file_record(dest))
 metadata=list(dict.fromkeys(oq['additional_closed_metadata_roots']+[q['source_collector']]))
 for n in metadata:
  R=B/'readbacks'/n
  if not R.is_dir():continue
  for path in R.rglob('*'):
   if path.is_file()and not path.is_symlink()and path.suffix in('.json','.log')and path.stat().st_size<=16*1024**2:files['retained-metadata/'+n+'/'+path.relative_to(R).as_posix()]=path
 for n in('request.json','worker.py'):files['recovery-controls/'+n]=C/n
 files['recovery/fresh-Native-closure.json']=O/'fresh-Native-closure.json';req(sum(p.stat().st_size for p in files.values())<=256*1024**2,'L8_control_source_scope_exceeded');body=create_native_bundle(files,O/'controls-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(O/'controls-primary'/n,DATA)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=DATA)
 parts['controls_and_preserved_refusals']=dict(objects=objects,members=len(body['members']),expanded_bytes=body['expanded_bytes'],Git_controls=gitrefs)
 r=json.loads((B/'readbacks'/oq['recognition_job']/'terminal.json').read_bytes());catalogue=dict(kind='timelearner_L8_complete_available_primary',schema_version=1,parts=parts,source_Train_job=oq['source_job'],recognition_job=oq['recognition_job'],source_Train_Native_execution='process_error_oom_kill',source_Train_runtime_capture='incomplete_loaded_files',source_training_outcome='budget_exhausted',full_final_Train_history_package_available=False,all_available_source_output_bytes_and_native_inputs_archived=True,actual_recognition_observations=24,actual_confirmation_and_Test=r['phases'],source_failure_preserved=True,training_certificate_transferred=False,independent_holdout=False,partial_archive_parts_reused_without_repacking=True,first_collection_link_refusal_preserved=True,second_collection_Git_refusal_preserved=True,new_Train=False,new_Native_calls=0,source_files_deleted=False,scientific_verdict=None);write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',DATA);write('terminal.json',dict(execution='completed',validity='valid_available_source_primary_and_closed_recognition_chain',catalogue=ref,parts=parts,actual_confirmation_and_Test=r['phases'],independent_reader_complete=False,new_Native_calls=0,new_Train=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Native_calls=0));raise
finally:
 if dl:d.release(dl['token'],note='L8 exact source control bundles and composite catalogue publication ended')
 if l:p.release(l['token'],note='L8 original archive parts reused, all Native outcomes retained')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());q=dict(job_id=job,unit='timelearner-'+job.lower(),base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/physical-recovery-fde41fcaf141-20261203',actor_commit='fde41fcaf141222e5b364b64ba40fdbf6a9501c8',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',source_collector='Jump12-L8-complete-available-primary-publish-20261203-r2',source_collector_commit='dd7afc249d3d52a2621e7802e1b21c0a240a9bb9',worker_sha256=hashlib.sha256(worker.encode()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('12',q['base'],job,D,memory=1024**3,wall=3900,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
