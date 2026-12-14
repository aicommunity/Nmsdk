"""Recognize the independently audited P5 reader repair without changing models."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

NATIVE_COMMIT='0a8795faaffcb0b01921334ae2c899b70ce8da05'
READER_COMMIT='ebe73005a0da134be5e1e5810caa726bce8381b3'
READER_SHA='68a79e3c4e9b663116e5083c3cf91b249089f387d790e29ec6e28296a8aa279c'
REPAIR_DRIVER_SHA='a49966075b0bc5138a78a23fbac61e61f1838681c076baca1313e8ff5db1f9db'
CONTINUATION_DRIVER_SHA='d5f4b26324d7012cbe41c203dc2989f47445a703c53edb70413b22f3a09eeb60'
CONTINUATION_PLAN_SHA='d4bb99ce05a690ad366e9d055786cfd4ca86861ae2464e62054a1c8ae8de9608'
LEGACY_SOURCES={
    'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp':
        '9cc9ecd0d61288c63d04546780c1450df869dcc830e1f24de6a6bbf601083416',
    'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp':
        'fe724874b5c468f2f9263f3b934f669e039e54699e7f67327a12aeda11d06972',
    'Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp':
        '00c65c4981aebc8ba4f6ccd6c511b4110832e6a7257eba7ad036c684dd24dfc0'}
MUTATIONS={'false_local_event_increment','false_raw_source','false_actual_batch_readback',
    'stale_nonempty_source_end_cache','unknown_history_cache_scope','unregistered_unlabelled_history_cache'}


def need(value,reason):
    if not value:raise RuntimeError('local_eval_reader_'+reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def read(path):return json.loads(Path(path).read_bytes())


def validate_reader_provenance(analysis,folder,source,source_closure,native_pointer_sha256):
    """Called only after full native/analysis archive and parent checks succeed.

    The historical frozen-SDK reader rule remains available. A posthoc reader
    is admitted only by the exact published registration and actual file bytes.
    This function does not claim that a sealed archive alone proves science.
    """
    original=sha((source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalM4Study.py').read_bytes())
    if analysis.get('producer_sha256')==original:
        if (folder/'analysis-producer.py').exists():
            need(sha((folder/'analysis-producer.py').read_bytes())==original,'claimed_sdk_reader_differs_from_actual_copy')
        return {'kind':'frozen_sdk_reader','producer_sha256':original}
    need(analysis.get('producer_sha256')==READER_SHA and analysis.get('reader_source_commit')==READER_COMMIT,
         'unregistered_external_revision')
    need(source_closure.get('root',{}).get('head')==NATIVE_COMMIT,'registered_native_revision_required')
    need(sha((folder/'analysis-producer.py').read_bytes())==READER_SHA,'actual_producer_copy_changed')
    registration=read(folder/'reader-registration.json')
    need(registration.get('kind')=='axone_p5_history_reader_registration' and registration.get('schema_version')==1 and
        registration.get('reader_source_commit')==READER_COMMIT and registration.get('reader_sha256')==READER_SHA and
        registration.get('native_source_commit')==NATIVE_COMMIT and registration.get('native_pointer_sha256')==native_pointer_sha256 and
        registration.get('model_reexecuted') is False,'registration_does_not_bind_actual_parent')
    driver=sha((folder/'controller-producer.ps1').read_bytes())
    need(registration.get('source_producer_sha256')==driver,'actual_controller_copy_changed')
    if analysis.get('span_ms')==25:
        need(driver==REPAIR_DRIVER_SHA and registration.get('original_failed_analysis_preserved') is True,
             'unregistered_span25_repair_driver')
    else:
        need(analysis.get('span_ms') in (50,100,200,480) and driver==CONTINUATION_DRIVER_SHA and
            registration.get('continuation_plan_sha256')==CONTINUATION_PLAN_SHA,'unregistered_continuation_driver')
        need(sha((folder/'continuation-plan.json').read_bytes())==CONTINUATION_PLAN_SHA,'actual_continuation_plan_changed')
        plan=read(folder/'continuation-plan.json')
        need(plan.get('training_source_commit')==NATIVE_COMMIT and plan.get('reader_source_commit')==READER_COMMIT and
            plan.get('reader_sha256')==READER_SHA and plan.get('remaining_spans_ms')==[50,100,200,480] and
            plan.get('repeat_completed_models') is False and plan.get('new_dendritic_training') is False,'continuation_scope_changed')
    scope=analysis.get('history_cache_semantics',{})
    need(scope.get('scope')=='native_cache_at_window_end' and scope.get('legacy_exact_code_registered') is True and
        scope.get('code_records')==LEGACY_SOURCES,'cache_semantics_or_native_code_changed')
    for name,digest in LEGACY_SOURCES.items():
        need(sha((source/name).read_bytes().replace(b'\r\n',b'\n'))==digest,'actual_native_source_changed:'+name)
    conditions=analysis.get('conditions',[])
    need(len(conditions)==10 and all(type(c.get('presentations')) is int and c['presentations']>0 for c in conditions),
         'complete_scientific_conditions_required')
    windows=sum(c['presentations'] for c in conditions)
    teacher_windows=sum(c['presentations'] for c in conditions if c.get('method')=='physical_teacher')
    need(scope.get('source_rows_validated')==windows==analysis.get('actual_training_windows') and
        scope.get('teacher_rows_validated')==teacher_windows and analysis.get('actual_training_samples')==windows*30001,
         'complete_history_row_coverage_required')
    mutations=analysis.get('mutation_checks',[])
    need(len(mutations)==len(MUTATIONS) and {m.get('id') for m in mutations}==MUTATIONS and
        all(m.get('rejected') is True for m in mutations),'all_registered_mutation_checks_required')
    return {'kind':'registered_p5_history_cache_reader','reader_source_commit':READER_COMMIT,
        'producer_sha256':READER_SHA,'native_source_commit':NATIVE_COMMIT,'controller_sha256':driver,
        'registration_sha256':sha((folder/'reader-registration.json').read_bytes())}
