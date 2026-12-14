"""Join a frozen post-Cal graph to an existing partial numeric readback.

This is a read-only evidence audit, not a P7 binding or admission. A network
archive restores persistent parameters into reset dynamics; it is not a
continuation of the interrupted Test. The caller verifies full archive seals,
published inputs and the graph with the original main_training_audit.
"""
import math


def need(value, reason):
    if not value:
        raise ValueError('retained_postcal_' + reason)


def artifact(records, name):
    selected = [r for r in records if r['path'] in (name, name + '.zlib')]
    need(len(selected) == 1, 'unique_artifact:' + name)
    return selected[0]


def audit_documents(condition, corpus, study, imported, lock, archive,
                    calibration, readback, physical, records, canonical,
                    actual_threshold):
    """Check actual decoded metadata; never reread sample arrays or run a model."""
    name = condition['id']
    need(study['kind'] == 'axone_main_evaluation_observation'
         and study['id'] == readback['case_id'] == name
         and study['complete'] is False, 'same_incomplete_original')
    need(readback['analysis_complete'] is True and readback['finished'] is True
         and readback['numeric_identity_audit_complete'] is True,
         'completed_independent_numeric_readback')
    for key in ('model_executed', 'new_training', 'new_calibration',
                'native_execution_verified', 'complete_test_attested',
                'classification_attested', 'new_native_execution_authorized'):
        need(readback[key] is False, 'unpromoted_readback:' + key)
    # Prefix265 did not record this field. Do not silently give it the later
    # noncontiguous273 schema's explicit assertion.
    prefix = readback['kind'] in ('axone_retained_partial_main_evaluation_analysis',
                                 'axone_retained_partial_window_numeric_identity_audit')
    need((prefix and readback['schema_version'] == 1
          and ('missing_samples_reconstructed' not in readback
               or readback['missing_samples_reconstructed'] is False))
         or (readback['kind'] == 'axone_retained_noncontiguous_main_evaluation_analysis'
             and readback['schema_version'] == 2
             and readback['missing_samples_reconstructed'] is False),
         'original_readback_schema_and_reconstruction_claim')
    need(readback['original_runtime_provenance_status_unchanged'] is True,
         'original_uncertainty_preserved')
    need(len({r['path'] for r in records}) == len(records), 'unique_artifacts')
    checked = readback['checked_windows']
    need(len({r['id'] for r in checked}) == len(checked)
         and len(checked) == readback['actual_windows']
         and readback['actual_samples'] == len(checked) * 30001,
         'existing_ledger_quantities')
    refs = calibration['external_observation_index']
    need(len(refs) in (17, 34, 51), 'complete_calibration_measurements')
    cal = [r for r in checked if r['phase'] in
           ('Characterization', 'Candidate', 'Confirmation')]
    need(len(cal) == len(refs)
         and [r['id'] for r in cal] == [f'cal{i}' for i in range(len(refs))]
         and [r['id'] for r in refs] == [r['id'] for r in cal]
         and [r['purpose'] for r in refs] == [r['phase'] for r in cal]
         and calibration['requested_presentations'] == len(refs)
         and calibration['actual_presentations'] == len(refs)
         and calibration['completed_observations'] == len(refs),
         'same_complete_calibration_journal')
    # Bind the accepted readback to these exact sealed payloads, without
    # reinterpreting their 30001-sample traces/observations.
    for row in cal + [r for r in checked if r['id'] == 'test0']:
        for suffix, key in (('.csv', 'raw_sha256'),
                            ('-observation.json', 'observation_sha256'),
                            ('-physical.json', 'physical_sha256')):
            need(row[key] == artifact(records, row['id'] + suffix)['raw_sha256'],
                 'readback_payload_binding:' + row['id'] + suffix)
    need(sum(r['id'] == 'test0' for r in checked) == 1,
         'first_original_test_physics_required')
    outcome = readback['calibration']
    threshold = lock['threshold']
    need(type(threshold) in (int, float) and math.isfinite(threshold)
         and threshold > 0 and threshold == actual_threshold
         and threshold == outcome['threshold']
         and threshold == calibration['expected_current_threshold'],
         'unchanged_effective_threshold')
    need(type(outcome['confirmed']) is bool
         and outcome['state'] == calibration['state']
         and lock['calibration_complete'] is calibration['calibration_complete']
         is outcome['confirmed'], 'same_calibration_outcome')
    training = condition['training_binding']
    need(training.get('provenance_kind', 'direct_training_v1') == 'direct_training_v1'
         and type(training['training_complete']) is bool
         and lock['training_complete'] is training['training_complete']
         and lock['training_native_execution_verified'] is True,
         'g06_actual_training_provenance')
    accepted = training['training_complete'] and outcome['confirmed']
    need(lock['classifier_accepted_before_test'] is accepted
         and lock['diagnostic_evaluation'] is (not accepted)
         and readback['classifier_declared_in_original_lock'] is accepted,
         'same_pretest_classifier_status')
    need(condition['frequency_hz'] == corpus['frequency_hz']
         == lock['identity']['frequency_hz'] == 20000
         and corpus['nominal_span_ms'] == 200,
         'original_g06_corpus_and_clock')
    need(imported['frequency_hz'] == 20000
         and imported['tree_sha256'] == lock['identity']['tree_sha256']
         and imported['source'] == lock['identity']['source']
         and imported['paths'] == lock['identity']['paths'],
         'calibration_did_not_change_source_or_tree')
    need(archive['kind'] == 'axone_network_archive'
         and type(archive['schema_version']) is int and archive['schema_version'] == 1
         and archive['dynamic_checkpoint'] is False
         and archive['training_attested'] is False
         and archive['physical_identity'] == lock['identity'] == physical['identity']
         and archive['sha256'] == canonical({k: v for k, v in archive.items() if k != 'sha256'}),
         'frozen_static_graph_digest_and_identity')
    for label, digest in (('tree', 'tree_sha256'), ('receiver', 'receiver_sha256')):
        typed = physical[label + '_model_identity']
        need(typed == physical[label + '_model_identity_after']
             and typed['valid'] is True and typed['diagnostics'] == []
             and canonical(typed['model']) == typed['sha256'] == lock['identity'][digest],
             'original_test0_typed_identity:' + label)
    for lock_key, binding_key, archive_key in (
            ('parent_native_manifest_sha256', 'native_pointer', 'parent_training_manifest_sha256'),
            ('parent_analysis_manifest_sha256', 'analysis_pointer', 'parent_training_analysis_sha256')):
        need(lock[lock_key] == training[binding_key]['manifest_sha256']
             == archive['lineage'][archive_key], 'same_training_lineage:' + binding_key)
    need(archive['lineage']['run_id'] == name, 'same_archive_run')
    need(type(readback['missing_windows']) is list and bool(readback['missing_windows']),
         'explicit_incomplete_test')
    return dict(case_id=name, frozen_postcal_documents_verified=True,
                calibration_measurements_verified=True, calibration=outcome,
                classifier_accepted_before_test=accepted,
                training_complete=training['training_complete'],
                training_native_execution_verified=True,
                original_complete_numeric_windows=len(checked),
                original_missing_windows=len(readback['missing_windows']),
                original_rejected_windows=readback.get('rejected_windows', []),
                original_clock_gaps=readback.get('clock_gaps', []),
                original_p6_native_execution_verified=False,
                original_p6_complete_test_attested=False,
                original_runtime_uncertainty_preserved=True,
                original_reconstruction_field=('not_recorded_in_prefix_schema'
                    if 'missing_samples_reconstructed' not in readback else 'explicit_false'),
                dynamic_checkpoint=False, actual_cold_import_verified=False,
                new_p7_native_authorized=False, p7_parent_admitted=False,
                model_executed_by_audit=False, numeric_trace_audit_repeated=False,
                potential_units='arbitrary_model_units')
