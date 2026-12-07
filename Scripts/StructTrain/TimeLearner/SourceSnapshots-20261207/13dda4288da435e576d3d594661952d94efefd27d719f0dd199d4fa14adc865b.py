from pathlib import Path
import sys,os,json,traceback
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-data-conversion-diagnostic-fn34'));c=b/'controls/classic-q3-native-transfer-primary-fq81';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid());assert h
 try:write(c/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 source=b/'controls/classic-q3-native-transfer-fq54';terminal=json.loads((source/'controller-terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['native_transfer_responses_verified'];assert not live(api,k,json.loads((source/'owner.json').read_bytes()));comparison=json.loads((source/'response-comparison.json').read_bytes());assert comparison['all_eight_waveforms_and_events_preserved']and comparison['compared_observations']==8
 roots=[('coordinator',source),('original-source',b/'jobs/classic-q3-port-source-fq53/restored')];files={'producer.py':Path(__file__)};loaded=[]
 for phase,name in [('conversion','classic-q3-native-conversion-win8-fq54'),('threshold','classic-q3-native-threshold-win8-fq54'),('confirmation','classic-q3-native-transfer-win8-fq54')]:
  folder=b/'jobs'/name;assert not live(api,k,json.loads((folder/'process/owned-process.json').read_bytes()));process=json.loads((folder/'process-result.json').read_bytes());assert process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured'
  for row in json.loads((folder/'process/loaded-files.json').read_bytes()):
   f=Path(row['path']);assert file_record(f)==row;member='actual-loaded-bytes/'+row['sha256'];files[member]=f;loaded.append(dict(phase=phase,record=row,primary_member=member))
  roots.extend([('runs/'+phase,folder),('controls/'+phase,b/'controls'/name),('inputs/'+phase,b/'jobs'/(name+'-inputs'))])
 for label,root in roots:
  assert root.is_dir()
  for f in root.rglob('*'):
   if '.git'in f.relative_to(root).parts:continue
   assert not f.is_symlink()and not f.is_junction()
   if f.is_file():files[label+'/'+f.relative_to(root).as_posix()]=f
 write(c/'loaded-files-inventory.json',loaded);files['loaded-files-inventory.json']=c/'loaded-files-inventory.json';assert sum(f.stat().st_size for f in files.values())<=4*1024**3
 packed=create_native_bundle(files,c/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);record=dict(kind='timelearner_Classic_actual_q3_Windows_native_transfer_complete_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(c/'packed'/n)for n in ['bundle.json','primary.tar.xz']},all_original_native_groups_and_controller_closed=True,all_actual_native_loaded_file_bytes_preserved=True,all3_native_operations_and_inputs_preserved=True,original_Linux_reference_observations_preserved=True,all8_waveforms_and_events_match_on_producer=True,source_training_outcome='budget_exhausted',source_model_epoch=61,new_training=False,new_calibration=False,direct_original_DATA3_import_defect_resolved=False,independent_full_primary_audit_pending=True,scientific_verdict=None);write(c/'producer-result.json',record);write(c/'terminal.json',dict(execution='completed',primary_collected=True,members=len(packed['members']),independent_full_primary_audit_pending=True))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
