from pathlib import Path
import sys,os,json,traceback
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');actor=b/'source-data-conversion-diagnostic-fn34';sys.path.insert(0,str(actor));c=b/'controls/win14-q3-recognition-primary-fr52';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
from Scripts.StructTrain.TimeLearner.runtime import file_record
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid());assert h
 try:write(c/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 _actor(actor,'1e605fd6ef8dba76a42970739805d454a2411734');source=b/'controls/win14-q3-recognition-launch-fq87';terminal=load(source/'controller-terminal.json');assert terminal['execution']=='completed'and terminal['source_model_epoch']==22 and terminal['source_training_outcome']=='budget_exhausted'and not terminal['training_completed']and not live(api,k,load(source/'owner.json'))
 assert [s['phase']for s in terminal['stages']]==['conversion','baseline','threshold','confirmation']
 counts=terminal['stages'][-1]['terminal']['counts'];assert all(counts[n]==v for n,v in dict(TP=1,FP=2,FN=0,TN=5).items())
 roots=[('coordinator',source),('original-source',b/'jobs/win14-q3-source-fq87')];files={'producer.py':Path(__file__)};loaded=[]
 for phase in ['conversion','baseline','threshold','confirmation']:
  name='classic-win14-q3-'+phase+'-win8-fq87';folder=b/'jobs'/name;assert not live(api,k,load(folder/'process/owned-process.json'));process=load(folder/'process-result.json');assert process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured'
  for row in load(folder/'process/loaded-files.json'):
   f=Path(row['path']);assert file_record(f)==row;member='actual-loaded-bytes/'+row['sha256'];files[member]=f;loaded.append(dict(phase=phase,record=row,primary_member=member))
  roots.extend([('runs/'+phase,folder),('controls/'+phase,b/'controls'/name),('inputs/'+phase,b/'jobs'/(name+'-inputs'))])
 runtime=b/'controls/branch-a71-conversion-diagnostic-launch-fn34/runtime.json';files['runtime/runtime.json']=runtime;runtime_data=load(runtime)
 for key in ['app_ini','executable']:
  r=runtime_data[key];f=Path(r['path']);assert file_record(f)==r;files['runtime/'+f.name]=f
 for label,root in roots:
  assert root.is_dir()
  for f in root.rglob('*'):
   if '.git'in f.relative_to(root).parts:continue
   assert not f.is_symlink()and not f.is_junction()
   if f.is_file():files[label+'/'+f.relative_to(root).as_posix()]=f
 write(c/'loaded-files-inventory.json',loaded);files['loaded-files-inventory.json']=c/'loaded-files-inventory.json';assert sum(f.stat().st_size for f in files.values())<=4*1024**3
 packed=create_native_bundle(files,c/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(c/'producer-result.json',dict(kind='timelearner_actual_Windows14_epoch22_recognition_complete_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(c/'packed'/n)for n in ['bundle.json','primary.tar.xz']},stages=[dict(phase=s['phase'],job_id=s['job_id'])for s in terminal['stages']],all_original_native_groups_and_controller_closed=True,all_actual_native_loaded_file_bytes_preserved=True,all4_native_operations_and_inputs_preserved=True,source_training_outcome='budget_exhausted',source_model_epoch=22,prior_history_epoch=21,training_completed=False,new_training=False,calibration_protocol='historical_same_matrix',independent_holdout=False,baseline_counts=terminal['stages'][1]['terminal']['counts'],confirmation_counts=counts,direct_original_DATA3_import_defect_resolved=False,independent_full_primary_audit_pending=True,scientific_verdict=None));write(c/'terminal.json',dict(execution='completed',primary_collected=True,members=len(packed['members']),independent_full_primary_audit_pending=True));_actor(actor,'1e605fd6ef8dba76a42970739805d454a2411734')
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
