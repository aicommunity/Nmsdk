from pathlib import Path
import json,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
load=lambda p:json.loads(p.read_bytes());api,k=_kernel();tests=b/'controls/physical-repeat-actual-source-metadata-tests-ea10';r=load(tests/'test-result.json');assert r['successful']and r['testsRun']==6 and not r['skipped']and load(tests/'process-result.json')['all_processes_closed']and not live(api,k,load(tests/'owner.json'))
files={};roots={'actual-metadata-tests':tests}
plans=[]
for p in(b/'controls').glob('physical-repeat-metadata-*-repeat-plan.json'):
 v=load(p)
 if v['worker_origin']['root_commit']=='75110fa16336416f15adf7f2ea2cd8b17051b521':plans.append(p)
assert len(plans)==1
plan=load(plans[0]);roots['actual-prepared-repeat-controls']=b/'controls'/plan['job_id'];roots['actual-prepared-repeat-inputs']=b/'jobs'/(plan['job_id']+'-inputs');assert not(b/'jobs'/plan['job_id']).exists()
for prefix,directory in roots.items():
 for p in directory.rglob('*'):
  name=p.relative_to(directory)
  if '.git'in name.parts or p.suffix.lower()=='.ps1':continue
  assert not p.is_symlink()and not p.is_junction()
  if p.is_file():files[prefix+'/'+name.as_posix()]=p
files['actual-repeat-preparation-plan.json']=plans[0]
for name,p in [('recognition-sequence-controls.bundle',b/'controls/Classic-cap8-baseline-midgap-confirmation-ea4/controls.bundle'),('native-repeat-queue-controls.bundle',b/'controls/Classic-cap8-native-repeat-after-confirmation-ea13/controls.bundle'),('source-projection.pack',b/'downloads/physical-repeat-source-ea8.pack'),('source-projection.json',b/'downloads/physical-repeat-source-ea8.json')]:files[name]=p
assert sum(p.stat().st_size for p in files.values())<128*1024**2
out=b/'jobs/physical-repeat-and-recognition-queue-evidence-ea14';assert not out.exists();out.mkdir();packed=create_native_bundle(files,out/'packed',dictionary_bytes=32*1024**2,deduplicate_content=True)
result=dict(kind='timelearner_physical_repeat_actual_metadata_tests_and_scientific_queue_evidence',schema_version=1,members=len(files),objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},actual_tests=6,actual_source_controls=r['actual_closed_source'],source_actor_commit='75110fa16336416f15adf7f2ea2cd8b17051b521',prepared_model_and_native_envelope_retained=True,no_native_test_run_claimed=True,source_Train_unchanged=True,scientific_verdict=None);(out/'pack-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
