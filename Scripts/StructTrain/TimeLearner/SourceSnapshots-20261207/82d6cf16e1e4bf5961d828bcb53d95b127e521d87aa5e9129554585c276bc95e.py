from pathlib import Path
import sys,os,json,traceback,subprocess
sys.dont_write_bytecode=True;b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-structured-types-fr139';sys.path.insert(0,str(actor));out=b/'controls/Branch-closed-repeat-primary-fr285';log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));controller=b/'controls/branch-frozen-followups-fr260';assert not live(api,k,load(controller/'owner.json'))and load(controller/'failure.json')['error']=='physical_study_source_replay_not_verified';comparisons=load(controller/'repeat-all8-full-comparisons.json');assert len(comparisons)==8 and all(x['response_preserved']for x in comparisons);name='branch-original-response-repeat-win14-fr260';job=b/'jobs'/name;t=load(job/'terminal.json');assert t['execution']=='completed'and t['validity']=='valid'and t['complete_observations']==8;roots=[('coordinator',controller),('actual-repeat',job),('repeat-controls',b/'controls'/name),('repeat-inputs',b/'jobs'/(name+'-inputs'))];files={'producer.py':Path(__file__)};inventory=[]
 for label,where in roots:
  for p in where.rglob('*'):
   if '.git'in p.relative_to(where).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[label+'/'+p.relative_to(where).as_posix()]=p
 for phase in ['cli-process','process']:
  process=job/phase;r=load(process/'result.json');assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and not live(api,k,load(process/'owned-process.json'));assert (phase=='process'and r['runtime_provenance']=='loaded_files_captured'and len(load(process/'loaded-files.json'))>0)or(phase=='cli-process'and r['runtime_provenance']=='not_captured'and r['reason']=='windows_executable_mapping_not_observed'and load(process/'loaded-files.json')==[])
  for record in load(process/'loaded-files.json'):
   p=Path(record['path']);assert file_record(p)==record;member='actual-loaded-bytes/'+record['sha256'];files[member]=p;inventory.append(dict(process=phase,record=record,primary_member=member))
 write(out/'prior-collector-failure.json',load(b/'controls/Branch-closed-repeat-primary-fr280/failure.json'));files['prior-collector-failure.json']=out/'prior-collector-failure.json';write(out/'loaded-files-inventory.json',inventory);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';source=b/'jobs/Branch-original-DATA-followups-inputs-fr259/source-reference.json';a=file_record(source);assert(a['size'],a['sha256'])==(1860,'b6d5661d2141afc99a9b7bf857f645e8b039d80239107d61bdd06d4e09df1412');files['source-reference.json']=source;bundle=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_closed_Branch_actual_repeat_and_retained_controller_failure',schema_version=1,members=len(bundle['members']),objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},observations=8,all8_full_responses_preserved=True,actual_main_native_loaded_bytes_preserved=True,auxiliary_CLI_runtime_mapping_not_observed=True,native_and_controller_closed=True,source_members=94,source_model_revision=t['model_revision'],threshold=t['threshold'],counts=t['counts'],native_job_kind_not_relabelled=True,new_Train=False,new_calibration=False,followup_native_jobs_not_started=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',members=len(bundle['members']),observations=8))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
