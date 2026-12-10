"""Bind the fixed F1/F5 decision to all 160 actual comparison Test archives.

No model calls, variant reselection or raw-trace re-audit. The existing Test
workers independently read their complete observations. This collector verifies
their immutable publications and applies the already declared paired rule.
"""
import json
import hashlib
from pathlib import Path
import sys

from . import dendr_evaluation_lock as locking
from .dendr_variant_selection import accept_after_Test
from .external_archive import resolve,store
from .native_evidence import load,require

GIB=1024**3


def inventory(matrix,lock,proposal):
    required=locking.required_primary_conditions(matrix)
    entries={e['inventory_key']:e for e in lock['inventory']};expected={}
    for identity,c in required.items():
        frequency=2000 if c['receiver_capacity_f']==1e-9 else 20000;key=locking.key(identity,frequency)
        require(key in entries,'postTest_missing_comparison_lock_entry')
        item=entries[key];sources=item['sources']
        require(locking.check(lock,proposal,identity=identity,frequency=frequency,
            Cal_result=sources['Cal_result'],frozen_model=sources['frozen_model'])==item and
            item['conditional_frequency_control'] is False,'postTest_primary_comparison_lock_changed')
        expected[key]=item
    require(len(expected)==160,'postTest_all_160_comparison_models_required')
    return expected


def index_join(index,member,reference):
    require(index['members'].get(member)==dict(bytes=reference['bytes'],sha256=reference['sha256']),
        'postTest_archived_member_join')


def check_case(science,terminal,phases,item,proposal_reference):
    row=item['selection_row'];sources=item['sources']
    require(terminal['kind']=='dendr_timelearner2_locked_Test_terminal' and terminal['execution']=='completed' and
        terminal['validity']=='valid' and terminal['scientific_trains']==0 and
        science['kind']=='dendr_timelearner2_locked_Test_result' and science['schema_version']==1,
        'postTest_closed_Test_required')
    require(science['condition_id']==terminal['condition_id']==row['condition_id'] and
        science['frequency_hz']==terminal['frequency_hz']==row['frequency_hz'] and
        science['variant_proposal']==proposal_reference and science['Cal_result']==sources['Cal_result'] and
        science['frozen_model']==sources['frozen_model'] and science['frozen_model_revision']==row['frozen_revision'] and
        science['calibration_success']==row['calibration_success'] and science['diagnostic_training']==(not row['training_converged']),
        'postTest_frozen_source_changed')
    require(science['scientific_trains']==0 and science['native_execution_attested_separately'] is True and
        science['threshold_or_variant_changed'] is False and science['original_Train_or_Cal_changed'] is False and
        science['new_physical_windows']==266 and science['Cal_physical_windows']==item['Cal_physical_windows'] and
        science['total_evaluation_physical_windows']==terminal['total_evaluation_physical_windows']==item['Cal_physical_windows']+266 and
        science['total_evaluation_physical_windows']<=317,'postTest_budget_or_immutable_source_changed')
    for phase,count in (('Test',257),('Historical',8),('ColdTarget',1)):
        result=phases[phase]
        require(result==science[phase] and result['physical_windows']==count and result['full_primary_checked'] is True,
            'postTest_complete_phase_source_changed')
        if phase=='ColdTarget':
            require(result['kind']=='dendr_timelearner2_single_cold_target_control' and result['classification'] in ('TP','FN') and
                result['multilabel_criterion_assessed'] is False and result['model_revision']==row['frozen_revision'],
                'postTest_cold_target_scope_changed')
        else:
            require(result['kind']=='dendr_timelearner2_independent_evaluation' and result['phase']==phase and
                result['actual_source_intervals_checked'] is True and result['metrics']['validity']=='valid' and
                result['metrics']['model_revision']==row['frozen_revision'] and result['metrics']['effective_threshold']==row['frozen_threshold'] and
                len(result['metrics']['trials'])==count,'postTest_Test_or_Historical_model_changed')
            expected={'matrix_0'}|{f'test_{i:03}' for i in range(256)} if phase=='Test' else {f'matrix_{i}' for i in range(8)}
            trials=result['metrics']['trials']
            require({t['sample_id'] for t in trials}==expected and all(
                t['label']==('target' if t['sample_id']=='matrix_0' else 'foil') and
                t['classification'] in (('TP','FN') if t['sample_id']=='matrix_0' else ('TN','FP')) for t in trials),
                'postTest_complete_pattern_inventory_required')
    return dict(frozen_model=sources['frozen_model'],result=phases['Test'])


def collect(context,matrix,lock_reference,proposal_reference,Test_job_ids,main,lease):
    require(len(Test_job_ids)==160 and len(set(Test_job_ids))==160,'postTest_exact_160_unique_Test_jobs_required')
    require(sys.platform=='linux','postTest_source_readers_require_compute_host')
    owned=main.owned_lease(lease['token'])
    require(owned['state']=='held' and owned['demands']['slots']>=1 and owned['demands']['memory_bytes']>=8*GIB,
        'postTest_positive_owned_Main_8GiB_required')
    root=context.checked();cache={};bytes_read=0
    def read(ref):
        nonlocal bytes_read
        require(0<ref['bytes']<=16*1024**2,'postTest_bounded_result_metadata_required')
        if ref['sha256'] not in cache:
            bytes_read+=ref['bytes'];require(bytes_read<=GIB,'postTest_metadata_inventory_ceiling')
            cache[ref['sha256']]=load(resolve(ref,context))
        main.heartbeat(lease['token'],ttl_seconds=21600)
        return cache[ref['sha256']]
    lock=read(lock_reference);proposal=read(proposal_reference)
    require(lock['proposal_reference']==proposal_reference,'postTest_proposal_reference_changed')
    expected=inventory(matrix,lock,proposal);observed=set();evaluations={};evidence=[];replay=[]
    for job in sorted(Test_job_ids):
        require(type(job) is str and 0<len(job)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job),
            'postTest_job_identity')
        published=root/'runs'/job
        refs={label:load(published/(label+'.json.archive.json')) for label in
            ('terminal','scientific-result','Test-result','Historical-result','ColdTarget-result','cold-replay-comparison')}
        terminal=read(refs['terminal']);science=read(refs['scientific-result'])
        key=locking.key(science['condition_id'],science['frequency_hz'])
        require(key in expected and key not in observed,'postTest_foreign_control_or_duplicate_model');observed.add(key)
        item=expected[key]
        actual_lock=read(science['preTest_lock'])
        require(actual_lock['proposal_reference']==proposal_reference and locking.check(actual_lock,proposal,
            identity=science['condition_id'],frequency=science['frequency_hz'],Cal_result=item['sources']['Cal_result'],
            frozen_model=item['sources']['frozen_model'])==item,'postTest_inventory_extension_changed_model')
        publication=terminal['publication'];v=publication['packing']['verification'];restored=publication['restoration']
        require(v['all_original_bytes_verified'] is True and restored['source_archive_modified'] is False and
            restored['archive_members_verified']==v['files'],'postTest_publication_not_fully_restored')
        index=read(publication['references']['bundle/bundle.json']);index_join(index,'controller/result.json',refs['scientific-result'])
        phases={}
        for phase in ('Test','Historical','ColdTarget'):
            ref=refs[phase+'-result'];index_join(index,'controller/cases/'+phase+'/independent-evaluation.json',ref);phases[phase]=read(ref)
        index_join(index,'controller/cold-replay-comparison.json',refs['cold-replay-comparison'])
        require(read(refs['cold-replay-comparison'])==science['cold_replay'],'postTest_cold_replay_source_changed')
        evaluation=check_case(science,terminal,phases,item,proposal_reference)
        if science['condition_id'] in {r['condition_id'] for r in proposal['records']}:evaluations[science['condition_id']]=evaluation
        evidence.append(dict(job_id=job,inventory_key=key,references=refs,preTest_lock=science['preTest_lock'],
            index=publication['references']['bundle/bundle.json'],raw_traces_reaudited_here=False))
        replay.append(dict(inventory_key=key,result=science['cold_replay']))
    require(observed==set(expected),'postTest_incomplete_primary_comparison_inventory')
    accepted=accept_after_Test(proposal,evaluations)
    return dict(kind='dendr_timelearner2_archived_postTest_acceptance',schema_version=1,
        preTest_lock=lock_reference,variant_proposal=proposal_reference,decision=accepted,
        complete_primary_comparison_models=160,paired_F_F1_F5_Test_models=120,
        source_evidence=evidence,cold_replay_results=replay,
        completed_calibrated_comparison_models=sum(i['selection_row']['calibration_success'] for i in expected.values()),
        converged_comparison_models=sum(i['selection_row']['training_converged'] for i in expected.values()),
        criterion_acceptance_is_not_proof_of_universal_convergence=True,raw_traces_reaudited_here=False,
        native_model_calls=0,new_physical_windows=0,alternative_variant_selected_after_Test=False,scientific_verdict=None)


def publish(context,matrix,lock_reference,proposal_reference,Test_job_ids,output,main,lease):
    """Revalidate real sources here; a caller-supplied result cannot be sealed."""
    result=collect(context,matrix,lock_reference,proposal_reference,Test_job_ids,main,lease)
    output=Path(output);raw=(json.dumps(result,indent=2,allow_nan=False)+'\n').encode()
    if output.exists():require(output.read_bytes()==raw,'postTest_existing_decision_changed')
    else:
        with output.open('xb') as stream:stream.write(raw)
    ref=store(output,context);seals=context.checked()/'runs/study-control/postTest-decisions';seals.mkdir(exist_ok=True)
    for name,value in [('variant-acceptance.json',raw),('variant-acceptance.json.archive.json',(json.dumps(ref,indent=2)+'\n').encode())]:
        path=seals/name
        if path.exists():require(path.read_bytes()==value,'postTest_named_decision_or_proposal_changed')
        else:
            with path.open('xb') as stream:stream.write(value)
    return ref


def stage(sdk,context,lock_reference,proposal_reference,Test_job_ids,job_id,worker_host):
    """Management prepares bytes only after 160 real terminals; no Test decoding."""
    require(len(Test_job_ids)==160 and len(set(Test_job_ids))==160,'postTest_exact_160_unique_Test_jobs_required')
    require(worker_host in ('Elder','M40','Worker4'),'postTest_unadmitted_executor')
    for value in [job_id,*Test_job_ids]:
        require(type(value) is str and 0<len(value)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in value),
            'postTest_stage_job_identity')
    from .dendr_condition_requests import load_matrix
    root=context.checked();seals=root/'runs/study-control/preTest-locks'
    require(load(seals/'variant-proposal.json.archive.json')==proposal_reference and
        any(load(p)==lock_reference for p in seals.glob('*.json.archive.json')),'postTest_named_preTest_seal_required')
    lock=load(resolve(lock_reference,context));proposal=load(resolve(proposal_reference,context))
    require(lock['proposal_reference']==proposal_reference,'postTest_proposal_reference_changed')
    expected=inventory(load_matrix(sdk),lock,proposal);observed=set()
    for job in Test_job_ids:
        published=root/'runs'/job;ref=load(published/'terminal.json.archive.json')
        require(ref['bytes']<=1024**2,'postTest_stage_compact_terminal_required');end=load(resolve(ref,context))
        require(end['kind']=='dendr_timelearner2_locked_Test_terminal' and end['execution']=='completed' and
            end['validity']=='valid' and end['scientific_trains']==0,'postTest_stage_closed_Test_required')
        key=locking.key(end['condition_id'],end['frequency_hz'])
        require(key in expected and key not in observed,'postTest_stage_primary_comparison_inventory');observed.add(key)
        require(all((published/(n+'.json.archive.json')).is_file() for n in
            ('scientific-result','Test-result','Historical-result','ColdTarget-result','cold-replay-comparison')),
            'postTest_stage_missing_retained_phase')
    require(observed==set(expected),'postTest_stage_incomplete_160_inventory')
    source=Path(__file__).parent;names=('dendr_variant_selection.py','dendr_evaluation_lock.py',
        'dendr_condition_requests.py','dendr_postTest_acceptance.py')
    files={n:(source/n).read_bytes() for n in names};worker=(source/'dendr_postTest_worker.py').read_bytes()
    q=dict(kind='dendr_timelearner2_postTest_acceptance_request',schema_version=1,job_id=job_id,worker_host=worker_host,
        archive_id=context.archive_id,storage_id=context.storage_id,preTest_lock=lock_reference,variant_proposal=proposal_reference,
        Test_job_ids=sorted(Test_job_ids),worker_sha256=hashlib.sha256(worker).hexdigest(),
        files={n:hashlib.sha256(raw).hexdigest() for n,raw in files.items()},native_model_calls=0,new_physical_windows=0)
    files.update({'worker.py':worker,'request.json':(json.dumps(q,indent=2)+'\n').encode()})
    target=root/'incoming'/job_id;require(not target.exists(),'postTest_stage_new_attempt_required');target.mkdir()
    for n,raw in files.items():
        with (target/n).open('xb') as stream:stream.write(raw)
    return dict(job_id=job_id,request_sha256=hashlib.sha256(files['request.json']).hexdigest(),
        status='prepared_not_launched',native_model_calls=0,new_physical_windows=0)
