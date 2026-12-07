from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR,W=map(Path,[q[k]for k in('base','actor','archive_root','workspace')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
main=home=archive=lease=hl=al=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'scalar_archive_worker_changed');before=_source_snapshot(A,q['actor_commit'])
 gate=B/'readbacks'/q['native_job'];result=load(gate/'terminal.json');req(result['all_scoped_contracts_passed']and result['observed_tests']==4,'scalar_archive_native_not_passed')
 state=subprocess.check_output(['systemctl','--user','show','tl-'+q['native_job']+'.service','-p','MainPID','-p','ActiveState'],text=True);req('MainPID=0\n'in state,'scalar_archive_controller_live')
 native=Path(q['native_output']);closure=inspect(native/'gate/process/contained');req(closure['all_processes_closed'],'scalar_archive_native_live')
 request=load(B/'requests'/q['native_job']/'request.json');build=load(Path(request['build_readback'])/'terminal.json');rr=build['manifests']['Test_PulseLib_StorageComponents'];manifest=Path(rr['path']);req(file_record(manifest)==rr,'scalar_archive_runtime_manifest_changed');runtime=load(manifest)
 records=load(native/'gate/process/loaded-files.json');req(len(records)==28,'scalar_archive_actual_loaded_scope_changed')
 runtime_sources=[dict(role='loaded',record=r)for r in records]+[dict(role='compiler',record=runtime['compiler'])]
 runtime_files=[]
 for item in runtime_sources:
  r=item['record'];p=Path(r['path']).resolve(strict=True);actual=file_record(p);req(actual['size']==r['size']and actual['sha256']==r['sha256'],'scalar_archive_runtime_bytes_changed')
  runtime_files.append(dict(role=item['role'],declared=r,resolved=actual))
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');home=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
 # M40's existing Main registry owns Data4 metadata AND archive writes.
 # The separate publication registry used by Worker4 does not exist here.
 roots=[B/'requests'/q['native_job'],gate,native]
 for prior in q.get('preserved_archive_attempts',[]):roots.extend(B/role/prior['job_id']for role in('requests','readbacks'))
 resources=[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(O,'write'),(AR,'write')]+[(p,'read')for p in roots]+[(manifest.parent,'read')]+[(Path(x['resolved']['path']).parent,'read')for x in runtime_files]]
 lease=main.reserve(q['job_id'],coalesce_resource_requests(resources),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=160*1024**2))
 hl=home.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3))
 req(shutil.disk_usage(AR).free>=8*1024**3+128*1024**2 and shutil.disk_usage(W).free>=25*1024**3,'scalar_archive_disk_admission')
 files={};original=[];aliases=[]
 for root in roots:
  tag='native-output'if root==native else root.parent.name+'/'+root.name
  for p in root.rglob('*'):
   if '.git'in p.relative_to(root).parts:continue
   if p.is_symlink():
    req(p.name in{'NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'},'scalar_archive_unknown_alias');target=p.resolve(strict=True);req(target.is_relative_to(root)and target.is_file(),'scalar_archive_alias_outside_source');aliases.append(dict(path=str(p),raw_target=os.readlink(p),target=file_record(target)));files[tag+'/'+p.relative_to(root).as_posix()]=target
   elif p.is_file():files[tag+'/'+p.relative_to(root).as_posix()]=p;original.append((p,file_record(p)))
 for item in runtime_files:
  p=Path(item['resolved']['path']);files['runtime-bytes/'+item['resolved']['sha256']+'/'+p.name]=p
 files['runtime/runtime.json']=manifest
 fixture=Path(request['sdk_source'])/request['test_fixture']['path'];req(file_record(fixture)['sha256']==request['test_fixture']['sha256'],'scalar_archive_fixture_changed');files['runtime/NativeModelEditor.cpp']=fixture
 native_controls=B/'requests'/q['native_job'];head=subprocess.check_output(['git','-C',str(native_controls),'rev-parse','HEAD'],text=True).strip();req(head==q['native_control_commit'],'scalar_archive_native_control_changed')
 for name,root in [('native',native_controls),('producer',C)]:
  target=W/(name+'-control.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(target),'HEAD'],check=True,capture_output=True,timeout=30);files['control-Git/'+name+'.bundle']=target
 for prior in q.get('preserved_archive_attempts',[]):
  root=B/'requests'/prior['job_id'];req(subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()==prior['control_commit'],'scalar_archive_previous_control_changed');target=W/(prior['job_id']+'.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(target),'HEAD'],check=True,capture_output=True,timeout=30);files['control-Git/'+prior['job_id']+'.bundle']=target
 dependency=resolve(q['SDK_source_dependency_catalogue'],AR)
 inventory=dict(kind='timelearner_scalar_neuron_mode4_original_inventory',native_result=result,native_kernel_observation=closure,controller_state=state,actual_runtime_byte_records=runtime_files,source_records=[dict(path=str(p),record=r)for p,r in original],aliases=aliases,source_fixture=request['test_fixture'],SDK_source_dependency_catalogue=q['SDK_source_dependency_catalogue'],SDK_dependency_catalogue_verified=file_record(dependency),outer_controller_cgroup_reattested=False,new_scientific_Train=False)
 inv=W/'original-inventory.json';inv.write_bytes((json.dumps(inventory,ensure_ascii=False,indent=2)+'\n').encode('utf8'));files['original-inventory.json']=inv
 req(sum(p.stat().st_size for p in files.values())<=512*1024**2,'scalar_archive_source_bound')
 bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);restored=restore_native_bundle(W/'primary/bundle.json',W/'restored',compatibility=RETAIN_ALIASES);req(restored['archive_members_verified']==len(bundle['members']),'scalar_archive_local_restore_failed')
 req((W/'primary/primary.tar.xz').stat().st_size<=128*1024**2,'scalar_archive_compressed_bound')
 req(all(file_record(p)==r for p,r in original)and all(file_record(Path(x['resolved']['path']))==x['resolved']for x in runtime_files),'scalar_archive_original_or_runtime_changed')
 objects={n:store(W/'primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
 cat=dict(kind='timelearner_current_scalar_neuron_mode4_primary',schema_version=1,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,restored_members=restored['archive_members_verified'],native_job=q['native_job'],native_control_commit=q['native_control_commit'],expected_test_ids=request['expected_test_ids'],observed_tests=4,assertion_status='passed',native_closed=True,actual_loaded_files=len(records),all_actual_loaded_bytes_and_compiler_preserved=True,runtime_executable=runtime['executable'],source_closure=runtime['source_closure'],SDK_source_dependency_catalogue=q['SDK_source_dependency_catalogue'],outer_controller_cgroup_reattested=False,source_runtime_not_updated=True,new_scientific_Train=False,whole_plan_complete=False)
 write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);resolve(ref,AR);named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,cat,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'scalar_archive_named_catalogue_changed')
 req(_source_snapshot(A,q['actor_commit'])==before,'scalar_archive_actor_changed');req(shutil.disk_usage(AR).free>=8*1024**3 and shutil.disk_usage(W).free>=24*1024**3,'scalar_archive_final_floor')
 write('terminal.json',dict(execution='completed',validity='actual_current_scalar4_Native_and_runtime_bytes_archived_and_restored',catalogue=ref,named_catalogue=file_record(named),members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=cat['compressed_bytes'],observed_tests=4,new_Native_calls=0,new_scientific_Train=False,source_runtime_not_updated=True))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if al:archive.release(al['token'],note='Current scalar4 primary archive publication ended.')
 if hl:home.release(hl['token'],note='Current scalar4 archive workspace ended.')
 if lease:main.release(lease['token'],note='Current scalar4 result and runtime byte archive ended without Native replay.')
