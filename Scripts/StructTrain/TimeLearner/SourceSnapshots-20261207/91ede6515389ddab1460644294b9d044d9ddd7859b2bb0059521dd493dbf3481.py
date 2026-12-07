from pathlib import Path
import sys,os,json,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True;b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-structured-types-fr139';sys.path.insert(0,str(actor));out=b/'controls/structured-and-reverse-primary-fr246';log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));reverse=b/'jobs/GNU-sequential-native-import-fr192';assert load(reverse/'terminal.json')['all16_full_responses_preserved']and not live(api,k,load(reverse/'owner.json'));gates=b/'jobs/structured-types-native-fr183';assert load(gates/'terminal.json')['native_checks_passed']and load(gates/'suite-results.json')['complete'];assert source_closure(actor)==load(gates/'runtime.json')['source_closure'];files={'producer.py':Path(__file__)};roots=[('reverse-coordinator',reverse),('native-gates',gates),('closed-build-audit',b/'jobs/structured-types-closed-audit-fr182'),('native-gate-controls',b/'controls/structured-types-native-fr183')];summaries=[]
 for phase in ['baseline','confirmation']:
  name='direct-gnu-sequential-'+phase+'-msvc-fr192';job=b/'jobs'/name;control=b/'controls'/name;t=load(job/'terminal.json');r=load(job/'process-result.json');assert t['execution']=='completed'and t['validity']=='valid'and t['complete_observations']==8 and r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(job/'process/owned-process.json'));roots.extend([('reverse-runs/'+phase,job),('reverse-controls/'+phase,control)])
  inputs=b/'jobs'/(name+'-inputs')
  if inputs.exists():roots.append(('reverse-inputs/'+phase,inputs))
  summaries.append(dict(phase=phase,observations=8,counts=t['counts']))
 for phase,count in [('portable15',15),('archive23',23)]:
  d=gates/phase/'native-gate';r=load(d/'process/result.json');assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(d/'process/owned-process.json'));cases=list(ET.parse(d/'native.xml').getroot().iter('testcase'));expected=load(gates/'specification.json');partition=next(x for x in expected['partitions']if x['name']==phase);assert len(cases)==count and len(partition['expected_test_ids'])==count and all(x.attrib.get('status')=='run'and not any(c.tag in ['failure','error','skipped']for c in x)for x in cases)
 for label,where in roots:
  assert where.is_dir()
  for f in where.rglob('*'):
   if '.git'in f.relative_to(where).parts:continue
   assert not f.is_symlink()and not f.is_junction()
   if f.is_file():files[label+'/'+f.relative_to(where).as_posix()]=f
 inventory=[]
 for label,where in roots:
  for m in where.rglob('loaded-files.json'):
   r=load(m.parent/'result.json');assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(m.parent/'owned-process.json'))
   for record in load(m):
    f=Path(record['path']);assert file_record(f)==record;member='actual-loaded-bytes/'+record['sha256'];files[member]=f;inventory.append(dict(process=label+'/'+m.relative_to(where).as_posix(),record=record,primary_member=member))
 expected_processes={'reverse-runs/'+phase+'/'+proc+'/loaded-files.json'for phase in ['baseline','confirmation']for proc in ['cli-process','process']}|{'native-gates/'+phase+'/native-gate/process/loaded-files.json'for phase in ['portable15','archive23']};assert{x['process']for x in inventory}==expected_processes;write(out/'prior-collector-failure.json',load(b/'controls/structured-and-reverse-primary-fr243/failure.json'))
 write(out/'loaded-files-inventory.json',inventory);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';assert sum(f.stat().st_size for f in files.values())<4*1024**3;bundle=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_structured_MSVC38_and_original_GCC_reverse16_complete_primary',schema_version=1,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},native_tests=38,native_portable_tests=15,native_archive_regressions=23,known_wrong_negative_fixture_excluded=True,full16_Windows_not_claimed=True,reverse_observations=16,reverse_phases=summaries,all16_full_responses_preserved=True,all_actual_loaded_bytes_preserved=True,all_native_groups_and_coordinator_closed=True,source_root=source_closure(actor),new_Train=False,new_calibration=False,independent_reader_pending=True,candidate_accepted=False,entire_stage5_accepted=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',members=len(bundle['members']),native_tests=38,reverse_observations=16));assert source_closure(actor)==load(gates/'runtime.json')['source_closure']
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
