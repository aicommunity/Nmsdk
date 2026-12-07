from pathlib import Path
import os,sys,json,traceback,time,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,M,F,D=map(Path,[q[k]for k in('base','actor','primary_source','source_metadata','full_audit','data_root')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
p=d=l=dl=None

def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'inhibition_primary_control_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);term=json.loads((F/'terminal.json').read_bytes());require(term['full_native_Train_audit_passed']and term['new_Native_model_calls']==0,'inhibition_full_actual_primary_audit_not_passed');require(file_record(F/'terminal.json')==q['full_audit_terminal'],'inhibition_full_audit_changed')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(S,'read'),(M,'read'),(F,'read'),(O,'write')]],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=8*1024**3));dl=d.reserve(q['job_id'],[dict(path=str(D/'archive'),access='write')],ttl_seconds=7200,demands=dict(disk_bytes=512*1024**2));write('reservations.json',dict(main=l,archive=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 files={};aliases={}
 for label,root in [('source-train',S),('source-controller',M),('independent-full-primary-reader',F)]:
  for folder,dirs,names in os.walk(root,followlinks=False):
   require(not any((Path(folder)/n).is_symlink()for n in dirs),'source_directory_alias')
   for name in names:
    path=Path(folder)/name;key=label+'/'+path.relative_to(root).as_posix()
    if path.is_symlink():
     target=path.resolve(strict=True);require(name in{'NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'}and target.is_relative_to(root)and target.is_file(),'unsupported_source_alias');aliases[key]=dict(text=os.readlink(path),target=target.relative_to(root).as_posix());files[key]=target
    else:require(path.is_file(),'special_source_file');files[key]=path
 for n in ('source-train-controls.bundle','full-reader-controls.bundle','metadata-regression-controls.bundle','source-console-runtime.json','reader-source-projection.json','reader-source-source.pack','reader-source-restore.py','request.json','worker.py'):files['controls-and-source/'+n]=C/n
 write('alias-policy.json',dict(aliases=aliases,compatibility='retain-regular-glog-aliases-v1'));files['controls-and-source/alias-policy.json']=O/'alias-policy.json';require(sum(v.stat().st_size for v in files.values())<=3*1024**3,'finite_primary_source_bytes_exceeded')
 bundle=create_native_bundle(files,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);restored=restore_native_bundle(O/'primary/bundle.json',O/'restored',compatibility='retain-regular-glog-aliases-v1');write('restoration.json',restored)
 objects={n:store_data2(O/'primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 catalogue=dict(kind='timelearner_inhibition_Classic_Ns_Gen_Both_retained_full_primary',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],source_Train_job='M40-inhibition-Classic-Ns-Gen-both-20261203-r1',training_outcome=term['training_outcome'],completed_boundary=False,source_controller_JSON_failure_retained=True,full_production_primary_audit=term['full_primary_audit'],archive_member_bytes_restored_and_verified=True,restore_members=restored['logical_files']if'logical_files'in restored else len(bundle['members']),recognition_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None)
 write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D);require(_source_snapshot(A,q['actor_commit'])==before,'archive_reader_source_changed');write('terminal.json',dict(execution='completed',validity='valid_complete_primary',catalogue=ref,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(O/'primary/primary.tar.xz').stat().st_size,restoration=file_record(O/'restoration.json'),recognition_complete=False,source_files_deleted=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if dl is not None:d.release(dl['token'],note='Retained inhibition full primary archive producer ended; no Native')
 if l is not None:p.release(l['token'],note='Retained inhibition full primary archive producer ended; originals retained')
