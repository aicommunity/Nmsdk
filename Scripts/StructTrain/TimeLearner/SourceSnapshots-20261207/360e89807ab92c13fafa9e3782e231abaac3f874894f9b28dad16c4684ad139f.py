from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR,W=map(Path,[q[k]for k in('base','actor','archive_root','workspace')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
main=disk=lease=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'baseline_archive_controls_changed');before=_source_snapshot(A,q['actor_commit'])
 gate=B/'readbacks'/q['native_job'];result=json.loads((gate/'terminal.json').read_bytes());req(result['baseline_demonstrated']and result['observed_test_count']==12,'baseline_not_demonstrated')
 closures={}
 for job in(q['build_job'],q['native_job']):
  state=subprocess.check_output(['systemctl','--user','show','tl-'+job+'.service','-p','MainPID','-p','ActiveState'],text=True);req('MainPID=0\n'in state,'baseline_controller_live');closures[job]=state
 native=Path(q['native_output']);native_closure=inspect(native/'gate/process/contained');req(native_closure['all_processes_closed'],'baseline_native_not_closed')
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
 roots=[B/role/job for job in(q['build_job'],q['native_job'])for role in('requests','readbacks')]+[native]
 lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(O,'write'),(AR,'write')]+[(p,'read')for p in roots]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
 dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2))
 req(shutil.disk_usage(AR).free>=8*1024**3+16*1024**2 and shutil.disk_usage(W).free>=24*1024**3,'baseline_archive_free_floor')
 files={};records=[];links=[];repos=[]
 for root in roots:
  tag=('native-output'if root==native else root.parent.name+'/'+root.name)
  for path in root.rglob('*'):
   if '.git'in path.relative_to(root).parts:continue
   if path.is_symlink():
    req(path.name in {'NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'},'baseline_undeclared_symbolic_source')
    target=path.resolve(strict=True);req(target.is_relative_to(root)and target.is_file(),'baseline_alias_target_escapes_source');links.append(dict(source=str(path),raw_target=os.readlink(path),resolved=file_record(target)));files[tag+'/'+path.relative_to(root).as_posix()]=target
   elif path.is_file():files[tag+'/'+path.relative_to(root).as_posix()]=path;records.append((path,file_record(path)))
 for job in(q['build_job'],q['native_job']):
  root=B/'requests'/job;bundle=W/(job+'.bundle');head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip();req(head==q['control_commits'][job],'baseline_control_commit_changed');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=30);files['control-Git/'+job+'.bundle']=bundle;repos.append(dict(job=job,commit=head))
 producer=W/'producer.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(producer),'HEAD'],check=True,capture_output=True,timeout=30);files['control-Git/producer.bundle']=producer
 inventory=dict(kind='timelearner_baseline_lifecycle_original_inventory',regular_files=[dict(path=str(p),record=r)for p,r in records],symbolic_aliases=links,alias_projection='Archive retains alias target bytes as regular logical members and separately retains original link metadata; source links are not rewritten.',controllers=closures,outer_controller_cgroup_attested=False,native_kernel_observation=native_closure,native_test_result=result,control_Git=repos,new_scientific_Train=False)
 inv=W/'original-inventory.json';inv.write_bytes((json.dumps(inventory,indent=2)+'\n').encode());files['original-inventory.json']=inv
 req(sum(p.stat().st_size for p in files.values())<=16*1024**2,'baseline_archive_source_bound')
 bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);restored=restore_native_bundle(W/'primary/bundle.json',W/'restored',compatibility=RETAIN_ALIASES);req(restored['archive_members_verified']==len(bundle['members']),'baseline_archive_restore_incomplete')
 req(all(file_record(p)==r for p,r in records)and all(os.readlink(v['source'])==v['raw_target']and file_record(Path(v['resolved']['path']))==v['resolved']for v in links),'baseline_archive_original_changed')
 objects={n:store(W/'primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,AR)
 cat=dict(kind='timelearner_legacy_lifecycle_baseline_native12_primary',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,restored_members=restored['archive_members_verified'],baseline_expected_failures=8,healthy_passes=4,observed_tests=12,controller_Git=repos,original_symbolic_aliases=links,native_closed=True,outer_controller_cgroup_attested=False,source_runtime_not_updated=True,new_scientific_Train=False,whole_plan_complete=False)
 write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);resolve(ref,AR);req(_source_snapshot(A,q['actor_commit'])==before,'baseline_archive_actor_changed')
 write('terminal.json',dict(execution='completed',validity='closed_baseline_primary_archived_on_M40_4TB_and_restored',catalogue=ref,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=cat['compressed_bytes'],source_runtime_not_updated=True,new_Native_calls=0,new_scientific_Train=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:disk.release(dl['token'],note='Finite baseline archive workspace ended.')
 if lease:main.release(lease['token'],note='Baseline source and Native results retained; no new model calculation.')
