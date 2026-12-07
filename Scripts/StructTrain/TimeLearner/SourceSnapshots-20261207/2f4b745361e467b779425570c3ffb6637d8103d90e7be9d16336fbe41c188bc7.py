"""Await the exact native gate, then use native DATA conversion/threshold APIs."""
from pathlib import Path
import datetime,json,os,sys,time,traceback

c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker')
source=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,prepare_threshold,run
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')

def state(v):
    p=c/'state.json';tmp=c/'state.pending.json';tmp.write_bytes((json.dumps(v,indent=2)+'\n').encode());os.replace(tmp,p)

api,k=_kernel();write(c/'queue-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
    assert source_closure(source)['root']['head']=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'
    gate=b/'jobs/windows-DATA3-sdk43-native-dh15';expected=json.loads((b/'controls/physical-threshold-DATA3-sdk43-win-dg21/cohort.json').read_bytes())['expected_test_ids'];assert len(expected)==len(set(expected))==43
    begin=time.monotonic()
    while True:
        if(gate/'exception.json').exists():raise RuntimeError('exact_native43_gate_failed_no_model_import_started')
        if(gate/'terminal.json').exists():
            terminal=json.loads((gate/'terminal.json').read_bytes())
            assert terminal['native_checks_passed']is True,'exact_native43_gate_not_accepted'
            result=json.loads((gate/'gate-result.json').read_bytes())
            assert result['validity']=='valid'and result['assertion_status']=='passed'
            audit=audit_junit(gate/'native-gate/native.xml',expected);assert audit['assertion_status']=='passed'
            process=json.loads((gate/'native-gate/process/result.json').read_bytes());owner=json.loads((gate/'native-gate/process/owned-process.json').read_bytes())
            assert process['all_processes_closed']and process['execution']=='completed'and not live(api,k,owner)
            t=task('TimeLearner-windows-DATA3-sdk43-native-dh15')
            if t['instances']==0 and t['last_result']==0:break
        assert time.monotonic()-begin<10800,'native43_observation_budget_without_restart'
        state(dict(phase='waiting_for_exact_native43_closure',native_model_started=False,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));time.sleep(15)
    write(c/'native43-admission.json',dict(native_gate_result=result,junit_audit=audit,task=t,original_sdk_build_accepted=False,scientific_worker_generally_admitted=False))
    runtime=json.loads((gate/'runtime.json').read_bytes());runtime['executable']=file_record(b/'runtime-physical-threshold-DATA3-sdk43-win-dg21/NeuroModelerConsole.exe')
    runtime['build_flags']=dict(runtime['build_flags'],role='large_actual_Branch_physical_DATA3_local_import')
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'console-runtime.json',runtime)
    original=b/'jobs/windows-physical-projection-direct-bb33/model-data.json';record=file_record(original)
    assert record['size']==8828902 and record['sha256']=='79fd1e00605c919c416ada26a6de8cea152c944483c7ef574b6a85c1fabdb809'
    projection=json.loads((original.parent/'terminal.json').read_bytes());old_process=json.loads((original.parent/'process-result.json').read_bytes())
    assert projection['physical_DATA1_prepared']and projection['execution']=='completed'and old_process['all_processes_closed']
    data=json.loads(original.read_bytes());audit_physical_model_data(data)
    assert data['schema_version']==1 and data['model_revision']=='61db0dff81019d4368e2918d59e05e0badf2b2157f25470c1fec3d8b59244235'
    write(c/'source-binding.json',dict(source=record,source_model_revision=data['model_revision'],source_boundary=data['source_boundary'],source_history_not_reparsed=True,original_Train_not_restarted=True,original_Windows_badallocation_not_reclassified=True))
    common=dict(schema_version=1,runtime_manifest=file_record(c/'console-runtime.json'),sdk_source=str(source),python_source=str(source))
    name='windows-large-Branch-DATA2-local-identity-di12'
    plan=dict(common,kind='timelearner_prepared_physical_conversion_plan',source_data=record,controls=str(b/'controls'/name),inputs=str(b/'jobs'/(name+'-inputs')),output=str(b/'jobs'/name),job_id=name,conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
    write(c/'conversion-plan.json',plan);prepare_conversion(c/'conversion-plan.json')
    state(dict(phase='native_DATA1_to_DATA2_identity',native_model_started=True,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));run(plan['controls'])
    conversion=json.loads((Path(plan['output'])/'terminal.json').read_bytes());assert conversion['native_process_completed']and conversion['physical_roundtrip_verified']
    recognition=Path(plan['output'])/'native/model.json';converted=json.loads(recognition.read_bytes());audit_physical_model_data(converted,frozen=True)
    assert converted['schema_version']==2 and converted['source_solo_revision']==data['model_revision']
    threshold_name='windows-large-Branch-DATA3-fixed-threshold-di12'
    threshold_plan=dict(common,kind='timelearner_prepared_physical_threshold_plan',source_data=file_record(recognition),controls=str(b/'controls'/threshold_name),inputs=str(b/'jobs'/(threshold_name+'-inputs')),output=str(b/'jobs'/threshold_name),job_id=threshold_name,threshold=0.09864679711103091)
    write(c/'threshold-plan.json',threshold_plan);prepare_threshold(c/'threshold-plan.json')
    state(dict(phase='native_DATA3_fixed_threshold',native_model_started=True,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));run(threshold_plan['controls'])
    threshold_result=json.loads((Path(threshold_plan['output'])/'terminal.json').read_bytes());assert threshold_result['native_process_completed']and threshold_result['physical_roundtrip_verified']
    candidate=Path(threshold_plan['output'])/'native/model.json';model=json.loads(candidate.read_bytes());physical=audit_physical_model_data(model,frozen=True)
    assert model['schema_version']==3 and physical['effective_threshold']==0.09864679711103091
    assert model['model_revision']=='a71ae5270f9c8fe9c03bc479e473b3d08ea9e798bf134c32ad8aa559a2e34d8a','actual_Windows_and_M40_effective_graphs_differ'
    assert model['sha256']=='0346c2fa54093a35a52854cb81e4cad7806316bf5b5ab6de86d4fa2e6bc4c5d3','actual_Windows_and_M40_DATA3_documents_differ'
    assert file_record(original)==record
    write(c/'terminal.json',dict(kind='timelearner_actual_Windows_large_Branch_DATA3_import',schema_version=1,execution='completed',validity='valid',native_DATA1_to_DATA2_roundtrip=True,native_DATA3_roundtrip=True,model_revision=model['model_revision'],model_data_sha256=model['sha256'],model_file=file_record(candidate),threshold=physical['effective_threshold'],same_effective_graph_and_DATA3_as_M40=True,full_history_not_loaded=True,source_unchanged=True,new_training=False,new_calibration=False,source_training_outcome='budget_exhausted',training_certificate_transferred=False,native_evaluation_started=False,scientific_counts=None,original_build_outcome_unchanged=True,scientific_verdict=None,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_experiments_not_restarted=True,scientific_verdict=None));raise
