from pathlib import Path
import os,sys,json,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;base=Path('/home/user/Nmsdk-experiments');source=Path('/home/user/Nmsdk-operators/shared-sdk-recognition-fr555');sys.path.insert(0,str(source));out=base/'Classic-count8-third-pulse-primary-fr648';out.mkdir()
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  actual=file_record(p);assert(actual['size'],actual['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e');write(out/'source-before.json',before);capture('before');root=base/'Classic-count8-third-pulse-fr594';terminal=load(root/'terminal.json');assert terminal['validity']=='valid'and terminal['observations']==16;z=load(root/'owner.json')
 try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:live=False
 assert not live;comparisons=load(root/'control/comparisons.json');assert len(comparisons)==8 and all(row['response_preserved']for row in comparisons);rows=[];observations=[]
 for phase,N,expected in[('control',8,dict(TP=1,FP=1,FN=0,TN=6)),('third-pulse',8,dict(TP=1,FP=0,FN=0,TN=7))]:
  folder=root/phase/'run';assert inspect(folder/'process/contained')['all_processes_closed']and audit_run_manifest(folder/'run-manifest.json')['run_evidence_consistent'];job=load(folder/'native/job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',folder/'native',job,(model,));assert audit['frozen_model_verified']and model['model_revision']=='8d66abe56a9ce8468e3888834b32017f23fc724d70cd2cd7a33ffe678797d226'and audit['metrics']['effective_threshold']==.026100997379370133 and len(audit['metrics']['trials'])==N and all(audit['metrics']['pooled_counts'][k]==v for k,v in expected.items());write(out/(phase+'-audit.json'),audit);rows.append(dict(phase=phase,observations=N,counts=audit['metrics']['pooled_counts']))
  for i in range(N):
   obs=load(folder/'native'/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001;observations.append(dict(phase=phase,index=i,label=obs['label'],sample_id=obs['sample_id'],relative_stimuli=obs['relative_stimulus_times'],relative_spikes=obs['relative_spike_times'],model_revision=obs['model_before']))
 files={p.relative_to(root).as_posix():p for p in root.rglob('*')if p.is_file()and p!=root/'worker.log'and not any(part in['restored','package']for part in p.relative_to(root).parts)};model=Path(terminal['source_model']['path']);assert file_record(model)==terminal['source_model'];files['source-physical-model.json']=model
 for phase in ['control','third-pulse']:
  for record in load(root/phase/'run/process/loaded-files.json'):
   path=Path(record['path']);assert file_record(path)==record;files['actual-native-loaded-bytes/'+record['sha256']]=path
 for label,controls in[('producer',base/'Classic-count8-third-pulse-controls-fr594'),('publisher',c)]:
  for name in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
   if name:
    name=name.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);files['controls/'+label+'/'+name]=controls/name
  bundle=out/(label+'-controls.bundle');subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls/'+label+'.bundle']=bundle
 write(out/'timing-analysis.json',dict(rows=rows,observations=observations,frozen_model=True,previously_seen_positive_target=True,new_negative_patterns=7,known_negative_controls=0,new_Train=False,new_calibration=False,scientific_verdict=None));assert _source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e')==before;write(out/'source-after.json',before);capture('after')
 for p in out.rglob('*'):
  if p.is_file():files['publisher/'+p.relative_to(out).as_posix()]=p
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalog=dict(kind='actual_Classic_Count8_third_pulse16_complete_primary',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],observations=16,rows=rows,timing=observations,original_control_eight_all_waveforms_and_events_preserved_1e12=True,new_negative_patterns=7,known_negative_controls=0,positive_previously_seen=True,new_Train=False,new_calibration=False,all_figures_pending=True,independent_readback_pending=True,original_process_ownership_not_reattested_beyond_current_closed_group_readback=True,scientific_verdict=None);target=nas/'experiments/2026-11-27/Worker4-Classic-Count8-third-pulse16-primary-fr648.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=len(packed['members']),observations=16))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
