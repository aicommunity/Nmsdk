from pathlib import Path
import json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,RETAIN_ALIASES,_alias
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def alive(z):
 try:
  s=Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split();return s[19]==str(z['start_ticks'])and s[0]not in('Z','X')and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']
 except FileNotFoundError:return False
lease=registry=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before);orch=Path(q['orchestration']);assert not alive(load(orch/'owner.json'));terminal=load(orch/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'
 registry=Reservations.open_existing(Path(q['registry']));lease=registry.reserve(q['run_id'],[dict(path=str(p),access=a)for p,a in[(Path(q['actor']),'read'),(c,'read'),(orch,'read'),(out,'write')]],ttl_seconds=14400,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_output_bytes']));write(out/'reservation.json',lease);assert shutil.disk_usage(out).free>q['minimum_free_bytes']+q['maximum_output_bytes']
 nas=Path(q['archive_root']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';files={}
 def include(role,root):
  assert root.is_dir()and not root.is_symlink()
  for p in root.rglob('*'):
   if p.is_symlink():assert p.parent.name=='EventsLog'and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']
   if p.is_file():files[role+'/'+p.relative_to(root).as_posix()]=p
 include('orchestration',orch);cases=[]
 for role,row in q['cases'].items():
  native=Path(row['native']);assert inspect(native/'process/contained')['all_processes_closed'];audit_path=orch/row['audit_name'];audit=load(audit_path);m=audit['native_evidence']['metrics'];assert audit['complete_source_history_audited']and audit['all_input_bytes_unchanged']and audit['native_evidence']['frozen_model_verified']and m['validity']=='valid'and audit['training_completed']is False
  assert {k:m['pooled_counts'][k]for k in ['TP','FP','FN','TN']}==row['expected_counts']
  include(role+'/native-run',native);include(role+'/inputs',Path(row['inputs']));cases.append(dict(role=role,audit_logical_path='orchestration/'+row['audit_name'],audit=file_record(audit_path),counts=m['pooled_counts'],model_revision=m['model_revision']))
  for record in load(native/'process/loaded-files.json'):
   p=Path(record['path']);assert file_record(p)==record;files['actual-native-loaded-bytes/'+record['sha256']]=p
 for role,path in q['extras'].items():
  p=Path(path)
  if(p/'owner.json').is_file():assert not alive(load(p/'owner.json'))
  include('source-extra/'+role,p)
 controls={}
 for role,path in q['controls'].items():
  p=Path(path);head=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD']).decode().strip();controls[role]=head
  for name in subprocess.check_output(['git','-C',str(p),'ls-tree','-r','--name-only','HEAD']).decode().splitlines():assert(p/name).read_bytes()==subprocess.check_output(['git','-C',str(p),'cat-file','blob','HEAD:'+name]);files['controls/'+role+'/'+name]=p/name
  bundle=out/(role+'.bundle');subprocess.run(['git','-C',str(p),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);subprocess.run(['git','-C',str(p),'bundle','verify',str(bundle)],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD']).decode().strip()==head;files['control-bundles/'+role+'.bundle']=bundle
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;write(out/'source-after.json',before)
 for name in ['owner.json','source-before.json','source-after.json']:files['publisher/'+name]=out/name
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'publisher-loaded-files.json',loaded);files['publisher/loaded-files.json']=out/'publisher-loaded-files.json'
 for record in loaded:
  p=Path(record['path']);assert file_record(p)==record;files['actual-publisher-loaded-bytes/'+record['sha256']]=p
 records={n:file_record(p)for n,p in files.items()};write(out/'input-inventory.json',records);assert sum(r['size']for r in records.values())<q['maximum_expanded_bytes']
 packed=create_native_bundle(files,out/'primary-packed',dictionary_bytes=8*1024**2,deduplicate_content=True);registry.heartbeat(lease['token'],ttl_seconds=14400)
 assert {n:file_record(p)for n,p in files.items()}==records and _allocated_output_bytes(out)<q['maximum_output_bytes']and shutil.disk_usage(out).free>q['minimum_free_bytes']
 assert shutil.disk_usage(nas).free>16*1024**3+sum((out/'primary-packed'/n).stat().st_size for n in ['bundle.json','primary.tar.xz'])
 aliases=[dict(logical_path=n,record=packed['members'][n],policy=RETAIN_ALIASES,original_symlink_target_attested=False)for n in sorted(packed['members'])if _alias(n)]
 catalog=dict(kind='Branch_Rs_cap24_actual_stopped_and_Same_Matrix_verbatim_primary',schema_version=1,source_actor_commit=q['actor_commit'],source_solo_revision=q['source_revision'],cases=cases,controls=controls,objects={n:store(out/'primary-packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],unique_content_bytes=packed['unique_content_bytes'],observations=16,restore_policy=RETAIN_ALIASES,alias_dispositions=aliases,source_inventory_before_and_after_verified=True,original_full_model_and_history_audits_complete=True,complete_temporal_reports_included=True,independent_archive_content_readback_pending=True,omitted_members=[],actual_target_relative_spike=0.4825,last_relative_input=0.48,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),threshold=0.08071095467753625,protocol='historical_same_matrix',training_completed=False,independent_evaluation=False,robustness_verified=False,all_figures_visually_accepted=False,new_Train=False,scientific_verdict=None)
 write(out/'catalog.json',catalog);target=nas/q['catalog'];assert not target.exists();write(target,catalog);write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=store(target,nas),catalog_path=str(target),members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],observations=16,complete_temporal_reports_included=True,independent_readback_pending=True,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Original Branch primary and complete recorded-data figures packed; independent restoration remains separate')
