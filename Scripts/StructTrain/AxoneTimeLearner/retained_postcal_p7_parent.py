"""Typed P7 parent for ten genuine g06 post-Cal graphs, not a completed P6 Test.

Parent admission is separate from the unchanged global P7 dispatch guard.
It cannot attest completion of the 310-parent scientific matrix.
"""
import copy
import json
from pathlib import Path
import re

import distributed_main_completion as c
import retained_postcal_import as imported
import retained_postcal_state as states

EVIDENCE = 'retained_postcal_partial'
POLICY = dict(path=str(c.CTL/'retained-postcal355-source-01/protocol.json'), bytes=13335,
              sha256='2d1eb0ca36fd5288a636067c8254cd0e8c4b62719f2d8ca5fd937f6d9eb1ee62')
COLD = dict(
    owner=dict(path=str(c.CTL/'postcal-cold366-reading-owner-01/result.json'), bytes=1276,
               sha256='f3c42c7c25a9a62797502595b5017af148361c776204c3edea14ec16e7ec71e4'),
    proof=dict(path=states.DATA+r'\Reviews\postcal-cold366-reading-01\verification.json', bytes=5927,
               sha256='d57e6f831f347cdabe652648a0cc71319034322e32b9b5694cedbce0de6f574c'),
    pointer=dict(path=states.DATA+r'\Seals\postcal-cold10-11f9820c-n15-01\pointer.archive.json', bytes=1055,
                 sha256='bf7fb032fc494069396ae6fbc8427d9615b2dc7a4ad2697fb65f714b271bd17c'))


def need(value, reason):
    if not value:
        raise ValueError('P7_retained_postcal_' + reason)


def shape(value):
    """Declaration only; no file is read and no Native is authorized."""
    need(value.get('kind') == 'axone_robustness_frozen_parent_binding'
         and type(value.get('schema_version')) is int and value['schema_version'] == 3
         and value.get('evidence_kind') == EVIDENCE and value.get('source_family') == 'P4'
         and value.get('model_id') in states.CASES and type(value.get('span_ms')) is int
         and value['span_ms'] == 200 and value.get('classifier_accepted_before_test') is False,
         'finite_binding_scope')
    evidence = value['retained_postcal_parent_evidence']
    need(evidence.get('kind') == 'axone_retained_postcal_p7_parent_evidence'
         and type(evidence.get('schema_version')) is int and evidence['schema_version'] == 1
         and evidence.get('audit_policy') == POLICY and evidence.get('cold_import_admission') == COLD,
         'actual_metadata_and_cold_import_references')
    state = evidence['state']
    need(state.get('kind') == 'axone_retained_postcal_parent_state'
         and type(state.get('schema_version')) is int and state['schema_version'] == 1
         and type(state.get('ordinal')) is int and 60 <= state['ordinal'] < 70
         and state.get('model_id') == states.CASES[state['ordinal']-60] == value['model_id']
         and state.get('original_compiled_root_commit') == states.ROOT
         and state.get('source_family') == 'P4' and state.get('span_ms') == 200
         and state.get('frequency_hz') == 20000 and state.get('M') == 4
         and state.get('restoration') == 'persistent_parameters_into_reset_dynamics'
         and state.get('potential_units') == 'arbitrary_model_units', 'original_state_domain')
    need(state.get('calibration') == dict(state='NoMeasuredGap', confirmed=False, threshold=1.)
         and state.get('full_p7_scope_parents') == 310 and state.get('full_p7_scope_batches') == 16740
         and state.get('original_reconstruction_field') in ('not_recorded_in_prefix_schema', 'explicit_false'),
         'unchanged_calibration_and_full_scope')
    for key in ('dynamic_checkpoint', 'classifier_accepted_before_test', 'original_p6_native_execution_verified',
                'original_p6_complete_test_attested', 'actual_cold_import_verified', 'p7_parent_admitted',
                'new_p7_native_authorized', 'global_p7_catalog_supplied'):
        need(state.get(key) is False, 'unmodified_source_state:' + key)
    for key in ('training_complete', 'training_native_execution_verified', 'diagnostic_evaluation',
                'original_runtime_uncertainty_preserved'):
        need(state.get(key) is True, 'actual_state_evidence:' + key)
    complete, missing = state['original_complete_numeric_windows'], state['original_missing_windows']
    need(type(complete) is int and type(missing) is int and 17 < complete < 283
         and 0 < missing < 266 and complete+missing == 283
         and type(state.get('original_rejected_windows')) is list and type(state.get('original_clock_gaps')) is list,
         'preserved_partial_observations')
    for key in ('original_p6_native_execution_verified', 'original_p6_complete_test_attested',
                'global_p7_matrix_admitted'):
        need(evidence.get(key) is False, 'no_historical_or_global_promotion:' + key)
    need(evidence.get('actual_cold_import_verified') is True
         and evidence.get('original_runtime_uncertainty_preserved') is True
         and evidence.get('original_runtime_status') == ('captured_failed' if state['ordinal'] < 69 else 'unknown'),
         'different_original_runtime_states')
    for name, key in (('evaluation_archive', 'evaluation-archive.json'), ('pre_test_lock', 'pre-test-lock.json'),
                      ('evaluation_corpus', 'corpus.json')):
        need(value[name] == state['artifacts'][key], 'same_frozen_artifact:' + name)
    for key, original in (('evaluation_native_pointer', 'original_native_pointer'),
                          ('evaluation_analysis_pointer', 'existing_numeric_pointer')):
        ref = value[key]
        need(set(ref) == {'archive_relative', 'bytes', 'sha256', 'manifest_sha256'}
             and ref['bytes'] == state[original]['bytes'] and ref['sha256'] == state[original]['sha256']
             and state[original]['path'] == states.DATA+'\\'+ref['archive_relative'].replace('/', '\\')
             and type(ref['manifest_sha256']) is str and re.fullmatch('[0-9a-f]{64}', ref['manifest_sha256']),
             'same_original_pointer:' + key)
    for ref, original in ((evidence['original_native_job_record'], state['original_native_job_record']),
                          (value['evaluation_analysis_result'], state['existing_numeric_result'])):
        need(ref['encoding'] == 'identity'
             and ref['raw_bytes'] == ref['stored_bytes'] == original['bytes']
             and ref['raw_sha256'] == ref['stored_sha256'] == original['sha256']
             and original['path'] == states.DATA+'\\'+ref['data_relative_path'].replace('/', '\\'),
             'same_original_identity_member')


def binding(context):
    """Make metadata only; the global matrix guard remains a separate requirement."""
    need(context.get('full_original_archive_inventories_verified') is True, 'full_selected_parent_required')
    state = context['state']
    value = dict(kind='axone_robustness_frozen_parent_binding', schema_version=3, evidence_kind=EVIDENCE,
        model_id=state['model_id'], source_family='P4', span_ms=200, classifier_accepted_before_test=False,
        evaluation_native_pointer=copy.deepcopy(context['native_reference']),
        evaluation_analysis_pointer=copy.deepcopy(context['numeric_reference']),
        evaluation_archive=copy.deepcopy(context['artifacts']['evaluation-archive.json']),
        pre_test_lock=copy.deepcopy(context['artifacts']['pre-test-lock.json']),
        evaluation_corpus=copy.deepcopy(context['artifacts']['corpus.json']),
        evaluation_native_study=copy.deepcopy(context['study_reference']),
        evaluation_analysis_result=copy.deepcopy(context['partial_reference']),
        retained_postcal_parent_evidence=dict(kind='axone_retained_postcal_p7_parent_evidence', schema_version=1,
            state=copy.deepcopy(state), audit_policy=copy.deepcopy(POLICY), cold_import_admission=copy.deepcopy(COLD),
            original_native_job_record=copy.deepcopy(context['original_job_reference']),
            original_configuration=copy.deepcopy(context['artifacts']['condition.json']),
            calibration=copy.deepcopy(context['artifacts']['calibration.json']),
            actual_cold_import_verified=True, original_p6_native_execution_verified=False,
            original_p6_complete_test_attested=False, original_runtime_uncertainty_preserved=True,
            original_runtime_status='captured_failed' if state['ordinal'] < 69 else 'unknown',
            global_p7_matrix_admitted=False))
    shape(value)
    return value


def cold_admission(data, state, seal):
    """Verify the actual closed cold10 and its selected byte-identical source state."""
    for ref in COLD.values(): imported.actual(ref)
    owner, proof = imported.read(COLD['owner']['path']), imported.read(COLD['proof']['path'])
    need(owner.get('kind') == 'axone_retained_postcal_cold10_independent_reading_owner'
         and owner.get('finished') is True and owner.get('complete') is True and c.natural(owner['owned_job'])
         and owner.get('verification') == COLD['proof'], 'closed_cold_reader_owner')
    need(proof.get('kind') == 'axone_retained_postcal_cold10_independent_reading'
         and proof.get('producer_root') == '39d881857ebe660e101a9a267db8c2ebc30ffcef'
         and proof.get('complete') is True and proof.get('actual_cold_import_verified') is True
         and proof.get('full_seal_verified_before_and_after') is True
         and proof.get('base_sdk_unchanged') is True and proof.get('original_p6_uncertainty_preserved') is True
         and proof.get('models_repeated') is False and proof.get('model_calculate_calls') == 0
         and proof.get('training_performed') is False and proof.get('calibration_performed') is False
         and proof.get('full_P7_accepted') is False, 'actual_cold_reader_scope')
    rows = proof['cases']
    need([row['model_id'] for row in rows] == list(states.CASES)
         and all(row.get('actual_cold_import_verified') is True and row.get('complete') is True for row in rows),
         'all_ten_cold_imports')
    pointer_path = Path(COLD['pointer']['path'])
    reference = c.pointer_ref(data, pointer_path)
    pointer = c.pointer(data, reference, seal, 'accepted_native', full=True)
    folder = c.member(data, pointer['attempt_relative'])/'native-gate/native/AxoneRetainedPostCalColdImport'/state['model_id']
    selected = rows[state['ordinal']-60]
    need(c.record(folder/'study.json') == selected['study_record'], 'same_cold_study')
    study = imported.read(folder/'study.json')
    entries = [row for row in study['artifacts'] if row['path'] == 'parent-state.json']
    need(len(entries) == 1 and entries[0]['encoding'] == 'identity', 'cold_original_state_member')
    raw = (folder/'parent-state.json').read_bytes()
    need(c.record(folder/'parent-state.json') == {key: entries[0]['stored_'+key] for key in ('bytes', 'sha256')}
         and json.loads(raw) == state, 'cold_byte_bound_original_state')
    return pointer, reference, folder


def admit(data, declaration, corpus, seal, codec):
    """Admit one frozen model; never attest its missing old Test or the full P7."""
    shape(declaration)
    data = Path(data).resolve(strict=True)
    evidence = declaration['retained_postcal_parent_evidence']
    state = evidence['state']
    imported.actual(POLICY)
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    context = imported.read_parent(data, state, imported.read(POLICY['path']), canonical, full=True)
    need(binding(context) == declaration, 'exact_derived_binding')
    cold, _, cold_folder = cold_admission(data, state, seal)
    source = context['condition']['corpus_record']
    expected = dict(workspace_path=source['workspace_path'], bytes=source['canonical_lf_bytes'], sha256=source['canonical_lf_sha256'])
    need(corpus['span_ms'] == 200 and corpus['frequency_hz'] == 20000 and corpus['parent_corpus_record'] == expected,
         'same_published_P7_corpus')
    from robustness_parent_corpus import validate
    source_path = c.SDKS/states.ROOT[:8]/source['workspace_path']
    validate(source_path.read_bytes(), corpus, context['corpus'])
    paths = dict(audit_policy=Path(POLICY['path']), published_parent_corpus=source_path,
                 original_native_job=c.member(data, context['original_job_reference']['data_relative_path']),
                 original_numeric_result=Path(state['existing_numeric_result']['path']),
                 cold_pointer=Path(COLD['pointer']['path']), cold_manifest=c.member(data, cold['manifest_relative']),
                 cold_study=cold_folder/'study.json', cold_original_state=cold_folder/'parent-state.json')
    for key, ref in state['audit_reference'].items():
        if key in ('owner', 'proof'): paths['original_audit_'+key] = Path(ref['path'])
    for key, ref in COLD.items(): paths['cold_'+key] = Path(ref['path'])
    for key, ref in context['artifacts'].items(): paths['original_'+key.replace('.', '_')] = c.member(data, ref['data_relative_path'])
    for ref in (POLICY, *COLD.values()): imported.actual(ref)
    return context['lock'], context['archive'], dict(
        native_pointer=Path(state['original_native_pointer']['path']), native=context['native'],
        analysis_pointer=Path(state['existing_numeric_pointer']['path']), analysis=context['numeric'],
        trained=True, calibration_confirmed=False, evidence_kind=EVIDENCE,
        original_native_execution_verified=False, original_complete_test_attested=False,
        original_runtime_uncertainty_preserved=True, actual_cold_import_verified=True,
        original_runtime_status=evidence['original_runtime_status'], additional_external_inputs=paths)
