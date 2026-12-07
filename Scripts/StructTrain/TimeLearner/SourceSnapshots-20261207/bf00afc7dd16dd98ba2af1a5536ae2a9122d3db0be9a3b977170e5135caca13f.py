from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,threading,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.prepared_diagnostic_report import render
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def inventory(folder):
 return {p.relative_to(folder).as_posix():dict(bytes=p.stat().st_size,sha256=file_record(p)['sha256'])for p in folder.rglob('*')if p.is_file()and'.git'not in p.relative_to(folder).parts}
def owner_closed(p):
 row=load(p/'owner.json')
 try:
  bits=Path('/proc',str(row['pid']),'stat').read_text().rsplit(')',1)[1].split()
  assert bits[19]!=str(row['start_ticks'])or bits[0]in('Z','X')or Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=row['boot_id'],'source_parent_still_live'
 except FileNotFoundError:pass
registry=lease=None;stopped=threading.Event();thread=None;errors=[];new_archive_bytes=0
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);write(out/'source-before.json',before)
 nas=Path(q['archive_root']);assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 import matplotlib
 matplotlib.use('Agg');import matplotlib.pyplot
 write(out/'renderer-preflight.json',dict(python=sys.executable,prefix=sys.prefix,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))
 assert matplotlib.get_backend().lower()=='agg'and sys.prefix==q['plot_environment']
 source_folders={};controls={};reports={};loaded={};audits={}
 for label,row in q['cases'].items():
  root=Path(row['native_output']);orchestration=Path(row['orchestration']);control=Path(row['controls'])
  owner_closed(orchestration);assert load(orchestration/'terminal.json')['execution']=='completed'
  assert inspect(root/'process/contained')['all_processes_closed'];assert load(root/'process-result.json')['execution']=='completed'
  audit=load(orchestration/'independent-audit.json');audits[label]=audit
  assert audit['source_model_revision']==q['model_revision']and audit['complete_source_history_audited']and audit['all_input_bytes_unchanged']
  assert {k:audit['native_evidence']['metrics']['pooled_counts'][k]for k in ['TP','FP','FN','TN']}==row['counts']
  source_folders[label+'/native-run']=root;source_folders[label+'/orchestration']=orchestration
  source_folders[label+'/inputs']=Path(row['inputs'])
  controls[label]=control
 assert shutil.disk_usage(out).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
 registry=Reservations.open_existing(Path(q['registry']));lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write'),*[(p,'read')for p in source_folders.values()],*[(p,'read')for p in controls.values()]]],ttl_seconds=21600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_new_bytes']));write(out/'reservation.json',lease)
 def guard():
  registry.heartbeat(lease['token'],ttl_seconds=21600)
  assert shutil.disk_usage(out).free>=q['minimum_free_bytes'],'publication_Data_floor'
  assert _allocated_output_bytes(out)+new_archive_bytes<=q['maximum_new_bytes'],'publication_output_ceiling'
 def monitor():
  while not stopped.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(str(e));write(out/'resource-limit.json',dict(error=str(e),only_owned_unit_stopped=True))
    own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2];assert own.endswith('/'+q['unit']+'.service')
    subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
 thread=threading.Thread(target=monitor,daemon=True);thread.start()
 original={name:inventory(folder)for name,folder in source_folders.items()};write(out/'source-primary-inventory.json',original)
 for label,row in q['cases'].items():
  guard();assert not errors
  report=render(Path(row['orchestration'])/'independent-audit.json',out/('figures-'+label),actor,native_directory=Path(row['native_output'])/'native')
  assert {k:report['counts'][k]for k in ['TP','FP','FN','TN']}==row['counts']and report['trial_count']==8 and report['all_patterns_and_somas_rendered']and report['native_input_overlay']and report['full_observation_windows']and not report['downsampling']
  reports[label]={k:report[k]for k in ['counts','threshold','model_revision','soma_count','trial_count','all_patterns_and_somas_rendered','native_input_overlay','full_observation_windows','downsampling','timing_summary']}
  loaded[label]=load(Path(row['native_output'])/'process/loaded-files.json')
  for record in loaded[label]:assert file_record(Path(record['path']))==record
 write(out/'all-owned-loaded-files.json',loaded);write(out/'renderer-loaded-files.json',loaded_process_files(os.getpid(),Path(sys.executable)))
 write(out/'render-completed.json',dict(reports=reports,observations=16,all_somas_and_actual_input_and_LT=True,new_Train=False,manual_visual_acceptance=False,scientific_verdict=None))
 frozen_git={};git_files={};git_dir=out/'control-Git-bundles';git_dir.mkdir()
 for role,directory in {**controls,'publisher':c}.items():
  commit=subprocess.check_output(['git','-C',str(directory),'rev-parse','HEAD']).decode().strip();names=subprocess.check_output(['git','-C',str(directory),'ls-tree','-r','--name-only','HEAD']).decode().splitlines()
  for name in names:
   assert(directory/name).read_bytes()==subprocess.check_output(['git','-C',str(directory),'cat-file','blob','HEAD:'+name]);git_files['control-Git-files/'+role+'/'+name]=directory/name
  subprocess.run(['git','-C',str(directory),'bundle','create',str(git_dir/(role+'.bundle')),'HEAD'],check=True,capture_output=True)
  frozen_git[role]=dict(commit=commit,files=len(names))
 write(out/'frozen-control-Git.json',frozen_git)
 assert _source_snapshot(actor,q['actor_commit'])==before and all(inventory(p)==original[n]for n,p in source_folders.items());write(out/'source-after.json',before)
 files=dict(git_files)
 for prefix,folder in source_folders.items():
  for name in original[prefix]:files[prefix+'/'+name]=folder/name
 for p in out.rglob('*'):
  if p.is_file()and p.name not in ['worker.log','progress.json','monitor.jsonl']:files['publisher/'+p.relative_to(out).as_posix()]=p
 for rows in loaded.values():
  for record in rows:files['actual-loaded-bytes/'+record['sha256']]=Path(record['path'])
 for record in load(out/'renderer-loaded-files.json'):files['actual-loaded-bytes/'+record['sha256']]=Path(record['path'])
 write(out/'publication-inputs.json',dict(logical_files=len(files),logical_bytes=sum(p.stat().st_size for p in files.values()),training_run_catalog=q['training_run_catalog'],training_campaign_outer_closure_pending=True,models_recalculated=False))
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 inclusion=verify_pipeline_archive(out/'packed/primary.tar.xz',packed,maximum_bytes=12*1024**3,compatibility=ALIAS_ADAPTER);write(out/'packed-inclusion.json',inclusion)
 objects={}
 for name in ['bundle.json','primary.tar.xz']:
  p=out/'packed'/name;guard();assert _allocated_output_bytes(out)+new_archive_bytes+2*p.stat().st_size<q['maximum_new_bytes']
  objects[name]=store(p,nas);new_archive_bytes+=p.stat().st_size
 assert not errors and _source_snapshot(actor,q['actor_commit'])==before and all(inventory(p)==original[n]for n,p in source_folders.items())
 catalog=dict(kind='timelearner_Classic_cap24_Rs_actual_recognition_and_temporal_reports',schema_version=1,model_revision=q['model_revision'],reports=reports,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],restore_policy=ALIAS_ADAPTER,all_recognition_runs_and_inputs_and_controls_retained=True,frozen_control_Git=frozen_git,actual_loaded_file_counts={k:len(v)for k,v in loaded.items()},training_run_catalog=q['training_run_catalog'],full_training_campaign_outer_closure_complete=False,training_completed=False,independent_evaluation=False,protocol='historical_same_matrix',manual_visual_acceptance_complete=False,new_Train=False,scientific_verdict=None)
 target=nas/q['catalog'];assert not target.exists();write(target,catalog)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=store(target,nas),catalog_path=str(target),reports=reports,recorded_figures={k:str(out/('figures-'+k))for k in reports},members=len(packed['members']),manual_visual_acceptance=False,independent_primary_reader_pending=True,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None));raise
finally:
 stopped.set()
 if thread is not None:thread.join(timeout=15)
 if lease is not None:registry.release(lease['token'],note='Recorded-data rendering and archive writes closed within owned unit; original runs unchanged, no neural execution')
