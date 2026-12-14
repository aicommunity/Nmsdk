"""Prepare one source-bound Cal packet; never start models or repeat Cal."""
import argparse
import hashlib
import json
from pathlib import Path

from .dendr_condition_requests import PREFIX, encoded
from .external_archive import resolve, store
from .generated_metadata import write_json_record
from .native_evidence import load, require

WORKERS = ('dendr_calibration_condition.py', 'dendr_evaluation.py',
    'dendr_closed_publication.py', 'contained_process.py', 'contained_runner.py','dendr_cas_publication.py')


def stage_Cal(sdk, context, training_job_id, worker_host, campaign, *, compact=False):
    sdk = Path(sdk).resolve(strict=True); root = context.checked()
    require(worker_host in ('Elder', 'Jump12', 'Worker4', 'M40') and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in training_job_id) and training_job_id and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign) and 0 < len(campaign) <= 32,
        'Cal_request_host_or_identity')
    # Condition Train names can contain underscores. Preserve exactly those
    # safe names as well as the older resource-pilot names.
    return _stage(sdk, context, root, training_job_id, worker_host, campaign,compact=compact)


def _stage(sdk, context, root, training_job_id, worker_host, campaign, *, compact=False):
    published = root/'runs'/training_job_id
    terminal_ref = load(published/'terminal.json.archive.json')
    result_ref = load(published/'scientific-result.json.archive.json')
    physical_ref = load(published/'physical-model.json.archive.json')
    terminal, result = [load(resolve(r, context)) for r in (terminal_ref, result_ref)]
    primary_kinds = ('dendr_timelearner2_resource_pilot_result','dendr_timelearner2_condition_Train_result')
    control_kinds = ('dendr_timelearner2_frequency_control_result','dendr_timelearner2_condition_frequency_control_result')
    require(terminal['kind'] in primary_kinds + control_kinds, 'Cal_request_unknown_training_terminal_role')
    control = terminal['kind'] in control_kinds
    if 'conditional_frequency_control' in result:
        require(result['conditional_frequency_control'] is control, 'Cal_request_frequency_role_mismatch')
    require(terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and
        result['scientific_trains'] == 1 and result['full_source_join_verified'] and
        not result['calibration_or_test_executed'] and result['frequency_decision_before_cal_or_test'],
        'Cal_request_requires_completed_retained_training')
    identity = result['condition_id']; frequency = result['frequency_hz']
    condition = load(sdk/PREFIX/'method-matrix-source-v1'/(identity+'.json'))
    require(condition['id'] == identity and frequency in (2000, 20000), 'Cal_request_condition_identity')
    intent = root/'runs/study-control/evaluation-intents'/(identity+'-f'+str(frequency)+'-Cal.json')
    if intent.exists():
        return dict(status='existing_Cal_intent_preserved', intent=load(intent),
            condition_id=identity, frequency_hz=frequency, native_model_calls=0)
    index = load(resolve(terminal['publication']['references']['bundle/bundle.json'], context))
    require(index['members']['controller/result.json'] == dict(bytes=result_ref['bytes'], sha256=result_ref['sha256']),
        'Cal_request_training_result_index_join')
    initial_revision=result.get('initial_model_revision')
    if initial_revision is None:
        original=load(root/'incoming'/training_job_id/'request.json');raw=encoded(original)
        require(index['members']['controller/declaration.json']==dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
            'Cal_request_original_declaration_index_join')
        initial_revision=original.get('initial_model_revision')
    matches = sorted(name for name, record in index['members'].items()
        if record == dict(bytes=physical_ref['bytes'], sha256=physical_ref['sha256']))
    require(matches, 'Cal_request_physical_model_not_in_training_source')
    corpus = load(sdk/PREFIX/'measured-corpus-v1'/('span'+str(condition['nominal_span_ms'])+'-f'+str(frequency)+'.json'))
    decision = dict(kind='dendr_timelearner2_frequency_decision_lock', schema_version=1,
        condition_id=identity, frequency_hz=frequency, training_result=result_ref, training_terminal=terminal_ref,
        control_20000_required=result['frequency_control_20000_eligible'], Cal_or_Test_used=False,
        conditional_frequency_control=control,
        reason='valid_algorithm_stop_without_declared_convergence' if result['frequency_control_20000_eligible'] else
            'no_additional_frequency_control_for_this_saved_realization')
    decision_path = root/'runs/study-control/frequency-decisions'/(identity+'-f'+str(frequency)+'.json')
    decision_path.parent.mkdir(parents=True, exist_ok=True); raw = encoded(decision)
    if decision_path.exists(): require(decision_path.read_bytes() == raw, 'Cal_request_frequency_decision_changed')
    else:
        with decision_path.open('xb') as stream: stream.write(raw)
    decision_ref = store(decision_path, context)
    sidecar = decision_path.with_name(decision_path.name+'.archive.json')
    if sidecar.exists(): require(load(sidecar) == decision_ref, 'Cal_request_frequency_reference_changed')
    else: write_json_record(sidecar, decision_ref, output_root=sidecar.parent)
    source = Path(__file__).parent
    files = {name:(source/name).read_bytes() for name in WORKERS}
    files.update({'condition.json':encoded(condition), 'corpus.json':encoded(corpus)})
    if compact:
        from .dendr_compact_calibration import admission
        require(worker_host=='Worker4','compact_Cal_host')
        compact_admission=admission(context,result)
        files['dendr_compact_calibration.py']=(source/'dendr_compact_calibration.py').read_bytes()
    job = 'cal-'+identity+'-f'+str(frequency)+'-'+campaign
    runtime_admission = None
    if worker_host != 'Elder':
        gate = {'Jump12':'jump12-relocated-runtime-gate-20261207-a1',
            'Worker4':'worker4-relocated-runtime-gate-20261210-a1','M40':'m40-relocated-runtime-gate-20261210-a1'}[worker_host]
        runtime_admission = load(root/'runs'/gate/'admission.json.archive.json')
    q = dict(kind='dendr_timelearner2_condition_Cal', schema_version=1, job_id=job,
        unit='dendr-timelearner2-'+job, worker_host=worker_host, condition_id=identity,
        archive_id=context.archive_id, storage_id=context.storage_id,
        worker_sha256=hashlib.sha256(files['dendr_calibration_condition.py']).hexdigest(),
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},
        primary_terminal=terminal_ref, primary_result=result_ref, physical_model=physical_ref,
        source_member=matches[0], frequency_decision=decision_ref, runtime_admission=runtime_admission,
        initial_declared_training_model_revision=initial_revision,
        contract_admission=load(root/'runs/evaluation-contract-gate-20261210-a1/admission.json.archive.json'),
        maximum_physical_windows=51, maximum_evaluation_windows=317, Test_launched=False,
        scientific_trains=0, technical_repeat=False,executor_local_restoration=worker_host in ('Jump12','M40'),phase_scoped_cas_reservation=True)
    files['request.json'] = encoded(q)
    if compact:
        q.update(compact_calibration=True,compact_calibration_admission=compact_admission)
        files['request.json']=encoded(q)
    output = root/'incoming'/job; output.mkdir(exist_ok=True)
    for name, raw in files.items():
        target = output/name
        if target.exists(): require(target.read_bytes() == raw, 'Cal_request_prepared_packet_changed')
        else:
            with target.open('xb') as stream: stream.write(raw)
    require({p.name for p in output.iterdir()} == set(files), 'Cal_request_extra_packet_file')
    return dict(status='prepared_not_launched', job_id=job, condition_id=identity, frequency_hz=frequency,
        request_sha256=hashlib.sha256(files['request.json']).hexdigest(), native_model_calls=0)


def stage_Test(sdk,context,lock_reference,proposal_reference,identity,frequency,worker_host,campaign,contract_admission):
    """Prepare only a model already in the complete immutable global lock."""
    from .dendr_evaluation_lock import check,key
    from .dendr_execution_profiles import test_profile
    sdk=Path(sdk).resolve(strict=True);root=context.checked()
    require(worker_host in ('Elder','Jump12','Worker4','M40') and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign) and 0<len(campaign)<=32,
        'Test_request_host_or_campaign')
    lock=load(resolve(lock_reference,context));proposal=load(resolve(proposal_reference,context))
    require(lock['proposal_reference']==proposal_reference,'Test_request_global_proposal_reference_changed')
    matches=[e for e in lock['inventory'] if e['inventory_key']==key(identity,frequency)]
    require(len(matches)==1,'Test_request_model_not_in_global_lock');entry=matches[0];sources=entry['sources']
    check(lock,proposal,identity=identity,frequency=frequency,Cal_result=sources['Cal_result'],frozen_model=sources['frozen_model'])
    require(worker_host!='Worker4' or frequency==2000,'Test_request_Worker4_20000_profile_not_admitted')
    profile=test_profile(worker_host,frequency)
    intent=root/'runs/study-control/evaluation-intents'/(key(identity,frequency)+'-Test.json')
    if intent.exists():
        previous=load(intent)
        require(previous['Cal_result']==sources['Cal_result'] and previous['frozen_model']==sources['frozen_model'],
            'Test_request_existing_intent_has_different_model')
        return dict(status='existing_Test_intent_preserved',intent=previous,native_model_calls=0)
    admission=load(resolve(contract_admission,context))
    require(admission['kind']=='dendr_timelearner2_Test_lock_contract_admission' and admission['validity']=='valid' and
        admission['tests']>=10 and admission['failures']==admission['errors']==admission['skipped']==0,
        'Test_request_lock_contract_not_admitted')
    execution_ref=load(root/'runs/test-execution-contract-gate-20261210-a1/admission.json.archive.json')
    execution=load(resolve(execution_ref,context))
    require(execution['kind']=='dendr_timelearner2_Test_execution_contract_admission' and
        execution['validity']=='valid' and execution['tests']==6 and
        execution['failures']==execution['errors']==execution['skipped']==0 and
        execution['real_source_readers_inside_positive_owned_Main'] is True and
        len(execution['actual_retained_Cal_sources'])==8 and execution['native_model_calls']==0,
        'Test_request_execution_contract_not_admitted')
    condition=load(sdk/PREFIX/'method-matrix-source-v1'/(identity+'.json'))
    corpus=load(sdk/PREFIX/'measured-corpus-v1'/('span'+str(condition['nominal_span_ms'])+'-f'+str(frequency)+'.json'))
    names=('dendr_test_condition.py','dendr_evaluation.py','dendr_variant_selection.py','dendr_evaluation_lock.py',
        'dendr_closed_publication.py','contained_process.py','contained_runner.py','dendr_execution_profiles.py')
    source=Path(__file__).parent;files={n:(source/n).read_bytes() for n in names};files['corpus.json']=encoded(corpus)
    job='test-'+identity+'-f'+str(frequency)+'-'+campaign
    runtime_admission=None
    if worker_host!='Elder':
        gate=profile['runtime_gate']
        runtime_admission=load(root/'runs'/gate/'admission.json.archive.json')
    q=dict(kind='dendr_timelearner2_locked_condition_Test',schema_version=2,job_id=job,unit='dendr-timelearner2-'+job,
        worker_host=worker_host,condition_id=identity,frequency_hz=frequency,archive_id=context.archive_id,storage_id=context.storage_id,
        preTest_lock=lock_reference,variant_proposal=proposal_reference,Cal_result=sources['Cal_result'],
        physical_model=sources['frozen_model'],runtime_admission=runtime_admission,lock_contract_admission=contract_admission,
        execution_contract_admission=execution_ref,
        worker_sha256=hashlib.sha256(files['dendr_test_condition.py']).hexdigest(),
        files={n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()},
        maximum_new_physical_windows=266,maximum_total_evaluation_windows=317,scientific_trains=0,automatic_retry=False,
        execution_profile=profile)
    files['request.json']=encoded(q);output=root/'incoming'/job;output.mkdir(exist_ok=True)
    for name,raw in files.items():
        target=output/name
        if target.exists():require(target.read_bytes()==raw,'Test_request_existing_packet_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    require({p.name for p in output.iterdir()}==set(files),'Test_request_extra_packet_file')
    return dict(status='prepared_not_launched',job_id=job,condition_id=identity,frequency_hz=frequency,
        request_sha256=hashlib.sha256(files['request.json']).hexdigest(),native_model_calls=0)


if __name__ == '__main__':
    from .dendr_study import contexts
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk', type=Path); parser.add_argument('storage_configuration', type=Path)
    parser.add_argument('training_job_id'); parser.add_argument('worker_host', choices=('Elder','Jump12','Worker4','M40'))
    parser.add_argument('campaign'); args = parser.parse_args()
    print(json.dumps(stage_Cal(args.sdk, contexts(load(args.storage_configuration))['primary'],
        args.training_job_id, args.worker_host, args.campaign)))
