from pathlib import Path
import os,sys,json,hashlib,subprocess,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,[q[k]for k in('base','actor','data_root')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-timelearner-metadata'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
p=d=l=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'metadata_archive_worker_changed');before=_source_snapshot(A,q['actor_commit']);p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry']);resources=[dict(path=str(v),access=a)for v,a in [(C,'read'),(A,'read'),(O,'write')]]
 for job in q['closed_reader_jobs']:
  req(subprocess.check_output(['systemctl','--user','show','tl-'+job+'.service','-p','MainPID'],text=True).strip()=='MainPID=0','metadata_archive_reader_live');resources.extend([dict(path=str(B/role/job),access='read')for role in ('requests','readbacks')])
 l=p.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=16*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2));files={};bindings=[];repos=[]
 for path in C.rglob('*'):
  if path.is_file()and '.git'not in path.relative_to(C).parts:
   req(not path.is_symlink(),'metadata_archive_control_alias');files['producer-controls/'+path.relative_to(C).as_posix()]=path
 for job in q['closed_reader_jobs']:
  for role in ('requests','readbacks'):
   for path in (B/role/job).iterdir():
    if path.is_file()and path.suffix in('.json','.py','.log'):
     req(not path.is_symlink(),'metadata_archive_source_alias');files['Worker4/'+role+'/'+job+'/'+path.name]=path;bindings.append((path,file_record(path)))
  source=B/'requests'/job;dest=W/(job+'.bundle');head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip();subprocess.run(['git','-C',str(source),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=60);files['Worker4/Git/'+job+'.bundle']=dest;repos.append(dict(job=job,commit=head))
 req(sum(x.stat().st_size for x in files.values())<=8*1024**2,'metadata_archive_bounded_source');bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);restoration=restore_native_bundle(W/'primary/bundle.json',W/'restored');req(restoration['archive_members_verified']==len(bundle['members']),'metadata_archive_restore_inventory')
 manifest=json.loads((C/'attachments/manifest.json').read_bytes())
 for i,v in enumerate(manifest['repositories']):
  pack=C/'attachments'/v['pack'];req(file_record(pack)['sha256']==v['pack_sha256'],'metadata_archive_imported_pack_changed');target=O/('Git-verify-'+str(i));subprocess.run(['git','init','-q',str(target)],check=True,capture_output=True);subprocess.run(['git','-C',str(target),'index-pack','--stdin'],input=pack.read_bytes(),check=True,capture_output=True);req(subprocess.check_output(['git','-C',str(target),'cat-file','-t',v['head']],text=True).strip()=='commit','metadata_archive_imported_commit_missing')
 req(all(file_record(path)==record for path,record in bindings)and _source_snapshot(A,q['actor_commit'])==before,'metadata_archive_sources_changed');objects={n:store_data2(W/'primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 cat=dict(kind='timelearner_ClassicNsFast3_final_evaluation_reader_and_publication_metadata',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],metadata_only=True,full_derived_cache_copies_excluded=True,primary_native_data_already_in_separate_verified_archive=True,Jump12_control_packs=manifest['repositories'],Worker4_control_Git=repos,all_source_controllers_closed=True,original_failed_operations_preserved=True,portable_restore_members_verified=restoration['archive_members_verified'],new_Train=False,new_Native_calls=0,scientific_verdict=None)
 write('catalogue.json',cat);ref=store_data2(O/'catalogue.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='closed_control_and_receipt_metadata_archived_and_restored',catalogue=ref,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:d.release(dl['token'],note='Closed exact control Git and metadata archive ended.')
 if l:p.release(l['token'],note='No primary model/evaluation or gallery repeated.')
