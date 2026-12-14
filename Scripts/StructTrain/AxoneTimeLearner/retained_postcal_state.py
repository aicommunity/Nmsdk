"""Declare genuine g06 post-Cal parent states without promoting their P6 Test.

These records select persistent parameters for a future cold import. They do
not admit a Native, supply the global P7 catalog, or assert a dynamic checkpoint.
The caller checks the exact closed audit355 bytes before using its case rows.
"""
import copy
import re

from main_canonical_phase import all_ids

ROOT = 'b80d969ba8fdd93227673bb6a48047aa28b70c42'
AUDITOR = '330aa62370da43acf2d2a693e739ad605716b472'
DATA = r'E:\Nmsdk-AxoneTimeLearner-Data'
CASES = tuple(sorted(all_ids())[60:70])
ARTIFACTS = ('evaluation-archive.json', 'pre-test-lock.json', 'calibration.json',
             'corpus.json', 'test0-physical.json')
FALSE_FIELDS = ('classifier_accepted_before_test', 'original_p6_native_execution_verified',
                'original_p6_complete_test_attested', 'dynamic_checkpoint',
                'actual_cold_import_verified', 'p7_parent_admitted',
                'new_p7_native_authorized', 'model_executed_by_audit',
                'numeric_trace_audit_repeated')


def need(value, reason):
    if not value:
        raise ValueError('retained_postcal_state_' + reason)


def digest(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def reference(value, prefix):
    need(type(value) is dict and set(value) == {'path', 'bytes', 'sha256'}, 'file_record')
    path = value['path']
    need(type(path) is str and path.startswith(prefix) and '/' not in path
         and not any(p in ('', '.', '..') for p in path.split('\\')),
         'file_record_scope')
    need(type(value['bytes']) is int and 0 < value['bytes'] <= 1024**2
         and digest(value['sha256']), 'file_record_identity')


def natural(job):
    return (job.get('execution') == 'completed' and job.get('validity') == 'valid'
            and type(job.get('returncode')) is int and job['returncode'] == 0
            and job.get('all_processes_closed') is True
            and job.get('descendants_terminated') is False
            and re.fullmatch('[1-9][0-9]+', job.get('process_times', {}).get('exit_filetime', '')) is not None)


def audit_reference(ref):
    need(type(ref) is dict and set(ref) == {'producer_root', 'owner', 'proof'}
         and ref['producer_root'] == AUDITOR, 'audit_reference')
    reference(ref['owner'], r'C:\Projects\nmsdk-axone-control\retained-postcal355-owner-01' + '\\')
    reference(ref['proof'], DATA + r'\Reviews\retained-postcal355-01' + '\\')


def audit(owner, proof, ref):
    """Semantic check after the caller has compared all actual file records."""
    audit_reference(ref)
    need(owner.get('kind') == 'axone_retained_postcal355_owner'
         and owner.get('producer_root') == AUDITOR and owner.get('finished') is True
         and owner.get('complete') is True and natural(owner['owned_job'])
         and owner.get('stop_reason') is None and owner.get('models_executed') is False
         and owner.get('numeric_trace_audit_repeated') is False
         and owner.get('p7_parent_admitted') is False
         and owner.get('verification') == ref['proof'], 'closed_original_audit_owner')
    need(proof.get('kind') == 'axone_retained_postcal_documents_audit'
         and type(proof.get('schema_version')) is int and proof['schema_version'] == 1
         and proof.get('finished') is True and proof.get('complete') is True
         and proof.get('compiled_sdk_unchanged') is True
         and proof.get('models_executed') is False
         and proof.get('numeric_trace_audit_repeated') is False
         and proof.get('p7_parent_admitted') is False
         and proof.get('full_p6_test_attested') is False
         and proof.get('full_p7_scope_parents') == 310
         and proof.get('full_p7_scope_batches') == 16740, 'full_unpromoted_audit')
    rows = proof['cases']
    need(type(rows) is list and [r.get('ordinal') for r in rows] == list(range(60, 70))
         and [r.get('case_id') for r in rows] == list(CASES), 'all_ten_actual_cases')
    for row in rows:
        state(ref, row)
    return rows


def artifact(value, name, directory):
    need(type(value) is dict and value.get('path') in (name, name + '.zlib'), 'artifact_name')
    encoding = value.get('encoding')
    need((encoding == 'identity' and value['path'] == name)
         or (encoding == 'qt-qcompress-zlib-v1' and value['path'] == name + '.zlib'), 'artifact_encoding')
    for key in ('raw_bytes', 'stored_bytes'):
        need(type(value.get(key)) is int and 0 < value[key] <= 64*1024**2, 'artifact_budget')
    need(digest(value.get('raw_sha256')) and digest(value.get('stored_sha256')), 'artifact_digest')
    if encoding == 'identity':
        need(value['raw_bytes'] == value['stored_bytes'] and value['raw_sha256'] == value['stored_sha256'],
             'identity_artifact_record')
    return dict(data_relative_path=directory + '/' + value['path'],
                **{k: value[k] for k in ('encoding', 'raw_bytes', 'raw_sha256', 'stored_bytes', 'stored_sha256')})


def state(ref, row):
    """Produce one reproducible source declaration; no execution permission."""
    audit_reference(ref)
    ordinal = row.get('ordinal')
    need(type(ordinal) is int and 60 <= ordinal < 70
         and row.get('case_id') == CASES[ordinal - 60], 'finite_original_case')
    for key in FALSE_FIELDS:
        need(row.get(key) is False, 'unpromoted:' + key)
    for key in ('frozen_postcal_documents_verified', 'calibration_measurements_verified',
                'training_complete', 'training_native_execution_verified', 'original_runtime_uncertainty_preserved'):
        need(row.get(key) is True, 'required_actual_evidence:' + key)
    calibration = row['calibration']
    need(calibration.get('state') == 'NoMeasuredGap' and calibration.get('confirmed') is False
         and type(calibration.get('threshold')) in (int, float) and calibration['threshold'] == 1.,
         'unchanged_diagnostic_calibration')
    complete, missing = row['original_complete_numeric_windows'], row['original_missing_windows']
    need(type(complete) is int and type(missing) is int and 17 < complete < 283
         and 0 < missing < 266 and complete + missing == 283, 'original_partial_window_partition')
    need(type(row.get('original_rejected_windows')) is list and type(row.get('original_clock_gaps')) is list
         and row.get('original_reconstruction_field') in ('not_recorded_in_prefix_schema', 'explicit_false'),
         'preserved_original_uncertainties')
    for name in ('original_native_pointer', 'existing_numeric_pointer'):
        reference(row[name], DATA + r'\Seals' + '\\')
    reference(row['existing_numeric_result'], DATA + '\\')
    reference(row['original_native_job_record'], DATA + r'\NativeChecks' + '\\')
    need(set(row['artifacts']) == set(ARTIFACTS), 'all_frozen_metadata_artifacts')
    attempt = f'peer-main-b80d969b-{ordinal:03d}-01'
    directory = 'NativeChecks/' + attempt + '/native-gate/native/AxoneMainEvaluation/' + row['case_id']
    value = dict(kind='axone_retained_postcal_parent_state', schema_version=1,
        model_id=row['case_id'], ordinal=ordinal, source_family='P4', span_ms=200,
        frequency_hz=20000, M=4, original_compiled_root_commit=ROOT,
        restoration='persistent_parameters_into_reset_dynamics', dynamic_checkpoint=False,
        classifier_accepted_before_test=False, diagnostic_evaluation=True,
        calibration=dict(state='NoMeasuredGap', confirmed=False, threshold=1.),
        training_complete=True, training_native_execution_verified=True,
        original_p6_native_execution_verified=False, original_p6_complete_test_attested=False,
        original_runtime_uncertainty_preserved=True,
        original_complete_numeric_windows=complete, original_missing_windows=missing,
        original_reconstruction_field=row['original_reconstruction_field'],
        original_rejected_windows=copy.deepcopy(row['original_rejected_windows']),
        original_clock_gaps=copy.deepcopy(row['original_clock_gaps']),
        audit_reference=copy.deepcopy(ref),
        original_native_pointer=copy.deepcopy(row['original_native_pointer']),
        existing_numeric_pointer=copy.deepcopy(row['existing_numeric_pointer']),
        existing_numeric_result=copy.deepcopy(row['existing_numeric_result']),
        original_native_job_record=copy.deepcopy(row['original_native_job_record']),
        artifacts={name: artifact(row['artifacts'][name], name, directory) for name in ARTIFACTS},
        actual_cold_import_verified=False, p7_parent_admitted=False,
        new_p7_native_authorized=False, global_p7_catalog_supplied=False,
        full_p7_scope_parents=310, full_p7_scope_batches=16740,
        potential_units='arbitrary_model_units')
    return value
