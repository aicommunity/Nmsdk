from pathlib import Path
import sys,os,json,traceback
sys.dont_write_bytecode=True;b=Path('D:/Projects/TimeLearnerWorker');actor=b/'source-data-conversion-diagnostic-fn34';sys.path.insert(0,str(actor));out=b/'controls/win14-q3-followups-primary-fr207';log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
from Scripts.StructTrain.TimeLearner.runtime import file_record

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));_actor(actor,'1e605fd6ef8dba76a42970739805d454a2411734');controls=b/'controls/win14-q3-frozen-followups-fr69';t=load(controls/'controller-terminal.json');assert t['execution']=='completed'and t['repeat_all8_preserved']and t['source_epoch']==22 and not live(api,k,load(controls/'owner.json'));roots=[('coordinator',controls)];files={'producer.py':Path(__file__)};inventory=[];summaries=[]
 for phase,count in [('repeat',8),('new-foils',27),('third-pulse',8)]:
  name='classic-win14-q3-'+phase+'-win8-fr69';job=b/'jobs'/name;control=b/'controls'/name;terminal=load(job/'terminal.json');result=load(job/'process-result.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and len(list((job/'native').glob('trial-*.json')))==count and result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(job/'process/owned-process.json'))
  roots.extend([('runs/'+phase,job),('controls/'+phase,control)]);inputs=b/'jobs'/(name+'-inputs')
  if inputs.exists():roots.append(('inputs/'+phase,inputs))
  for r in load(job/'process/loaded-files.json'):
   p=Path(r['path']);assert file_record(p)==r;member='actual-native-loaded-bytes/'+r['sha256'];files[member]=p;inventory.append(dict(phase=phase,record=r,primary_member=member))
  summaries.append(dict(phase=phase,observations=count,counts=terminal.get('counts'),source_model_revision=t['source_model_revision']))
 for label,where in roots:
  assert where.is_dir()
  for p in where.rglob('*'):
   if '.git'in p.relative_to(where).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[label+'/'+p.relative_to(where).as_posix()]=p
 write(out/'loaded-files-inventory.json',inventory);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';assert sum(p.stat().st_size for p in files.values())<=4*1024**3;bundle=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_Windows14_epoch22_frozen_followups_complete_primary',schema_version=1,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},phases=summaries,observations=43,all8_original_full_responses_preserved=True,all_original_native_groups_and_controller_closed=True,all_actual_native_loaded_bytes_preserved=True,new_Train=False,new_calibration=False,independent_positive_holdout=False,independent_reader_and_all_pattern_figures_pending=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',members=len(bundle['members']),observations=43,publication_pending=True));_actor(actor,'1e605fd6ef8dba76a42970739805d454a2411734')
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
