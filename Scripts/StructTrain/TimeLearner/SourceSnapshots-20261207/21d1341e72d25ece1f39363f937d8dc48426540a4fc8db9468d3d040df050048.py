from pathlib import Path
import sys,os,json,traceback,copy
sys.dont_write_bytecode=True;b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-structured-types-fr139';sys.path.insert(0,str(source));inputs=b/'jobs/GNU-sequential-primary-fr192';out=b/'jobs/GNU-sequential-native-import-fr192';out.mkdir();log=(out/'coordinator.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.prepared_physical_evaluation import prepare,run
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert load(b/'jobs/structured-types-native-fr183/terminal.json')['native_checks_passed'];cat=load(inputs/'catalog.json');assert cat['members']==299 and cat['observations']==16
 for n in ['bundle.json','primary.tar.xz']:
  a=file_record(inputs/n);r=cat['objects'][n];assert(a['size'],a['sha256'])==(r['bytes'],r['sha256'])
 restored=restore_native_bundle(inputs/'bundle.json',inputs/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==299;write(out/'source-restoration.json',restored);root=inputs/'restored'
 runtime=load(b/'jobs/structured-types-native-fr183/runtime.json');closure=source_closure(source);assert closure==runtime['source_closure'];proof=load(b/'jobs/structured-types-closed-audit-fr182/audit.json');binary=b/'runtime-structured-types-fr139/NeuroModelerConsole.exe';assert file_record(binary)==proof['targets']['NeuroModelerConsole.exe'];runtime['executable']=file_record(binary);runtime['build_flags']=dict(runtime['build_flags'],role='original_GCC_DATA2_DATA3_to_MSVC_interop_validation');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 write(out/'preregistration.json',dict(kind='timelearner_original_GCC_stopped_Classic_DATA_to_MSVC',schema_version=1,source_catalog=dict(relative_path='experiments/2026-11-27/Sequential-M40-actual-recognition-fr188.json',bytes=2828,sha256='4378a7cea027aa7fc268ba3d7b72db1fffb8bcc14f785631fab96e8df7a51831'),target_source_closure=closure,required_full_response_comparisons=16,source_XML_not_rewritten=True,native_conversion_not_recomputed=True,new_Train=False,new_calibration=False,development_interop_validation_only=True,candidate_accepted=False,known_negative_fixture_excluded_from_prior_selected15=True,scientific_verdict=None));results=[]
 for phase,export_stage in [('baseline','conversion'),('confirmation','threshold')]:
  assert source_closure(source)==closure;original=root/'native-runs'/phase/'native';model_path=root/'native-runs'/export_stage/'native/model.json';model=load(model_path);job=copy.deepcopy(load(original/'job.json'));assert job['source_model_data']==model;record=file_record(model_path);name='direct-gnu-sequential-'+phase+'-msvc-fr192';job['run_id']=name
  for i,t in enumerate(job['trials']):t.update(run_id=name,trial_id=name+'/trial-'+str(i))
  job.pop('sha256');job.pop('source_model_data');plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=2,job_id=name,source_data=record,runtime_manifest=file_record(out/'runtime.json'),sdk_source=str(source),worker_origin='original_GCC_sequential_actual_closed_Train',job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=14400));folder=out/phase;folder.mkdir();write(folder/'plan.json',plan);controls=prepare(folder/'plan.json');run(controls);native=b/'jobs'/name/'native';terminal=load(b/'jobs'/name/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['frozen_model_verified']and terminal['complete_observations']==8;comparisons=[]
  with trial_response_comparison(model,physical_data=True)as compare:
   for i in range(8):comparisons.append(compare(load(original/('trial-'+str(i)+'.json')),load(native/('trial-'+str(i)+'.json'))))
  write(folder/'all8-response-comparisons.json',comparisons);assert file_record(model_path)==record;result=dict(phase=phase,counts=terminal['counts'],model_revision=model['model_revision'],threshold=audit_physical_model_data(model,frozen=True)['effective_threshold'],all8_full_responses_preserved=all(x['response_preserved']for x in comparisons));write(folder/'terminal.json',dict(execution='completed',**result));results.append(result)
 assert source_closure(source)==closure;write(out/'terminal.json',dict(execution='completed',phases=results,observations=16,original_GCC_DATA2_and_DATA3_directly_imported=True,all16_full_responses_preserved=all(x['all8_full_responses_preserved']for x in results),actual_comparison_not_assumed=True,new_Train=False,new_calibration=False,primary_publication_and_independent_readback_pending=True,candidate_accepted=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
