"""Declare all main AX evaluations; no runnable model binding is invented."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
OUTPUT=BASE+'P6/main-axone-evaluation-source-v1/'
INDEX=BASE+'P6/main-axone-evaluation-index.json'
PROTOCOL=BASE+'protocols/P6-main-axone-evaluation-source-v3.json'
ADMISSION=BASE+'protocols/P6-main-axone-evaluation-admission-v5.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PLAN_TESTS=['RejectsUnboundSource','AdmitsAuditedNegativeDomain','RejectsChangedCalSize',
            'RejectsTestSelection','RejectsChangedFingerprint','RejectsMissingTrainingAudit',
            'AdmitsStandardAnalysisStatus','RejectsAnalysisStatusForNative','RejectsIncompleteAnalysisStatus',
            'AdmitsRecoveredParent','RejectsPromotedRecoveredTrainNative','RecoveredLineageUsesOriginalTraining',
            'RejectsChangedRecoveredTrainingOutcome','RejectsChangedRecoveredArchive','RejectsUnknownParentProvenance',
            'RejectsChangedRecoveryManifest','RejectsNewTrainingRecovery',
            'AdmitsBothRetainedParents','RejectsPromotedRetainedNative','RejectsRetainedCaptureClaim',
            'RejectsChangedRetainedArchive','RejectsNewTrainingRetained','RejectsUnknownRetainedCase',
            'RejectsChangedRetainedReadback','RetainedLineageUsesOriginalFailedTraining']


def need(value,reason):
    if not value:raise ValueError(reason)


def validate(c,condition,corpus):
    need(c['kind']=='axone_main_evaluation_configuration' and c['runtime_execution_allowed'] is True,'main_eval_bound_configuration_required')
    need(c['id']==condition['id'] and condition['method']=='axone' and
        c['source_input_fingerprint_sha256']==condition['input_fingerprint_sha256'] and c['corpus_record']==condition['corpus_record'] and
        c['frequency_hz']==condition['frequency_hz']==corpus['frequency_hz']==20000 and c['end_tick']==30000,'main_eval_input_binding_changed')
    need(len(corpus['calibration_foils'])==16 and len(corpus['independent_test_foils'])==256 and len(corpus['historical_matrix'])==8 and
        c['maximum_calibration_presentations']==51 and c['test_windows']==257 and c['historical_windows']==8 and c['cold_target_replay_windows']==1 and
        c['minimum_threshold']==1e-9 and c['maximum_threshold']==1. and c['evaluate_failed_training_as_diagnostic'] is True and
        c['test_used_for_selection'] is False and c['training_attestation_transferred'] is False,'main_eval_scope_or_threshold_policy_changed')
    b=c['training_binding']
    need(isinstance(b,dict) and b.get('provenance_kind','direct_training_v1') in
        ('direct_training_v1','physical_reconstruction_v1','retained_training_payload_v1'),'main_eval_unknown_parent_provenance')
    if b.get('provenance_kind')=='retained_training_payload_v1':
        from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import CASES
        need(c['id'] in CASES and b.get('training_native_execution_verified') is False and
            b.get('diagnostic_due_to_parent_capture') is True,'main_eval_retained_parent_finite_diagnostic_required')
    need(isinstance(b,dict) and b.get('analysis_complete') is True and b.get('case_id')==c['id'] and
        type(b.get('training_complete')) is bool and b.get('source_input_fingerprint_sha256')==condition['input_fingerprint_sha256'],
        'main_eval_independent_training_audit_required')


def generate(source,output):
    need(not output.exists(),'main_eval_fresh_output_required');output.mkdir(parents=True)
    files=[]
    def write(name,value):
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files.append(name)
        return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}
    manifest=json.loads((source/(BASE+'P4/main-matrix-inputs-v1/manifest.json')).read_bytes())
    configurations={}
    for record in manifest['cases']:
        raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==record['canonical_lf_sha256'],'main_eval_source_input_changed')
        condition=json.loads(raw)
        if condition['method']!='axone':continue
        case_id=condition['id']
        config={'kind':'axone_main_evaluation_source_configuration','schema_version':1,'id':case_id,
            'method':'axone','role':'closed_main_training_outcome',
            'runtime_execution_allowed':False,'status':'awaiting_closed_main_training_and_independent_audit',
            'source_condition_record':record,'source_input_fingerprint_sha256':condition['input_fingerprint_sha256'],
            'corpus_record':condition['corpus_record'],'frequency_hz':20000,'end_tick':30000,
            'data_root':r'E:\Nmsdk-AxoneTimeLearner-Data','archive_id':'7d37d9df-beda-4bdd-9cc2-7068e364f154',
            'training_binding':None,'execution_limits':None,'maximum_calibration_presentations':51,
            'minimum_threshold':1e-9,'maximum_threshold':1.,'test_windows':257,'historical_windows':8,'cold_target_replay_windows':1,
            'evaluate_failed_training_as_diagnostic':True,'test_used_for_selection':False,'training_attestation_transferred':False,
            'model_execution_performed':False,'scientific_result':None}
        configurations[case_id]=write(OUTPUT+case_id+'.json',config)
    need(len(configurations)==260,'main_eval_axone_inventory_changed')
    write(INDEX,{'kind':'axone_main_evaluation_index','schema_version':1,'runtime_execution_allowed':False,
        'configurations':configurations,'training_before_calibration_and_test':True,'model_execution_performed':False})
    old=json.loads((source/(BASE+'protocols/P4-main-axone-training-source-v1.json')).read_bytes())
    names={r['workspace_path'] for r in old['source_records']}
    names.update(r['workspace_path'] for r in configurations.values());names.add(INDEX)
    names.update([SCRIPTS+'generate_main_axone_evaluation_source.py',SCRIPTS+'Prepare-Server15MainEvaluationSource.py',
        'Tests/Integration/Support/AxoneMainEvaluationPlan.h','Tests/Integration/Support/AxoneMainEvaluation.inc',
        'Docs/StructTrain/AxoneTimeLearner/MainAxoneEvaluationProtocol.ru.md',
        SCRIPTS+'main_evaluation_audit.py',SCRIPTS+'main_training_audit.py',SCRIPTS+'Prepare-Server15MainEvaluationAudit.py',
        SCRIPTS+'main_evaluation_lineage.py',SCRIPTS+'Analyze-Server15MainEvaluation.py',SCRIPTS+'Test-Server15MainEvaluationLineage.py'])
    names.update(SCRIPTS+n for n in ('main_recovered_evaluation.py','main_retained_training_parent.py','main_recovered_training.py','main_physical_recovery.py',
        'bind_main_axone_evaluation.py','Analyze-Server15CanonicalStudy.py','run_main_evaluation_pipeline.py',
        'main_evaluation_group_admission.py','main_evaluation_group_state.py','run_main_evaluation_native_group.py',
        'native_input_bundle.py','main_evaluation_input_contract.py','test_main_evaluation_input_contract.py',
        'main_evaluation_first_execution.py','test_main_evaluation_first_execution.py'))
    names.update(('Tests/Integration/Support/AxoneMainRecoveredEvaluation.h',BASE+'P6/recovered-parent-fixture-v1.json'))
    names.add('Tests/Integration/Support/AxoneMainRetainedTrainingParent.h')
    names.add('Docs/StructTrain/AxoneTimeLearner/P6RetainedTrainingParentProtocol-20261205.ru.md')
    names.add(BASE+'P6/first-execution-after-0e7b1271-v1/registration.json')
    names.update(BASE+'P6/retained-parent-fixtures-v1/s'+seed+'.json' for seed in ('04','05'))
    names.update('Tests/Integration/Support/'+n for n in ('AxoneMainPlanPrimitives.h','AxoneMainEvaluationEvidence.h'))
    records=[]
    for name in sorted(names):
        path=output/name if (output/name).exists() else source/name;raw=path.read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    body={'schema_version':1,'test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'maximum_evaluation_windows_per_condition':317,'maximum_evaluation_samples_per_condition':317*30001,
        'maximum_all_conditions_windows':260*317,'model_execution_performed':False,'scientific_result':None,
        'source_version':3,'configuration_source_version':1,'previous_source_protocol_id':'P6-main-axone-evaluation-source-v2',
        'admission_uses_immutable_prototype_not_runtime_selector':True}
    write(PROTOCOL,dict(body,kind='axone_main_evaluation_source_declaration',protocol_id='P6-main-axone-evaluation-source-v3',
        runtime_execution_allowed=False,expected_test_ids=['P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+k for k in sorted(configurations)]))
    write(ADMISSION,dict(body,kind='axone_main_evaluation_admission_v5_contract',protocol_id='P6-main-axone-evaluation-admission-v10',
        runtime_execution_allowed=True,model_calculate_called_by_tests=False,expected_test_ids=['P6MainPlan.'+name for name in PLAN_TESTS]))
    return files
