from pathlib import Path
import sys,os,json,time,traceback
sys.dont_write_bytecode=True;b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-archived-repeat-fr283';head='109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52';sys.path.insert(0,str(actor));out=b/'controls/Branch-followups-primary-fr351';log=(out/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
from Scripts.StructTrain.TimeLearner.runtime import file_record

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));controls=b/'controls/branch-frozen-followups-fr293';deadline=time.monotonic()+14400
 while not(controls/'controller-terminal.json').is_file()or live(api,k,load(controls/'owner.json')):
  assert not(controls/'failure.json').exists(),'followup_controller_failed';assert time.monotonic()<deadline,'followup_controller_closure_timeout';time.sleep(5)
 t=load(controls/'controller-terminal.json');assert t['execution']=='completed'and t['original_repeat_all8_preserved']and t['original_repeat_not_recalculated']and t['source_model_revision']=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970';_actor(actor,head)
 roots=[('coordinator',controls),('collector-controls',out)];files={'producer.py':Path(__file__)};inventory=[];summaries=[];role_states=[]
 roots.pop()
 for phase,count in [('new-foils',27),('third-pulse',8)]:
  name='branch-'+phase+'-win14-fr293';job=b/'jobs'/name;control=b/'controls'/name;terminal=load(job/'terminal.json');result=load(job/'process-result.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['trials']==count and terminal['frozen_model_verified']and len(list((job/'native').glob('trial-*.json')))==count and result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(job/'process/owned-process.json'))
  roots.extend([('runs/'+phase,job),('controls/'+phase,control)]);inputs=b/'jobs'/(name+'-inputs');assert inputs.is_dir();roots.append(('inputs/'+phase,inputs))
  for role in ['cli-process','process']:
   process=job/role;r=load(process/'result.json');assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and not live(api,k,load(process/'owned-process.json'));records=load(process/'loaded-files.json');assert role!='process'or r['runtime_provenance']=='loaded_files_captured'and records;role_states.append(dict(phase=phase,role=role,runtime_provenance=r['runtime_provenance'],reason=r.get('reason'),captured_files=len(records),missing_capture_retained=not bool(records)))
   for record in records:
    p=Path(record['path']);assert file_record(p)==record;member='actual-loaded-bytes/'+record['sha256'];files[member]=p;inventory.append(dict(phase=phase,role=role,record=record,primary_member=member))
  summaries.append(dict(phase=phase,observations=count,counts=terminal['counts'],source_model_revision=terminal['model_revision'],threshold=terminal['threshold'],condition_fingerprint=terminal['condition_fingerprint']))
 for label,where in roots:
  assert where.is_dir()
  for p in where.rglob('*'):
   if '.git'in p.relative_to(where).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[label+'/'+p.relative_to(where).as_posix()]=p
 source=b/'jobs/Branch-original-DATA-followups-inputs-fr259/source-reference.json';a=file_record(source);assert(a['size'],a['sha256'])==(1860,'b6d5661d2141afc99a9b7bf857f645e8b039d80239107d61bdd06d4e09df1412');files['source-original-reference.json']=source;files['source-current-repeat-binding.json']=b/'controls/branch-original-response-repeat-win14-fr260/repeat-binding.json';write(out/'loaded-files-inventory.json',inventory);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';write(out/'process-role-states.json',role_states);files['process-role-states.json']=out/'process-role-states.json';assert sum(p.stat().st_size for p in files.values())<=4*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);_actor(actor,head);write(out/'producer-result.json',dict(kind='timelearner_fixed_Branch_frozen_followups_complete_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},phases=summaries,observations=35,original8_already_archived_not_repacked=True,original_source_reference=file_record(source),all_declared_new_native_groups_and_controller_closed=True,all_captured_native_loaded_bytes_preserved=True,process_capture_roles=role_states,new_Train=False,new_calibration=False,independent_positive_holdout=False,independent_reader_and_all_pattern_figures_pending=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',members=len(packed['members']),observations=35,publication_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
