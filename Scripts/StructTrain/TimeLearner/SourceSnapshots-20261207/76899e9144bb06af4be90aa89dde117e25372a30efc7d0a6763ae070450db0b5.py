from pathlib import Path
import sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True
b=Path('/home/user/timelearner-refactor');root=b/'source-traversal-native-sdk-elder-dv7';sys.path.insert(0,str(root));out=b/'readbacks/branch-count24-recognition-primary-fr460';out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 baseline=b/'readbacks/branch-count24-diagnostic-baseline-fr454';confirmation=b/'readbacks/branch-count24-confirmation-fr457';assert load(baseline/'terminal.json')['validity']=='valid'and load(confirmation/'terminal.json')['validity']=='valid'
 assert load(confirmation/'terminal.json')['counts']['TP']==1 and load(confirmation/'terminal.json')['counts']['FP']==5 and load(confirmation/'terminal.json')['counts']['TN']==2
 folders=[('conversion-parent',b/'readbacks/branch-count24-diagnostic-conversion-fr451'),('conversion',b/'readbacks/branch-count24-identity-conversion-fr451'),('baseline',baseline),('threshold',b/'readbacks/branch-count24-threshold-fr457'),('confirmation',confirmation)]
 files={};captured=[]
 for label,folder in folders:
  for p in folder.rglob('*'):
   rel=p.relative_to(folder)
   if p.is_file()and '.git'not in rel.parts:files[label+'/'+rel.as_posix()]=p
  for manifest in folder.rglob('loaded-files.json'):
   group=manifest.parent/'contained'
   if not group.exists():continue
   assert inspect(group)['all_processes_closed'];process=load(manifest.parent/'result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
   records=load(manifest)
   for record in records:
    p=Path(record['path']);observed=file_record(p);assert(observed['size'],observed['sha256'])==(record['size'],record['sha256']);files['actual-native-loaded-bytes/'+record['sha256']]=p
   captured.append(dict(path=label+'/'+manifest.relative_to(folder).as_posix(),files=len(records)))
 assert len(captured)>=4
 controls=['branch-count24-diagnostic-conversion-fr451','branch-count24-identity-conversion-fr451','branch-count24-diagnostic-baseline-fr454','branch-count24-confirmation-fr457','branch-count24-threshold-fr457']
 for name in controls:
  folder=b/'requests'/name
  assert(folder/'.gitattributes').read_bytes()==b'* -text\n'
  indexed=subprocess.check_output(['git','-C',str(folder),'ls-files','-z']).decode().split(chr(0))
  for rel in indexed:
   if rel:assert(folder/rel).read_bytes()==subprocess.check_output(['git','-C',str(folder),'show','HEAD:'+rel])
  for p in folder.rglob('*'):
   rel=p.relative_to(folder)
   if p.is_file()and '.git'not in rel.parts:files['controls/'+name+'/'+rel.as_posix()]=p
  bundle=out/(name+'.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls/'+name+'.bundle']=bundle
 observations=[]
 for label,folder in [('baseline',baseline),('confirmation',confirmation)]:
  for i in range(8):
   obs=load(folder/'run/native'/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
   observations.append(dict(phase=label,index=i,sample_id=obs['sample_id'],label=obs['label'],relative_spikes=obs['relative_spike_times'],relative_stimuli=obs['relative_stimulus_times'],model_revision=obs['model_before']))
 write(out/'timing-analysis.json',dict(kind='timelearner_actual_stopped_Branch_full_eight_confirmation_timing',schema_version=1,observations=observations,target_response_ms=252,last_target_stimulus_ms=480,response_precedes_last_target_stimulus=True,complete_four_pulse_recognition_not_established=True,source_training_completed=False,scientific_verdict=None));files['timing-analysis.json']=out/'timing-analysis.json';files['publisher.py']=Path(__file__)
 write(out/'actual-native-loaded-inventory.json',captured);files['actual-native-loaded-inventory.json']=out/'actual-native-loaded-inventory.json'
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');stage=nas/'operations/timelearner/Elder-Branch-recognition-primary-fr460';stage.mkdir();records={}
 for name in ['bundle.json','primary.tar.xz']:
  source=out/'packed'/name;target=stage/name;shutil.copyfile(source,target);record=file_record(source);digest=hashlib.sha256()
  with target.open('rb')as f:
   for chunk in iter(lambda:f.read(1024**2),b''):digest.update(chunk)
  assert target.stat().st_size==record['size']and digest.hexdigest()==record['sha256'];records[name]=record
 request=dict(kind='timelearner_actual_stopped_Branch_recognition_primary',schema_version=1,objects=records,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],native_capture_inventory=captured,observations=16,baseline_counts=load(baseline/'terminal.json')['counts'],confirmation_counts=load(confirmation/'terminal.json')['counts'],threshold=load(confirmation/'terminal.json')['threshold'],timing=load(out/'timing-analysis.json'),source_training_completed=False,diagnostic_only=True,independent_readback_pending=True,full_pattern_gallery_pending=True,scientific_verdict=None)
 write(stage/'request.json',request);assert load(stage/'request.json')==request;write(out/'terminal.json',dict(execution='completed',staging=str(stage),members=len(packed['members']),primary_bytes=packed['archive_bytes'],scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
