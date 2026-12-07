from pathlib import Path
import json,os,shutil,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 prior=b/'controls/scorer-negative-actual-profiles-dl5';native=b/'jobs/native-four-owner-profiles-dl5';assert not live(api,k,json.loads((prior/'owner.json').read_bytes()))and all(not live(api,k,json.loads(p.read_bytes()))for p in prior.rglob('owned-process.json'))and all(not live(api,k,json.loads(p.read_bytes()))for p in native.rglob('owned-process.json'));assert json.loads((native/'terminal.json').read_bytes())['native_checks_passed'];assert json.loads((prior/'unit-checks.json').read_bytes())==dict(testsRun=20,failures=1,errors=6,skipped=0,successful=False)
 shutil.copytree(prior/'source',c/'source');target=c/'source/Scripts/StructTrain/TimeLearner/tests/test_recognition_metrics.py';target.write_bytes((c/'test_recognition_metrics.py').read_bytes());shutil.copytree(prior/'native-fixtures',c/'native-fixtures');write(c/'source-native-binding.json',dict(native_gate_result=file_record(native/'gate-result.json'),original_failed_checks=file_record(prior/'unit-checks.json'),original_failed_log=file_record(prior/'tests.log'),original_attempt_unchanged=True,native_model_not_rerun=True))
 runtime=json.loads((b/'controls/classic-policy4-primary-audit-dj4/analysis-runtime.json').read_bytes());runtime['build_flags']=dict(runtime['build_flags'],role='corrected_declared_fixture_duration_current_scorer_regressions');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 with _environment({k:runtime['loader_environment'].get(k)for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'metadata.py'),str(c)],c,c/'metadata-process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=1200,lock_file=c/'metadata.lock',cooperative_capture=False)
 write(c/'metadata-process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'corrected_scorer_validation_failed';checks=json.loads((c/'unit-checks.json').read_bytes());write(c/'terminal.json',dict(kind='timelearner_current_scorer_declared_native_fixture_protocol_acceptance',schema_version=1,native_cases_reused=4,python_checks=checks,python_source=json.loads((c/'request.json').read_bytes())['python_source_root'],production_scorer_tolerances_unchanged=True,original_failed_attempt_preserved=True,native_model_not_rerun=True,all_stage3_adapters_accepted=False,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
