from pathlib import Path
import os,sys,json,traceback,time,subprocess,shutil
sys.dont_write_bytecode=True;actor=Path('/media/user/Data/TimeLearnerRefactor/source-portable-data-native-fr27');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_native_job import _same_process
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
base=Path('/media/user/Data/TimeLearnerRefactor');nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');name='classic-fresh-sequential-recognition-m40-fr154';root=base/'readbacks'/name;controls=base/'requests'/name;out=nas/'operations/timelearner/Sequential-M40-actual-recognition-fr188';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 owner=load(controls/'owner.json');begun=time.monotonic()
 while _same_process(owner):assert time.monotonic()-begun<1200;time.sleep(5)
 term=load(root/'terminal.json');assert term['execution']=='completed'and term['validity']=='valid'and term['protocol']=='historical_same_matrix'and term['new_Train']is False
 assert shutil.disk_usage(nas).free>=16*1024**3;bound=load(root/'actual-source-binding.json');assert bound['source_training_outcome']=='budget_exhausted'and bound['completed_boundary']is False and bound['model_revision']=='8a8b447f4ecb17f7e9140aa5504f5dedea523ce4e6d802b4a032dc7cd3d44412';source_data=Path(bound['source_DATA']['path']);assert file_record(source_data)==bound['source_DATA'];files={'source/physical-model-DATA.json':source_data,'collector.py':Path(__file__)};loaded=[];closures=[];audits=[]
 for phase in ['conversion','baseline','threshold','confirmation']:
  folder=base/'readbacks'/(name+'-'+phase);state=inspect(folder/'process/contained');outer=inspect(root/phase/'process/contained');assert state['all_processes_closed']and outer['all_processes_closed'];closures.append(dict(phase=phase,native=state['binding'],outer=outer['binding']));process=load(folder/'process/result.json');assert process['execution']=='completed'and process['returncode']==0 and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  for r in load(folder/'process/loaded-files.json'):
   p=Path(r['path']);assert file_record(p)==r;member='actual-native-loaded-bytes/'+r['sha256'];files[member]=p;loaded.append(dict(phase=phase,record=r,primary_member=member))
  if phase in ['baseline','confirmation']:
   native=folder/'native';job=load(native/'job.json');audit=audit_execution('physical-model-evaluate',native,job,(job['source_model_data'],));assert audit['frozen_model_verified']and audit['metrics']['validity']=='valid'and len(audit['metrics']['trials'])==8;write(out/(phase+'-audit.json'),audit);files[phase+'-audit.json']=out/(phase+'-audit.json');audits.append(dict(phase=phase,counts=audit['metrics']['pooled_counts'],model_revision=job['source_model_data']['model_revision'],threshold=audit['metrics']['effective_threshold']))
  for p in folder.rglob('*'):
   if '.git'in p.relative_to(folder).parts:continue
   if p.is_symlink():
    link=Path(os.readlink(p));target=p.resolve(strict=True);assert p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and not link.is_absolute()and link.parent==Path('.')and target.parent==p.parent
   if p.is_file():files['native-runs/'+phase+'/'+p.relative_to(folder).as_posix()]=p
 for phase in ['conversion','threshold']:
  for prefix,directory in [('phase-controls/'+phase,base/'requests'/(name+'-'+phase)),('phase-inputs/'+phase,base/'readbacks'/(name+'-'+phase+'-inputs'))]:
   assert directory.is_dir()
   for p in directory.rglob('*'):
    if '.git'in p.relative_to(directory).parts:continue
    assert not p.is_symlink()
    if p.is_file():files[prefix+'/'+p.relative_to(directory).as_posix()]=p
 files['failed-collector-fr187.json']=nas/'operations/timelearner/Sequential-M40-actual-recognition-fr187/failure.json'
 for prefix,directory in [('sequence',root),('controls',controls)]:
  for p in directory.rglob('*'):
   if '.git'in p.relative_to(directory).parts:continue
   assert not p.is_symlink()
   if p.is_file():files[prefix+'/'+p.relative_to(directory).as_posix()]=p
 assert audits[0]['counts']==term['baseline']['counts']and audits[1]['counts']==term['actual_evaluation']['counts'];assert audits[1]['model_revision']=='169d0090482014456785a7c3f4a6927a29527e4c225306a4c628b6335cc4faa9';write(out/'native-closures.json',closures);write(out/'loaded-files-inventory.json',loaded);files['native-closures.json']=out/'native-closures.json';files['loaded-files-inventory.json']=out/'loaded-files-inventory.json'
 source=nas/'experiments/2026-11-27/M40-sequential-Train-independent-bytes-fr140.json';sr=file_record(source);write(out/'source-and-control-binding.json',dict(source_primary_catalog=dict(relative_path=str(source.relative_to(nas)),bytes=sr['size'],sha256=sr['sha256']),original_audit_output_catalog=dict(relative_path='experiments/2026-11-27/Sequential-closed-training-audit-fr179.json',reader_historical_runtime_gap_explicit=True,fresh_independent_reader_fr180_pending=True),sequence_controls_commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip(),no_Train_restart=True));files['source-and-control-binding.json']=out/'source-and-control-binding.json';assert sum(p.stat().st_size for p in files.values())<8*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};cp=nas/'experiments/2026-11-27/Sequential-M40-actual-recognition-fr188.json';write(cp,dict(kind='timelearner_actual_sequential_stopped_Classic_native_recognition',schema_version=1,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],source_catalog=dict(relative_path=str(source.relative_to(nas)),bytes=sr['size'],sha256=sr['sha256']),source_solo_model_revision=bound['model_revision'],recognition_model_revision=audits[1]['model_revision'],training_outcome='budget_exhausted',completed_boundary=False,calibration_protocol='historical_same_matrix',threshold=audits[1]['threshold'],phases=audits,observations=16,all_native_groups_closed=True,all_actual_native_loaded_bytes_preserved=True,source_original_unchanged=True,independent_reader_pending=True,all_pattern_visual_report_pending=True,full_training_reader_runtime_gap_fr180_still_separate=True,new_Train=False,independent_holdout=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(cp),members=len(packed['members']),observations=16,independent_reader_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
