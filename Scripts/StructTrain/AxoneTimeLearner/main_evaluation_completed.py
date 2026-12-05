"""Read and seal a complete actual main P6 matrix; no model or quantity database."""
from __future__ import annotations
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace

from . import main_evaluation_lineage as h
from . import main_evaluation_matrix as matrix
from . import main_evaluation_group_state as groups
from . import run_main_evaluation_pipeline as pipeline
from .main_capacity import record
from .main_retained_training_parent import CASES

KIND = 'axone_completed_main_evaluation_matrix'
QUEUE_PRODUCER = '28554ee3468cc0bd7909531f09611b3094e17f9e'
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
QUEUE = CONTROL/'p4-last-four-195-queue-01/controller/result.json'


def need(value, reason):
    h.need(value, 'completed_main_eval_'+reason)


def terminal(value, root):
    need(value.get('kind') == 'axone_main_evaluation_matrix_controller' and
         type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('root_commit') == root and value.get('finished') is True and
         value.get('complete') is True and value.get('full_matrix_complete') is True and
         type(value.get('last_group_requested')) is int and value['last_group_requested'] == 25 and
         value.get('training_repeated') is False and value.get('native_retries_allowed') is False and
         value.get('claims_released') is False and not value.get('error'), 'full_26_group_controller_required')
    for phase in ('native', 'readers'):
        rows = value.get(phase+'_finished')
        need(type(rows) is list and all(type(v) is int for v in rows) and rows == list(range(26)) and
             value.get('current_'+phase) is None, 'all_groups_closed')


def queue_terminal(value):
    need(value.get('kind') == 'axone_p4_last_four_queue' and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('producer_root') == QUEUE_PRODUCER and value.get('finished') is True and value.get('complete') is True and
         value.get('h13_native_repeated') is False and value.get('h13_reader_refusal_promoted') is False and
         value.get('claims_released') is False and not value.get('error'), 'actual_p4_queue_required')
    for phase in ('native', 'readers'):
        rows = value.get(phase+'_finished')
        need(type(rows) is list and all(type(v) is int for v in rows) and rows == [16,17,18,19] and
             value.get('current_'+phase) is None, 'actual_p4_queue_not_closed')


def closed_owner(job, owned, request, root, producer):
    need(job.get('kind') == 'axone_windows_owned_worker_result' and job.get('schema_version') == 1 and
         job.get('ownership_scope') == 'bound_windows_worker_job' and job.get('execution') == 'completed' and
         job.get('validity') == 'valid' and type(job.get('returncode')) is int and job['returncode'] == 0 and
         job.get('all_processes_closed') is True and job.get('child_resumed') is True and
         job.get('descendants_terminated') is False, 'natural_owner_job_required')
    need(type(owned.get('pid')) is int and owned['pid'] > 0 and owned.get('suspended_until_limits_applied') is True and
         job['job_name'] == owned['job_name'] == request['job_name'] and
         re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}', job['job_name']) and
         job['process_times']['creation_filetime'] == owned['creation_filetime'] and
         int(job['process_times']['exit_filetime']) > int(owned['creation_filetime']) and
         request['python']['path'] == owned['executable'], 'exact_owner_instance_required')
    args = request['arguments']
    need(type(args) is list and len(args) % 2 == 0 and all(type(v) is str for v in args), 'owner_arguments')
    pairs = dict(zip(args[::2], args[1::2]))
    allowed = {'--source-root','--data-root','--runtime','--cache','--output','--plan',
               '--root-commit','--producer-root','--plan-bin-commit','--last-group'}
    need(len(pairs)*2 == len(args) and set(pairs) <= allowed and
         allowed-{'--last-group'} <= set(pairs) and pairs['--root-commit'] == root and
         pairs['--producer-root'] == producer and pairs.get('--last-group','25') == '25', 'owner_full_matrix_arguments')
    return pairs


def inventory(value, root):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root) and
         value.get('kind') == KIND and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('root_commit') == root and value.get('analysis_complete') is True and
         value.get('evaluation_matrix_complete') is True and value.get('models_executed_by_reader') is False and
         value.get('training_repeated') is False and value.get('classification_success_required') is False,
         'completed_matrix_scope')
    rows = value.get('cases')
    need(type(rows) is list and len(rows) == 260 and [r['case_id'] for r in rows] == sorted(matrix.matrix.all_ids()),
         'all_260_outcomes_required')
    need(type(value.get('native_groups')) is list and len(value['native_groups']) == 26 and
         len({r['group_pointer']['path'] for r in value['native_groups']}) == 26 and
         all(r.get('all_owned_jobs_closed') is True and r.get('native_cases') == 10 and
             r.get('root_commit') == root for r in value['native_groups']), '26_closed_native_groups_required')
    for row in rows:
        captured = row.get('source_training_native_execution_verified')
        need(all(type(row.get(k)) is bool for k in ('classifier_accepted_before_test','diagnostic_evaluation',
                    'source_training_complete','source_training_native_execution_verified')) and
             row['diagnostic_evaluation'] is (not row['classifier_accepted_before_test']) and
             (not row['classifier_accepted_before_test'] or (captured and row['source_training_complete'])) and
             (captured or (row['classifier_accepted_before_test'] is False and
                           row['case_id'] in CASES)), 'outcome_or_capture_scope')


def collect(source, data, root, controller, owner, seal):
    """One read-only full readback before publishing the compact matrix seal."""
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root), 'exact_source_root_required')
    source = Path(source).resolve(strict=True); controller = Path(controller).resolve(strict=True)
    owner = Path(owner).resolve(strict=True)
    need(controller.is_relative_to(CONTROL) and controller.name == 'result.json' and
         owner.is_relative_to(data/'Reviews') and source == Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8], 'physical_scope')
    state = h.read(controller); terminal(state, root); queue_terminal(h.read(QUEUE))
    owner_paths = [owner/name for name in ('result.json','owned-process.json','request.json')]
    job, owned, request = [h.read(path) for path in owner_paths]
    args = closed_owner(job, owned, request, root, state['producer_root'])
    need(Path(args['--source-root']).resolve(strict=True) == source and
         Path(args['--data-root']).resolve(strict=True) == data and
         Path(args['--output']).resolve(strict=True) == controller.parent, 'owner_paths_changed')
    entry = Path(request['entry']['path']).resolve(strict=True)
    need(entry.is_relative_to(CONTROL) or entry.is_relative_to(source), 'owner_source_scope')
    raw = subprocess.check_output([pipeline.binder.GIT,'-C',str(CACHE),'show',
        state['producer_root']+':'+h.SCRIPTS+'Run-Server15MainEvaluationMatrix.py'], creationflags=0x08000000)
    need(entry.read_bytes().replace(b'\r\n',b'\n') == raw and
         h.sha(entry.read_bytes()) == request['entry']['sha256'] and
         len(entry.read_bytes()) == request['entry']['size'], 'published_owner_entry_required')
    paths = [controller, QUEUE, *owner_paths, entry]
    batches = []
    for ordinal in range(26):
        path = controller.parent/f'g{ordinal:02}-readers/controller/result.json'
        paths.append(path); value = h.read(path)
        need(value.get('kind') == 'axone_main_evaluation_batch_controller' and value.get('root_commit') == root and
             value.get('producer_root') == state['producer_root'] and value.get('plan_record') == state['plan_record'] and
             value.get('group') == ordinal and value.get('phase') == 'readers' and value.get('finished') is True and
             value.get('complete') is True and value.get('training_repeated') is False and value.get('native_repeated') is False and
             not value.get('error') and [r['case_id'] for r in value['cases']] == matrix.declaration()['groups'][ordinal]['condition_ids'],
             'actual_reader_batch_required')
        batches.append(value)
    before = [record(path) for path in paths]
    index = h.read(source/pipeline.binder.INDEX)
    need(index['runtime_execution_allowed'] is True and index['all_conditions_bound'] is True and
         set(index['bound_condition_ids']) == matrix.matrix.all_ids(), 'all_actual_parent_bindings_required')
    rows = []; native = []
    for ordinal, batch in enumerate(batches):
        pointer = matrix.locations(data,root,ordinal)[1]
        actual = groups.verify(data,pointer,seal,root,source)
        need(actual == batch['native_group_admission'], 'actual_native_group_changed'); native.append(actual)
        for expected in batch['cases']:
            selected = expected['case_id']; config = pipeline.binder.declared_document(source,index['configurations'][selected])
            condition = pipeline.binder.declared_document(source,config['source_condition_record'])
            corpus = pipeline.binder.declared_document(source,config['corpus_record'])
            pipeline.generator.validate(config,condition,corpus)
            attempt = f'ae-{root[:8]}-{list(index["configurations"]).index(selected):03d}-01'
            context = SimpleNamespace(source=source,data=data,config=config,condition=condition,seal=seal,attempt=attempt)
            row = matrix.completed(context,root)
            need(row == expected, 'actual_completed_reader_changed:'+selected); rows.append(row)
    review = Path(state['first_group_review']['pointer']['path']).resolve(strict=True)
    need(matrix.verify_review(data,review,seal,root,state['plan_record']) == state['first_group_review'], 'first_review_changed')
    need(before == [record(path) for path in paths], 'predecessor_changed_during_readback')
    value = dict(kind=KIND,schema_version=1,root_commit=root,producer_root=state['producer_root'],analysis_complete=True,
                 evaluation_matrix_complete=True,cases=rows,native_groups=native,first_group_review=state['first_group_review'],
                 plan_record=state['plan_record'],models_executed_by_reader=False,training_repeated=False,
                 classification_success_required=False,control_records=[dict(path=str(p),**r)for p,r in zip(paths,before)],
                 owner_kernel_creation_filetime=owned['creation_filetime'],owner_job_name=job['job_name'])
    inventory(value,root); return value


def handoff(data, specification, seal):
    pointer = h.member(data,specification['pointer_relative'])
    need(record(pointer) == specification['pointer_record'], 'matrix_pointer_changed')
    sealed = h.verified_pointer(data,pointer,seal,False)
    value = h.read(h.member(data,sealed['attempt_relative'])/'result.json')
    inventory(value,specification['root_commit'])
    need(value['producer_root'] == specification['producer_root'], 'matrix_producer_changed')
    need(re.fullmatch('[0-9a-f]{40}',value.get('reader_producer_root','')), 'published_readback_root_required')
    raw = subprocess.check_output([pipeline.binder.GIT,'-C',str(CACHE),'show',
        value['reader_producer_root']+':'+h.SCRIPTS+'main_evaluation_completed.py'],creationflags=0x08000000)
    need(h.sha(raw) == value['reader_canonical_lf_sha256'], 'published_readback_source_changed')
    # Native traces were fully read by collect(). Check unchanged compact seals
    # here; P7 re-audits the selected parent's full archive before each Native.
    for row in value['cases']:
        pointers = {}
        for field in ('native_pointer','analysis_pointer','pipeline_pointer'):
            path = Path(row[field]['path']).resolve(strict=True)
            need(path.is_relative_to(data/'Seals') and record(path) == {k:row[field][k]for k in ('bytes','sha256')},
                 'completed_case_pointer_changed')
            pointer_value = h.read(path); h.checked_status(pointer_value['status'],field == 'native_pointer')
            pointers[field] = pointer_value
        analysis_pointer = pointers['analysis_pointer']
        h.verified_pointer(data,Path(row['analysis_pointer']['path']),seal,False)
        analysis = h.read(h.member(data,analysis_pointer['attempt_relative'])/'result.json')
        need(analysis.get('kind') == 'axone_main_evaluation_analysis' and analysis.get('analysis_complete') is True and
             analysis.get('native_execution_verified') is True and analysis.get('classification_evaluated') is True and
             analysis.get('case_id') == row['case_id'] and
             analysis.get('native_manifest_sha256') == pointers['native_pointer']['manifest']['sha256'] and
             all(analysis.get(k) is row[k]for k in ('classifier_accepted_before_test','diagnostic_evaluation',
                    'source_training_complete','source_training_native_execution_verified')), 'completed_case_outcome_changed')
    paths = value['control_records']
    for row in paths:
        path = Path(row['path']).resolve(strict=True)
        sdk = Path(r'C:\Projects\nmsdk-axone-sdks')/specification['root_commit'][:8]
        need((path.is_relative_to(CONTROL) or path.is_relative_to(data/'Reviews') or path.is_relative_to(sdk)) and
             record(path) == {k:row[k]for k in ('bytes','sha256')}, 'closed_control_record_changed')
    queue_terminal(h.read(QUEUE))
    return dict(matrix_pointer=dict(path=str(pointer),**record(pointer)),
                manifest_sha256=sealed['manifest']['sha256'],control_records=paths,
                cases=260,closed_native_groups=26,training_repeated=False)
