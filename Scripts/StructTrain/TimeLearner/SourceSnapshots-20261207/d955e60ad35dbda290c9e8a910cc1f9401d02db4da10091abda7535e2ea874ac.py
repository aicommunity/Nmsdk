from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,math,os,subprocess,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_comparison import compare_trial_responses
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
api,k=_kernel()
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
    request=load(c/'request.json');prerequisite=b/'controls/dimension-lifecycle-native-dn31'
    started=time.monotonic();write(c/'waiting.json',dict(waiting_for=str(prerequisite),maximum_wait_seconds=25200))
    while True:
        owner=prerequisite/'owner.json';closed=owner.exists()and not live(api,k,load(owner))
        native_gate=b/'jobs/native-dimension-lifecycle-closure-dn31'
        if closed and (prerequisite/'exception.json').exists():raise RuntimeError('prerequisite_native_dimension_gate_failed')
        owners=list(native_gate.rglob('owned-process.json'))
        closed=closed and owners and all(not live(api,k,load(p))for p in owners)
        if closed and (prerequisite/'exception.json').exists():raise RuntimeError('prerequisite_native_dimension_gate_failed')
        if closed and (prerequisite/'terminal.json').exists():
            assert load(native_gate/'terminal.json')['native_checks_passed'];break
        assert time.monotonic()-started<25200,'prerequisite_not_closed_within_declared_wait'
        time.sleep(20)
    for name,record in request['sources'].items():assert file_record(c/name)['sha256']==record['sha256']
    original_root=b/'jobs/classic-policy4-data3-midgap-eight-dk10'
    assert load(original_root/'terminal.json')['frozen_model_verified']
    assert all(not live(api,k,load(p))for p in original_root.rglob('owned-process.json'))
    source=original_root/'native/model.json';before=file_record(source);model=load(source)
    protocol=load(c/'protocol.json');assert protocol['model_revision']==model['model_revision']==request['source_model_revision']
    assert model['sha256']==request['source_model_document_sha256']
    assert audit_physical_model_data(model,frozen=True)['effective_threshold']==protocol['fixed_threshold']==request['fixed_threshold']
    original=load(original_root/'native/job.json');target=next(t for t in original['trials']if t['label']=='target')
    frequency=protocol['native_frequency_hz'];assert frequency==2000 and model['configuration']['model']['frequency_hz']==frequency
    assert [round(v*frequency)for v in target['pattern_isi']]==[20,160,320,480]
    assert protocol['pulse_count']==4 and protocol['onset_ticks']==20 and protocol['fixed_second_pulse_ticks_from_onset']==160
    assert protocol['fixed_last_pulse_ticks_from_onset']==960 and protocol['observation_ticks']==4000
    assert protocol['reset_policy']=='reset_per_trial' and protocol['selection_scope']=='posthoc_mechanism_diagnostic; not_independent_holdout'
    assert not protocol['training_performed'] and not protocol['calibration_performed'] and protocol['expected_classification_counts'] is None
    thirds=protocol['varied_third_pulse_ticks_from_onset'];assert len(thirds)==8 and len(set(thirds))==8 and all(type(t)is int and 160<t<960 for t in thirds)
    assert protocol['target_third_pulse_ticks_from_onset']==480 and 480 in thirds
    trials=[]
    for third in thirds:
        pattern=[20/frequency,160/frequency,(third-160)/frequency,(960-third)/frequency]
        target_control=third==480;sample=target['sample_id']if target_control else 'third-pulse-tick-'+str(third)
        row=dict(deepcopy(target),run_id=request['run_id'],trial_id=request['run_id']+'/third-tick-'+str(third),
                 sample_id=sample,label='target'if target_control else'foil',pattern_isi=pattern,pattern_hash=sha(pattern),
                 duration=4000/frequency,reset_policy='reset_per_trial',record_threshold_potential=True)
        assert (pattern==target['pattern_isi'])==target_control
        trials.append(row)
    assert len({r['sample_id']for r in trials})==8 and len({r['pattern_hash']for r in trials})==8
    job={name:value for name,value in original.items()if name not in ('sha256','source_model_data')}
    job.update(run_id=request['run_id'],trials=trials,maximum_model_ticks=sum(math.ceil(t['duration']*frequency)+4 for t in trials))
    resolved=dict(job,source_model_data=model);resolved['sha256']=sha(resolved)
    validate_job('physical-model-evaluate',resolved,(model,))
    runtime_path=b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json';runtime=load(runtime_path)
    def binding(selected,matrix=False):
        data=[{key:row[key]for key in ('label','pattern_isi','pattern_hash','duration','reset_policy','record_threshold_potential')}for row in selected]
        presentation=dict(reset_policy='reset_per_trial',native_frequency_hz=frequency,time_frame='relative_to_actual_trial_onset')
        if matrix:presentation.update(protocol=protocol,selection_scope=protocol['selection_scope'])
        payloads=dict(algorithm=dict(operation='physical-model-evaluate',implementation_id=job['implementation_id'],native_runtime_content=runtime_content_identity(runtime)),
            model_spec=model['configuration']['model'],storage_profiles=dict(effective_graph_sha256=model['model_revision'],neuron_class=model['configuration']['model']['neuron_class']),
            initial_state=dict(frozen_recognition_graph=model['model_revision'],dynamic_checkpoint=False),training_plan=dict(performed=False),
            input_data=dict(trials=data),presentation_protocol=presentation,
            calibration_spec=dict(performed=False,fixed_threshold=protocol['fixed_threshold'],selected_on_previous_eight_pattern_matrix=True),
            evaluation_spec=dict(criterion=job['criterion'],coverage_policy=job['coverage_policy'],new_positive_class_assessed=False),
            execution_policy=dict(maximum_model_ticks=sum(math.ceil(t['duration']*frequency)+4 for t in selected),native_memory_bytes=8*1024**3,native_wall_seconds=3600),
            randomness_spec=dict(random_factors=[],independent_stochastic_repetitions=False))
        objects={role:artifact(role,value)for role,value in payloads.items()}
        condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{role:value['sha256']for role,value in objects.items()})
        assert ConditionSpec.loads(condition.dumps())==condition
        return dict(condition=condition.to_object(),condition_fingerprint=condition.fingerprint,artifacts={v['sha256']:v for v in objects.values()},descriptor_integrity_only=True,scientific_verdict=None)
    conditions=dict(matrix=binding(trials,True),cases={row['sample_id']:binding([row])for row in trials})
    assert len({r['condition_fingerprint']for r in conditions['cases'].values()})==8
    write(c/'conditions.json',conditions)
    design=dict(protocol=protocol,target_position=thirds.index(480),trials=trials,source_model=before,
                selection_scope=protocol['selection_scope'],threshold_not_retuned=True,new_positive_classes=0,scientific_verdict=None)
    write(c/'predeclared-design.json',design)
    origin=request['sources']['prepared_physical_evaluation.py']
    name='Scripts.StructTrain.TimeLearner.prepared_physical_evaluation';spec=importlib.util.spec_from_file_location(name,c/'prepared_physical_evaluation.py')
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=1,job_id=request['run_id'],source_data=before,
              runtime_manifest=file_record(runtime_path),sdk_source=str(sdk),worker_origin=origin,job=job)
    write(c/'evaluation-plan.json',plan)
    git=lambda *args:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
    git('add','conditions.json','predeclared-design.json','evaluation-plan.json');git('commit','-qm','Declare all eight third-pulse conditions and matrix fingerprint before native evaluation');git('bundle','create',str(c/'declared-controls.bundle'),'--all')
    controls=module.prepare(c/'evaluation-plan.json');write(c/'prepared.json',dict(controls=str(controls),design=design))
    module.run(controls);out=b/'jobs'/request['run_id'];result=load(out/'terminal.json')
    assert result['execution']=='completed'and result['validity']=='valid'and result['complete_observations']==8
    assert result['threshold']==request['fixed_threshold']and result['model_revision']==request['source_model_revision']and file_record(source)==before
    spec,observations=load_physical_model_data_evaluation(out/'native/evaluation.json')
    _,old_observations=load_physical_model_data_evaluation(original_root/'native/evaluation.json')
    control=next(o for o in observations if o['label']=='target');old_control=next(o for o in old_observations if o['label']=='target')
    comparison=compare_trial_responses(old_control,control,model,physical_data=True)
    assert comparison['response_preserved']
    metrics=load(out/'audit.json')['metrics'];write(c/'timing.json',summarize_trial_timing(spec,observations,metrics))
    write(c/'terminal.json',dict(kind='timelearner_Classic_third_pulse_frozen_sensitivity_result',schema_version=1,evaluation=result,
          target_comparison=comparison,design=design,conditions=file_record(c/'conditions.json'),source_unchanged=True,
          source_training_outcome='budget_exhausted',threshold_selected_on_original_matrix=True,new_Train=False,
          calibration_performed=False,independent_holdout=False,new_positive_classes=0,scientific_verdict=None))
except BaseException as error:
    write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
