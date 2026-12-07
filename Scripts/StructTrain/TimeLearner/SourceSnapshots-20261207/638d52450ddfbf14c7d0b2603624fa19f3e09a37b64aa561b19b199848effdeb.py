from pathlib import Path
import base64,datetime,hashlib,json,os,shutil,subprocess,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=json.loads((c/'request.json').read_bytes());prior=b/'controls/classic-policy4-heldout-dk19';out=b/'jobs/classic-policy4-data3-matched-duration-heldout-dk19';begun=time.monotonic();write(c/'waiting.json',dict(source=str(out),maximum_wait_seconds=3600,native_job_started=False))
 while True:
  assert not(prior/'exception.json').exists()and not(out/'exception.json').exists(),'prior_scientific_evaluation_failed'
  owner=prior/'owner.json';closed=owner.exists()and not live(api,k,json.loads(owner.read_bytes()));owners=list(out.rglob('owned-process.json'));closed=closed and owners and all(not live(api,k,json.loads(p.read_bytes()))for p in owners)
  if(prior/'terminal.json').exists()and(out/'terminal.json').exists()and closed:break
  assert time.monotonic()-begun<3600,'existing_holdout_not_closed_within_wait';time.sleep(5)
 manifest=json.loads((c/'source-snapshot.json').read_bytes());delta=json.loads((c/'source-delta.json').read_bytes());source=c/'source';assert not source.exists();source.mkdir()
 for name,r in manifest['files'].items():
  assert name.startswith('Scripts/')and '..'not in Path(name).parts;raw=base64.b64decode(delta[name],validate=True)if name in delta else(s/name).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'],name
  p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 write(c/'source-ready.json',dict(root_commit=manifest['root_commit'],files=len(manifest['files']),bytes=manifest['total_bytes'],runtime_source_unchanged=True))
 registered,_=_literal_cases((s/'Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp').read_bytes(),['NativeRecognitionOwner']);assert set(request['native_tests']).issubset(set(registered))
 native_spec=json.loads((b/'controls/DATA3-sdk43-native-win-dh15/specification.json').read_bytes());native_spec.update(output_root=str(b/'jobs/native-four-owner-profiles-dl5'),expected_test_ids=request['native_tests'],maximum_wall_seconds=1800);write(c/'native-specification.json',native_spec)
 producer=s/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/validate-native.py'
 with(c/'native-driver.log').open('xb')as log:p=subprocess.run([sys.executable,'-B',str(producer),'--specification',str(c/'native-specification.json')],cwd=c,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=2400,creationflags=subprocess.CREATE_NO_WINDOW)
 native=b/'jobs/native-four-owner-profiles-dl5';status=json.loads((native/'terminal.json').read_bytes());assert p.returncode==0 and status['native_checks_passed'],'actual_four_native_profile_checks_failed'
 fixture=native/'native-gate/native';owners=list(fixture.glob('*_owner_recognition_state.json'));assert len(owners)==4 and sum('_spiking_'in p.name for p in owners)==2,'actual_profile_inventory_incomplete'
 shutil.copytree(fixture,c/'native-fixtures');write(c/'native-ready.json',dict(source=str(fixture),profiles=4,native_gate_result=file_record(native/'gate-result.json'),files=sum(p.is_file()for p in fixture.rglob('*')),no_new_scientific_Train=True))
 runtime=json.loads((b/'controls/classic-policy4-primary-audit-dj4/analysis-runtime.json').read_bytes());runtime['build_flags']=dict(runtime['build_flags'],role='current_scorer_negative_matrix_on_real_native_profiles');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'metadata-runtime.json',runtime)
 with _environment({k:runtime['loader_environment'].get(k)for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'metadata.py'),str(c)],c,c/'metadata-process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=1200,lock_file=c/'metadata.lock',cooperative_capture=False)
 write(c/'metadata-process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'current_scorer_checks_failed'
 write(c/'terminal.json',dict(kind='timelearner_current_scorer_actual_profile_negative_acceptance',schema_version=1,native_cases=4,native_tests=request['native_tests'],python_checks=json.loads((c/'unit-checks.json').read_bytes()),python_source=manifest['root_commit'],native_source=request['native_sdk_root'],fixture_profiles=4,no_scientific_training_result=True,all_stage3_adapters_accepted=False,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
