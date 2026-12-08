"""A distinct 310-parent catalogue; it never claims full numeric P6 completion.

Constructors and inventory validate metadata only. File admission is explicit
in handoff(); the selected P7 parent still requires its full archive reader.
The legacy distributed_main_completion protocol is intentionally unchanged.
"""
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import distributed_main_completion as legacy

KIND = 'axone_accounted_frozen_parent_catalog'
REFERENCE = 'axone_accounted_frozen_parent_catalog_reference'
AUTHORITY = 'd0ca39fd8e95b111ef01ef1bc8917c61a395c8c1'
AUTHORITY_ENTRY = dict(bytes=14525,sha256='5d373f967ed4f270b471d4cfb6fe68bc25c597c3c44f302f7cf1ebb4a87ac271')
QUEUE_PATH = legacy.CTL/'peer-main-queue319-authority-n15-01/result.json'
OWNER_PATH = legacy.CTL/'closed-reader319-runtime-owner-01/result.json'
CONTROL_PATHS = dict(queue=QUEUE_PATH,owner=OWNER_PATH,
    plan=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'),
    authority_source=legacy.CTL/'closed-reader319-source-01/source.json',
    authority_qualification=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\closed-reader319-source-01\verification.json'),
    authority_qualification_owner=legacy.CTL/'closed-reader319-source-owner-01/result.json')
SPANS = (25,50,100,200,480)
REFS = ('original_native_pointer','partial_analysis_pointer','tail_native_pointer','tail_analysis_pointer')


def need(value, reason):
    if not value:
        raise ValueError('accounted_parent_catalog_'+reason)


def read(path, maximum=64*1024**2):
    path = Path(path);need(0 < path.stat().st_size <= maximum,'json_size')
    return json.loads(path.read_bytes())


def expected_parents():
    result = {name:('P4',legacy.span(name)) for name in legacy.universe()}
    for span in SPANS:
        for state in ('uniform','hetero'):
            for rule in ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen'):
                result[f'span{span}_{state}_{rule}'] = ('P5',span)
    need(len(result) == 310,'original_310_universe')
    return result


def pointer_shape(ref):
    need(type(ref) is dict and set(ref) == {'archive_relative','bytes','sha256','manifest_sha256'},'pointer_shape')
    name = ref['archive_relative']
    need(type(name) is str and name.startswith('Seals/') and name.endswith('/pointer.archive.json') and
         '\\' not in name and ':' not in name and all(p not in ('','..','.') for p in name.split('/')) and
         type(ref['bytes']) is int and 0 < ref['bytes'] <= 1024**2 and
         all(type(ref[k]) is str and re.fullmatch('[0-9a-f]{64}',ref[k]) for k in ('sha256','manifest_sha256')),
         'pointer_identity')


def reference_contract(value):
    need(type(value) is dict and set(value) == {'kind','schema_version','parent_count','complete_numeric_parent_count',
         'partial_numeric_parent_count','p6_full_numeric_completion','original_runtime_uncertainty_preserved','reader_producer_root','pointer'} and
         value.get('kind') == REFERENCE and type(value.get('schema_version')) is int and
         value['schema_version'] == 1 and value.get('parent_count') == 310 and
         value.get('complete_numeric_parent_count') == 300 and value.get('partial_numeric_parent_count') == 10 and
         value.get('p6_full_numeric_completion') is False and value.get('original_runtime_uncertainty_preserved') is True and
         type(value.get('reader_producer_root')) is str and re.fullmatch('[0-9a-f]{40}',value['reader_producer_root']),
         'typed_reference')
    pointer_shape(value['pointer'])


def terminal_queue(queue, owner, plan):
    """Accept only the exhausted319 queue with its one known technical group.

    Its natural process_error1 is expected: the original program deliberately
    returns1 when full numeric completion is false. No success is invented.
    """
    import peer_main_pipeline_queue as scheduling
    scheduling.validate_rows(plan,queue['groups'])
    need(queue.get('kind') == 'axone_peer_main_dynamic_queue' and queue.get('finished') is True and
         queue.get('execution_complete') is True and queue.get('complete') is False and
         queue.get('scientific_matrix_complete') is False and
         queue.get('phase') == 'execution_queue_exhausted_full_numeric_completion_separate' and
         queue.get('authority_implementation_commit') == AUTHORITY and
         queue.get('queue_source_commit') == legacy.QUEUE_SOURCE and
         queue.get('compiled_root_commit') == legacy.MAIN and queue.get('scientific_producer_root') == legacy.SCIENCE_PRODUCER,
         'exhausted_actual319_required')
    need(all(queue.get(k) is False for k in ('models_executed_by_authority','training_repeated','original_g00_repeated','native_retries_allowed')) and
         queue.get('original_runtime_uncertainty_preserved') is True and queue.get('reader_jobs') == {},'unchanged_execution_scope')
    rows = queue['groups']
    need([r['group_ordinal'] for r in rows] == list(range(1,26)) and
         [r['group_ordinal'] for r in rows if r['phase'] == 'technical_closed'] == [6] and
         all(r['phase'] == ('technical_closed' if r['group_ordinal'] == 6 else 'complete') for r in rows),
         'exact24_complete_plus_g06')
    need(owner.get('kind') == 'axone_closed_reader319_runtime_owner' and owner.get('finished') is True and
         owner.get('complete') is False and owner.get('models_executed_by_owner') is False and
         owner.get('producer_root') == AUTHORITY,'actual319_owner_scope')
    job = owner['owned_job'];identity = owner['owned_process']
    need(job.get('kind') == 'axone_windows_owned_worker_result' and job.get('schema_version') == 1 and
         job.get('ownership_scope') == 'bound_windows_worker_job' and job.get('validity') == 'valid' and
         job.get('execution') == 'process_error' and type(job.get('returncode')) is int and job['returncode'] == 1 and
         job.get('all_processes_closed') is True and job.get('descendants_terminated') is False and
         identity.get('pid') == 10720 and identity.get('creation_filetime') == '134411169634910052' and
         job.get('process_times',{}).get('creation_filetime') == identity['creation_filetime'] and
         int(job['process_times']['exit_filetime']) > int(identity['creation_filetime']),'closed_negative_owner_not_promoted')
    return dict(execution_accounted=True,full_numeric_completion=False,authority_original_returncode=1,
                complete_groups=24,technical_groups=[6],models_executed=False)


def common(name, evidence):
    family,span = expected_parents()[name]
    return dict(model_id=name,source_family=family,span_ms=span,evidence_kind=evidence,frequency_hz=20000,M=4)


def direct_row(binding, analysis, locked):
    name = binding['model_id'];family,_ = expected_parents()[name]
    need(type(binding['schema_version']) is int and binding['schema_version'] == 1 and binding['source_family'] == family and
         analysis['case_id'] == name and analysis['analysis_complete'] is True and
         analysis['native_execution_verified'] is True and analysis['classification_evaluated'] is True,
         'direct_completed_reader')
    need(analysis['kind'] == ('axone_main_evaluation_analysis' if family == 'P4' else 'axone_all_spans_local_m4_evaluation_analysis'),
         'direct_reader_family')
    accepted = locked['classifier_accepted_before_test']
    need(type(accepted) is bool and binding['classifier_accepted_before_test'] is analysis['classifier_accepted_before_test'] is accepted and
         analysis['diagnostic_evaluation'] is locked['diagnostic_evaluation'] is (not accepted) and
         analysis['calibration']['threshold'] == locked['threshold'] and
         analysis['native_manifest_sha256'] == binding['evaluation_native_pointer']['manifest_sha256'], 'direct_locked_outcome')
    row = common(name,'direct_main' if family == 'P4' else 'direct_local')
    row.update(parent_binding=copy.deepcopy(binding),complete_numeric_observations=True,
        original_native_execution_verified=True,original_runtime_uncertainty_preserved=False,
        classifier_accepted_before_test=accepted,diagnostic_evaluation=not accepted,
        actual_windows=analysis['actual_windows' if family == 'P4' else 'actual_evaluation_windows'],actual_samples=analysis['actual_samples'],
        calibration=copy.deepcopy(analysis['calibration']),independent_counts=copy.deepcopy(analysis['independent_counts']),
        historical_counts=copy.deepcopy(analysis['historical_counts']))
    row_shape(row);return row


def composite_row(context):
    need(context.get('full_archive_inventories_verified') is True,'full_composite_reader_required')
    return composite_metadata_row(context)


def composite_metadata_row(context):
    """Describe retained metadata; this never grants full parent or Native admission."""
    refs = copy.deepcopy(context['pointers'])
    outcome = legacy.retained_row(context['condition'],context['original'],context['partial'],context['tail'],refs)
    row = common(outcome['case_id'],'retained_composite')
    row.update(retained_outcome=outcome,complete_numeric_observations=True,original_native_execution_verified=False,
        original_runtime_uncertainty_preserved=True,classifier_accepted_before_test=False,diagnostic_evaluation=True,
        actual_windows=outcome['actual_windows'],actual_samples=outcome['actual_samples'],calibration=copy.deepcopy(outcome['calibration']),
        independent_counts=copy.deepcopy(outcome['independent_counts']),historical_counts=copy.deepcopy(outcome['historical_counts']))
    row_shape(row);return row


def postcal_row(binding):
    import retained_postcal_p7_parent as postcal
    postcal.shape(binding);evidence = binding['retained_postcal_parent_evidence'];state = evidence['state']
    row = common(binding['model_id'],'retained_postcal_partial')
    row.update(parent_binding=copy.deepcopy(binding),complete_numeric_observations=False,original_native_execution_verified=False,
        original_runtime_uncertainty_preserved=True,classifier_accepted_before_test=False,diagnostic_evaluation=True,
        actual_windows=state['original_complete_numeric_windows'],actual_samples=state['original_complete_numeric_windows']*30001,
        missing_windows=state['original_missing_windows'],rejected_windows=copy.deepcopy(state['original_rejected_windows']),
        original_clock_gaps=copy.deepcopy(state['original_clock_gaps']),original_runtime_status=evidence['original_runtime_status'],
        calibration=copy.deepcopy(state['calibration']),independent_counts=None,historical_counts=None)
    row_shape(row);return row


def row_shape(row):
    expected = expected_parents();name = row['model_id'];need(name in expected,'known_model')
    family,span = expected[name];main = legacy.universe()
    evidence = ('retained_composite' if name in main[:10] else 'retained_postcal_partial' if name in main[60:70]
                else 'direct_main' if family == 'P4' else 'direct_local')
    need(row['source_family'] == family and type(row['span_ms']) is int and row['span_ms'] == span and
         row['evidence_kind'] == evidence and row.get('frequency_hz') == 20000 and row.get('M') == 4,'finite_parent_domain')
    for key in ('complete_numeric_observations','original_native_execution_verified','original_runtime_uncertainty_preserved',
                'classifier_accepted_before_test','diagnostic_evaluation'):
        need(type(row.get(key)) is bool,'typed_outcome_'+key)
    need(row['diagnostic_evaluation'] is (not row['classifier_accepted_before_test']),'diagnostic_flag')
    calibration = row['calibration']
    need(type(calibration.get('confirmed')) is bool and type(calibration.get('threshold')) in (int,float) and
         math.isfinite(calibration['threshold']) and calibration['threshold'] > 0,'finite_calibration')
    if evidence == 'retained_postcal_partial':
        import retained_postcal_p7_parent as postcal
        binding = row['parent_binding'];postcal.shape(binding)
        state = binding['retained_postcal_parent_evidence']['state']
        need(binding['model_id'] == name and row['complete_numeric_observations'] is False and
             row['original_native_execution_verified'] is False and row['original_runtime_uncertainty_preserved'] is True and
             row['classifier_accepted_before_test'] is False and row['calibration'] == state['calibration'] and
             row['actual_windows'] == state['original_complete_numeric_windows'] and row['missing_windows'] == state['original_missing_windows'] and
             row['rejected_windows'] == state['original_rejected_windows'] and row['original_clock_gaps'] == state['original_clock_gaps'] and
             row['original_runtime_status'] == binding['retained_postcal_parent_evidence']['original_runtime_status'] and
             row['independent_counts'] is None and row['historical_counts'] is None,'unchanged_partial_parent')
    else:
        need(row['complete_numeric_observations'] is True and row['actual_windows'] in (283,300,317),'complete_numeric_parent')
        legacy.counts(row['independent_counts'])
        historical = row['historical_counts']
        need(all(type(historical.get(k)) is int and historical[k] >= 0 for k in ('TP','FN','FP','TN')) and
             sum(historical[k] for k in ('TP','FN','FP','TN')) == 8,'historical_counts')
        if evidence == 'retained_composite':
            outcome = row['retained_outcome']
            need(outcome['case_id'] == name and outcome['evidence_kind'] == 'retained_composite' and
                 outcome['original_root_commit'] == legacy.ORIGINAL and outcome['continuation_root_commit'] == legacy.TAIL and
                 outcome['original_native_execution_verified'] is False and outcome['composite_native_execution_verified'] is False and
                 outcome['new_tail_native_execution_verified'] is True and outcome['original_runtime_uncertainty_preserved'] is True and
                 row['original_native_execution_verified'] is False and row['original_runtime_uncertainty_preserved'] is True and
                 row['classifier_accepted_before_test'] is False and row['calibration']['state'] == 'NoMeasuredGap' and
                 row['calibration']['confirmed'] is False and row['calibration']['threshold'] == 1. and
                 row['actual_windows'] == 283 and set(outcome['references']) >= set(REFS),'unpromoted_composite')
            quantities = outcome['quantities']
            need(type(quantities['original_windows']) is int and type(quantities['new_windows']) is int and
                 17 < quantities['original_windows'] < 283 and quantities['original_windows']+quantities['new_windows'] == 283,
                 'composite_partition')
            for key in ('actual_windows','actual_samples','calibration','independent_counts','historical_counts','classifier_accepted_before_test'):
                need(row[key] == outcome[key],'same_composite_'+key)
            for key in REFS:pointer_shape(outcome['references'][key])
        else:
            binding = row['parent_binding']
            need(binding.get('kind') == 'axone_robustness_frozen_parent_binding' and type(binding.get('schema_version')) is int and binding['schema_version'] == 1 and
                 binding['model_id'] == name and binding['source_family'] == family and binding['span_ms'] == span and
                 binding['classifier_accepted_before_test'] is row['classifier_accepted_before_test'] and
                 row['original_native_execution_verified'] is True and row['original_runtime_uncertainty_preserved'] is False,
                 'direct_binding_scope')
            for key in ('evaluation_native_pointer','evaluation_analysis_pointer'):pointer_shape(binding[key])
    need(type(row['actual_windows']) is int and type(row['actual_samples']) is int and
         row['actual_samples'] == row['actual_windows']*30001,'actual_samples')


def inventory(value):
    need(value.get('kind') == KIND and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('analysis_complete') is True and value.get('all_parent_models_accounted') is True and
         value.get('parent_count') == 310 and value.get('complete_numeric_parent_count') == 300 and
         value.get('partial_numeric_parent_count') == 10 and value.get('p6_full_numeric_completion') is False and
         value.get('original_runtime_uncertainty_preserved') is True and
         all(value.get(k) is False for k in ('models_executed_by_reader','training_repeated','original_g00_repeated',
             'p7_matrix_admitted','p7_computations_executed','scientific_matrix_complete')),'catalogue_scope')
    rows = value['parents'];expected = expected_parents()
    need([r['model_id'] for r in rows] == sorted(expected),'exact310_no_missing_or_duplicate')
    for row in rows:row_shape(row)
    need(sum(r['complete_numeric_observations'] for r in rows) == 300 and
         sum(r['retained_outcome']['quantities']['original_windows'] for r in rows if r['evidence_kind'] == 'retained_composite') == 2283 and
         sum(r['retained_outcome']['quantities']['new_windows'] for r in rows if r['evidence_kind'] == 'retained_composite') == 547,
         'original_numeric_partition')
    return dict(parents=310,direct_main=240,direct_local=50,retained_composite=10,retained_postcal_partial=10,
                complete_numeric_parents=300,partial_numeric_parents=10,p6_full_numeric_completion=False,p7_matrix_admitted=False)


def catalogue(rows):
    """Pure document construction; call handoff for actual external admission."""
    value = dict(kind=KIND,schema_version=1,analysis_complete=True,all_parent_models_accounted=True,
        parent_count=310,complete_numeric_parent_count=300,partial_numeric_parent_count=10,
        p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,models_executed_by_reader=False,
        training_repeated=False,original_g00_repeated=False,p7_matrix_admitted=False,p7_computations_executed=False,
        scientific_matrix_complete=False,parents=sorted(copy.deepcopy(rows),key=lambda r:r['model_id']))
    inventory(value);return value


def selected(value, name):
    inventory(value);rows = [r for r in value['parents'] if r['model_id'] == name]
    need(len(rows) == 1,'selected_parent');return rows[0]


def archive_pointer(data, ref, adapter, role, full=False):
    proof = legacy.pointer(data,ref,adapter,role,full=full)
    need(legacy.record(legacy.member(data,proof['manifest_relative'])) == proof['manifest'],'manifest_bytes')
    return proof


def metadata(data, proof, ref, codec):
    legacy.artifact_member(data,proof,ref)
    need(0 < ref['raw_bytes'] <= 16*1024**2 and 0 < ref['stored_bytes'] <= 16*1024**2,'metadata_size')
    path = legacy.member(data,ref['data_relative_path'])
    return json.loads(codec.payload(path.parent,dict(ref,path=path.name)))


def read_controls(controls):
    """Read exact actual319 controls before any parent traversal or publication."""
    need(type(controls) is dict and set(controls) == set(CONTROL_PATHS),
         'actual_control_inventory')
    documents = {}
    for key,ref in controls.items():
        need(type(ref) is dict and set(ref) == {'path','bytes','sha256'} and type(ref['bytes']) is int and 0 < ref['bytes'] <= 1024**2,
             'bounded_control_record')
        need(ref['path'] == str(CONTROL_PATHS[key]),'exact319_control_path')
        item = Path(ref['path']);need(legacy.record(item) == {k:ref[k] for k in ('bytes','sha256')},'control_bytes')
        documents[key] = read(item,1024**2)
    terminal_queue(documents['queue'],documents['owner'],documents['plan'])
    source = documents['authority_source'];qualification = documents['authority_qualification'];owner = documents['authority_qualification_owner']
    need(source['root_commit'] == AUTHORITY and qualification['producer_root'] == AUTHORITY and qualification['complete'] is True and
         qualification['tests'] == dict(tests_run=18,failures=0,errors=0,skipped=0) and owner['complete'] is True and
         legacy.natural(owner['owned_job']),'actual319_source_qualification')
    need({k:owner['verification'][k] for k in ('bytes','sha256')} == {k:controls['authority_qualification'][k] for k in ('bytes','sha256')},
         'authority_qualification_binding')
    entry = [r for r in source['files'] if r['name'] == 'Run-Server15PeerMainClosedReaderQueue.py']
    need(len(entry) == 1 and {k:entry[0][k] for k in ('bytes','sha256')} == AUTHORITY_ENTRY,'actual319_entry')
    return documents


def handoff(data, reference, seal, input_adapter):
    """Recheck sealed catalogue and closed controls; selected full audit remains."""
    reference_contract(reference);data = Path(data).resolve(strict=True)
    proof = archive_pointer(data,reference['pointer'],seal,'analysis',full=True)
    path = legacy.member(data,proof['attempt_relative'])/'result.json';before = legacy.record(path)
    value = read(path);inventory(value)
    need(value['reader_producer_root'] == reference['reader_producer_root'],'published_reader_origin')
    git = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    published = subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',
        r'C:\Projects\nmsdk-axone-timelearner','show',value['reader_producer_root']+
        ':Scripts/StructTrain/AxoneTimeLearner/accounted_parent_catalog.py'],creationflags=0x08000000)
    need(hashlib.sha256(published).hexdigest() == value['reader_canonical_lf_sha256'] and
         Path(__file__).read_bytes().replace(b'\r\n',b'\n') == published,'published_catalogue_reader')
    controls = value['control_records'];documents = read_controls(controls)
    # Each complete group's real reader remains an indispensable prerequisite.
    import peer_main_pipeline_queue as scheduling
    completed = {};finalizer_records=[]
    for group in documents['queue']['groups']:
        if group['phase'] == 'technical_closed':continue
        ref = group['finalizer'];need(legacy.record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')},'finalizer_bytes')
        final = read(ref['path'],1024**2)
        scheduling.reader_closed(documents['plan'],group['group_ordinal'],group['execution_node'],final,group['finalizer_owned_job'])
        finalizer_records.append(copy.deepcopy(ref))
        completed.update({r['case_id']:r for r in final['cases']})
    import main_evaluation_lineage as lineage
    codec = lineage.load('accounted_catalogue_metadata_codec',Path(__file__).with_name('Analyze-Server15CanonicalStudy.py'))
    for row in value['parents']:
        if row['evidence_kind'] == 'retained_composite':
            refs = row['retained_outcome']['references']
            for key,role in zip(REFS,('original_failed_native','analysis','accepted_native','analysis')):
                archive_pointer(data,refs[key],input_adapter,role)
            import retained_p7_parent as composite
            context = composite.read_parent(data,refs,input_adapter,codec,full=False)
            actual = legacy.retained_row(context['condition'],context['original'],context['partial'],context['tail'],refs)
            need(actual == row['retained_outcome'],'actual_composite_outcome')
        elif row['evidence_kind'] == 'retained_postcal_partial':
            import retained_postcal_p7_parent as postcal
            import retained_postcal_import as imported
            from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
            binding = row['parent_binding'];state = binding['retained_postcal_parent_evidence']['state']
            # g06's first nine failed processes DID capture their runtime.
            # The legacy g00 "unknown original" pointer role must not be used.
            context = imported.read_parent(data,state,read(imported.actual(postcal.POLICY)),canonical,full=False)
            need(context['state'] == state and context['native_reference'] == binding['evaluation_native_pointer'] and
                 context['numeric_reference'] == binding['evaluation_analysis_pointer'],'actual_partial_parent')
            postcal.cold_admission(data,state,input_adapter)
        else:
            binding = row['parent_binding']
            native = archive_pointer(data,binding['evaluation_native_pointer'],input_adapter,'accepted_native')
            analysis = archive_pointer(data,binding['evaluation_analysis_pointer'],input_adapter,'analysis')
            actual_analysis = metadata(data,analysis,binding['evaluation_analysis_result'],codec)
            locked = metadata(data,native,binding['pre_test_lock'],codec)
            legacy.artifact_member(data,native,binding['evaluation_archive'])
            need(direct_row(binding,actual_analysis,locked) == row,'actual_direct_outcome')
            if row['source_family'] == 'P4':
                closed = completed[row['model_id']]
                for key in ('evaluation_native_pointer','evaluation_analysis_pointer'):
                    final_key = 'native_pointer' if key == 'evaluation_native_pointer' else 'analysis_pointer'
                    need(all(binding[key][k] == closed[final_key][k] for k in ('archive_relative','bytes','sha256')),'same_actual_finalizer_case')
    need(legacy.record(path) == before,'catalogue_changed')
    return dict(kind='axone_accounted_parent_catalog_handoff',parent_count=310,complete_numeric_parent_count=300,
        partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
        global_parent_catalog_admitted=True,selected_parent_still_requires_full_archive_verification=True,
        training_repeated=False,p7_computations_executed=False,scientific_matrix_complete=False,
        control_records=copy.deepcopy(controls),finalizer_records=finalizer_records,pointer=copy.deepcopy(reference['pointer']))
