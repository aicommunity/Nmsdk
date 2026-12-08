"""Independently audit one complete P7 Native batch and its frozen P6 parent."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
from robustness_batch_reader import audit_batch, identifier, need

PREFIX = 'P7Windows/AxoneRobustnessWindowBatch.ExecutesEveryWholeDeclaredConditionOnItsFrozenParent/'
PROTOCOL = 'P7-robustness-window-batches-v1'
BASE = h.BASE+'P7/'


def source_document(source, declared, record):
    name = record['workspace_path']
    need(type(name) is str and name.startswith(BASE) and name in declared, 'registered_source_member')
    raw = h.member(source, name).read_bytes()
    need(b'\r' not in raw and type(record['bytes']) is int and len(raw) == record['bytes'] and
         h.sha(raw) == record['sha256'] and declared[name]['canonical_lf_bytes'] == len(raw) and
         declared[name]['canonical_lf_sha256'] == h.sha(raw), 'exact_source_bytes')
    return json.loads(raw)


def native_case(data, path, seal):
    pointer = h.verified_pointer(data, path, seal, True)
    gate = h.member(data, pointer['attempt_relative'])
    verdict, protocol = h.read(gate/'result.json'), h.read(gate/'source-protocol.json')
    selected = verdict.get('selected_test_id')
    need(protocol.get('kind') == 'axone_robustness_window_batch_contract' and
         protocol.get('protocol_id') == PROTOCOL and protocol.get('runtime_execution_allowed') is True and
         verdict.get('complete') is True and verdict.get('native_checks_passed') is True and
         type(verdict.get('expected_cases')) is int and verdict['expected_cases'] == 1 and
         type(selected) is str and selected.startswith(PREFIX) and selected in protocol['expected_test_ids'], 'native_scope')
    case = identifier(selected[len(PREFIX):])
    tests = list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    need(len(tests) == 1 and tests[0].get('classname')+'.'+tests[0].get('name') == selected and
         tests[0].get('status') == 'run' and tests[0].get('result') == 'completed' and
         not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')), 'actual_native_case')
    if (gate/'external-inputs.bundle.json').exists():
        from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
        verify_gate(gate)
    return {'pointer': pointer, 'pointer_path': Path(path).resolve(strict=True),
            'gate': gate, 'protocol': protocol, 'case_id': case}


def audit_process(gate):
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    runtime = h.read(gate/'runtime.json')
    executable = verify_runtime(runtime)
    folder = gate/'native-gate/process'
    result = h.read(folder/'result.json')
    owned = h.read(folder/'owned-process.json')
    need(result.get('execution') == 'completed' and result.get('validity') == 'valid' and
         type(result.get('returncode')) is int and result['returncode'] == 0 and
         result.get('all_processes_closed') is True and result.get('runtime_provenance') == 'loaded_files_captured' and
         result.get('cooperative_capture') == 'completed' and not result.get('descendants_terminated') and
         owned['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
         owned['creation_filetime'] == result['process_times']['creation_filetime'] and
         int(result['process_times']['exit_filetime']) > int(owned['creation_filetime']), 'closed_captured_process')
    ready = {'kind': 'native_runtime_capture_ready', 'schema_version': 2,
             'pid': owned['pid'], 'creation_filetime': owned['creation_filetime']}
    need(h.read(folder/'capture-ready.json') == ready and
         h.read(folder/'capture-ack.json') == dict(ready, kind='native_runtime_capture_ack'), 'capture_handshake')
    observed = h.read(folder/'loaded-files.json')
    boundary = h.read(folder/'boundary-loaded-files.json')
    need(type(observed) is list and type(boundary) is list and observed and boundary, 'loaded_maps')
    actual = {}
    for record in observed:
        key = os.path.normcase(str(Path(record['path']).resolve(strict=True)))
        need(key not in actual and file_record(Path(record['path'])) == record, 'loaded_file_changed_or_duplicate')
        actual[key] = record
    need(all(actual.get(os.path.normcase(str(Path(r['path']).resolve(strict=True)))) == r for r in boundary) and
         os.path.normcase(str(executable)) in actual and
         any(Path(r['path']).name.lower() == 'qt5core.dll' for r in boundary), 'boundary_map_coverage')
    return {'runtime_fingerprint': runtime['runtime_fingerprint'], 'actual_loaded_files': len(observed),
            'cooperative_boundary_files': len(boundary), 'process_times': result['process_times'],
            'closed_process_and_actual_loaded_file_bytes_verified': True}


def parent_file(data, pointer, record, codec):
    manifest_path = h.member(data, pointer['manifest_relative'])
    manifest_raw = manifest_path.read_bytes()
    need(len(manifest_raw) == pointer['manifest']['bytes'] and
         h.sha(manifest_raw) == pointer['manifest']['sha256'], 'parent_manifest')
    manifest = json.loads(manifest_raw)
    folder = h.member(data, pointer['attempt_relative'])
    path = h.member(data, record['data_relative_path'])
    need(path.is_relative_to(folder) and not path.is_symlink() and not path.is_junction(), 'parent_member_scope')
    declared = manifest['files'][path.relative_to(folder).as_posix()]
    need(declared['bytes'] == record['stored_bytes'] and declared['sha256'] == record['stored_sha256'], 'parent_member_declaration')
    return codec.payload(path.parent, dict(record, path=path.name))


def training_provenance(family, analysis, study, locked):
    """Keep original Train lineage and capture limitations of a real P6 parent."""
    main = family == 'P4'
    trained = analysis['source_training_complete' if main else 'training_complete']
    confirmed = analysis['calibration']['confirmed']
    captured = analysis.get('source_training_native_execution_verified', True) if main else True
    need(all(type(v) is bool for v in (trained, confirmed, captured)), 'parent_outcome_types')
    kind = analysis.get('training_parent_provenance', 'direct_training_v1')
    need(kind in ('direct_training_v1', 'physical_reconstruction_v1', 'retained_training_payload_v1') and
         (main or kind == 'direct_training_v1'), 'known_training_provenance')
    original = analysis.get('original_training_native_manifest_sha256', analysis['parent_native_manifest_sha256'])
    original_analysis = analysis.get('original_training_analysis_manifest_sha256', analysis['parent_analysis_manifest_sha256'])
    need(all(type(v) is str and len(v) == 64 and set(v) <= set('0123456789abcdef')
             for v in (original, original_analysis)), 'original_training_manifest_hashes')
    if main:
        need(study.get('source_training_native_execution_verified', True) is captured and
             locked.get('training_native_execution_verified', True) is captured and
             study.get('training_parent_provenance', 'direct_training_v1') == kind,
             'parent_capture_or_provenance_changed')
    if kind == 'direct_training_v1':
        need(captured and original == analysis['parent_native_manifest_sha256'] and
             original_analysis == analysis['parent_analysis_manifest_sha256'], 'direct_training_lineage')
    else:
        need(study.get('original_training_native_manifest_sha256') == original and
             study.get('original_training_analysis_manifest_sha256') == original_analysis,
             'original_training_lineage_changed')
        if kind == 'retained_training_payload_v1':
            from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import CASES
            case = analysis['case_id']
            need(case in CASES and not captured and
                 analysis.get('diagnostic_due_to_parent_capture') is True and
                 study.get('diagnostic_due_to_parent_capture') is True and
                 (original, original_analysis) == CASES[case][1:], 'finite_retained_parent_scope')
        else:
            need(captured, 'reconstructed_parent_capture_required')
    return trained, trained and captured and confirmed, original, original_analysis


def parent(data, binding, corpus, seal, codec):
    if type(binding.get('schema_version')) is int and binding['schema_version'] == 3:
        from retained_postcal_p7_parent import admit
        return admit(data,binding,corpus,seal,codec)
    if type(binding.get('schema_version')) is int and binding['schema_version'] == 2:
        from retained_p7_parent import admit
        return admit(data,binding,corpus,seal,codec)
    need(type(binding.get('schema_version')) is int and binding['schema_version'] == 1,'parent_binding_schema')
    import all_span_local_evaluation as e
    family = binding['source_family']
    need(family in ('P4', 'P5'), 'parent_family')
    name = binding['evaluation_native_pointer']['archive_relative']
    native = (h.native_case(data, h.member(data, name), seal, 'evaluation', binding['model_id'])
              if family == 'P4' else e.evaluation_case(data, h.member(data, name), seal))
    h.bound_pointer(data, binding['evaluation_native_pointer'], native)
    source, declared = h.checked_source(native)
    analysis_path = h.member(data, binding['evaluation_analysis_pointer']['archive_relative'])
    pointer = h.verified_pointer(data, analysis_path, seal, False)
    resolved = {'pointer': pointer, 'pointer_path': analysis_path}
    h.bound_pointer(data, binding['evaluation_analysis_pointer'], resolved)
    need(binding['evaluation_analysis_result']['data_relative_path'] == pointer['attempt_relative']+'/result.json', 'parent_analysis_member')
    analysis = json.loads(parent_file(data, pointer, binding['evaluation_analysis_result'], codec))
    reader = 'Analyze-Server15MainEvaluation.py' if family == 'P4' else 'Analyze-Server15AllSpanLocalEvaluation.py'
    need(h.SCRIPTS+reader in declared and analysis.get('producer_sha256') == h.sha((source/(h.SCRIPTS+reader)).read_bytes()) and
         analysis.get('kind') == ('axone_main_evaluation_analysis' if family == 'P4' else 'axone_all_spans_local_m4_evaluation_analysis') and
         analysis.get('analysis_complete') is True and analysis.get('native_execution_verified') is True and
         analysis.get('classification_evaluated') is True and analysis.get('case_id') == binding['model_id'] == native['case_id'] and
         analysis.get('native_manifest_sha256') == native['pointer']['manifest']['sha256'], 'completed_independent_P6')
    archive = json.loads(parent_file(data, native['pointer'], binding['evaluation_archive'], codec))
    locked = json.loads(parent_file(data, native['pointer'], binding['pre_test_lock'], codec))
    study = json.loads(parent_file(data, native['pointer'], binding['evaluation_native_study'], codec))
    raw_corpus = parent_file(data, native['pointer'], binding['evaluation_corpus'], codec)
    p6corpus = json.loads(raw_corpus)
    from robustness_parent_corpus import registered
    source_corpus_path = registered(source,declared,corpus,p6corpus)
    trained, accepted, training_manifest, training_analysis_manifest = training_provenance(family, analysis, study, locked)
    calibration = analysis['calibration']
    need(study['kind'] == ('axone_main_evaluation_observation' if family == 'P4' else 'axone_all_spans_local_m4_evaluation_observation') and
         study.get('complete') is True and study['id'] == binding['model_id'] and
         archive['kind'] == 'axone_network_archive' and archive['training_attested'] is False and
         archive['dynamic_checkpoint'] is False and archive['physical_identity'] == locked['identity'] and
         locked['training_complete'] is trained and locked['calibration_complete'] is calibration['confirmed'] and
         locked['classifier_accepted_before_test'] is analysis['classifier_accepted_before_test'] is accepted and
         locked['diagnostic_evaluation'] is analysis['diagnostic_evaluation'] is (not accepted) and
         binding['classifier_accepted_before_test'] is accepted and
         locked['threshold'] == calibration['threshold'] and
         archive['lineage']['run_id'] == binding['model_id'] and
         archive['lineage']['parent_training_manifest_sha256'] == training_manifest and
         archive['lineage']['parent_training_analysis_sha256'] == training_analysis_manifest and
         corpus['nominal_target_exact'] == p6corpus['target'] and
         corpus['historical_matrix_exact'] == p6corpus['historical_matrix'], 'frozen_P6_lineage_or_exact_corpus')
    # The accepted P6 reader already audited the full Train chain. Recheck its
    # sealed evidence and explicit hashes; no new Train/Cal/Test is performed.
    return locked, archive, {'native_pointer': native['pointer_path'], 'native': native['pointer'],
                             'analysis_pointer': analysis_path, 'analysis': pointer,
                             'trained': trained, 'calibration_confirmed': calibration['confirmed'],
                             'source_corpus_path':source_corpus_path}


def initial_result():
    return {'kind': 'axone_robustness_batch_analysis', 'schema_version': 1, 'analysis_complete': False,
              'models_executed': False, 'training_performed': False, 'calibration_performed': False,
              'native_execution_verified': False, 'producer_sha256': h.sha(Path(__file__).read_bytes())}


def readback(data, path, seal, group_pointer=None):
    """Strict complete readback; does not create an output or catch failures."""
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    data, _, _ = seal.root_identity(data, h.ARCHIVE)
    result = initial_result()
    native = native_case(data, path, seal)
    source, declared = h.checked_source(native)
    from Scripts.StructTrain.AxoneTimeLearner.arbor_transfer_audit import producer_modules
    producer_modules(source, seal)
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    codec = h.load('P7_batch_codec', source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    events = h.load('P7_batch_events', source/(h.SCRIPTS+'Analyze-Server15LongStreamReadout.py')).EventAccumulator
    index_name = BASE+'window-batches-v1/index.json'
    need(index_name in declared, 'registered_index')
    index = h.read(source/index_name)
    need(index['kind'] == 'axone_robustness_runtime_index' and index['runtime_execution_allowed'] is True, 'bound_index')
    selected = []
    for record in index['shards']:
        shard = source_document(source, declared, record)
        need(shard['kind'] == 'axone_robustness_runtime_task_shard' and 0 < len(shard['tasks']) <= 256, 'shard')
        selected.extend(r['record'] for r in shard['tasks'] if r['id'] == native['case_id'])
    need(len(selected) == 1, 'unique_selected_task')
    condition = source_document(source, declared, selected[0])
    need(condition['id'] == native['case_id'], 'selected_condition')
    need(('accounted_parent_catalog' in condition) == ('accounted_parent_catalog' in index) and
         condition.get('accounted_parent_catalog') == index.get('accounted_parent_catalog'), 'same_accounted_catalogue')
    if 'accounted_parent_catalog' in condition:
        import accounted_parent_catalog as accounted
        from retained_p7_parent import input_adapter
        accounted.handoff(data,condition['accounted_parent_catalog'],seal,input_adapter())
    from robustness_runtime_projection import source_condition, source_provenance
    source_document(source, declared, condition['source_condition_record'])
    source_condition(source, condition)
    source_provenance(source, condition)
    binding, plan, partition, corpus = [source_document(source, declared, condition[k]) for k in
        ('parent_binding_record', 'plan_record', 'batch_source_record', 'corpus_record')]
    locked, archive, parents = parent(data, binding, corpus, seal, codec)
    from robustness_primary_claim import archived as archived_claim
    claim = archived_claim(native['gate'], condition, binding,
        h.read(native['gate']/'runtime.json')['source_closure']['root']['head'], native['gate'].name)
    process = audit_process(native['gate'])
    group_evidence = None
    if native['protocol'].get('scope') == 'all-310-parents-v1':
        from robustness_archived_group import readback as archived_group
        group_evidence = archived_group(data, native, source, condition,
            h.read(native['gate']/'runtime.json')['source_closure']['root']['head'], seal, group_pointer)
    else:
        need(native['protocol'].get('scope') == 'engineering-single-parent-v1' and group_pointer is None and
             not (native['gate']/'native-group-admission-before.json').exists(), 'engineering_is_not_scientific_group')
    folder = native['gate']/'native-gate/native/AxoneRobustnessWindowBatch'/native['case_id']
    study = h.read(folder/'study.json')
    waveform = audit_batch(folder, study, condition, binding, plan, partition, corpus,
                           locked, archive, codec, canonical, events)
    parent_pointers = [(parents['native_pointer'], parents['native'], True),(parents['analysis_pointer'], parents['analysis'], False)]
    if parents.get('evidence_kind') in ('retained_main_composite','retained_postcal_partial'):
        rechecked_lock,rechecked_archive,rechecked_parents = parent(data,binding,corpus,seal,codec)
        need(rechecked_lock == locked and rechecked_archive == archive and rechecked_parents == parents,'retained_parent_changed_during_analysis')
        parent_pointers = []
    for p, original, is_native in [(native['pointer_path'], native['pointer'], True),*parent_pointers]:
        need(h.verified_pointer(data, p, seal, is_native) == original, 'parent_changed_during_analysis')
    need(h.checked_source(native)[0] == source, 'source_changed_during_analysis')
    dependencies = producer_modules(source, seal)
    result.update(analysis_complete=True, native_execution_verified=True, case_id=native['case_id'],
        source_commit=h.read(native['gate']/'runtime.json')['source_closure']['root']['head'],
        native_manifest_sha256=native['pointer']['manifest']['sha256'],
        P6_native_manifest_sha256=parents['native']['manifest']['sha256'],
        P6_analysis_manifest_sha256=parents['analysis']['manifest']['sha256'],
        process=process, waveform=waveform, reader_dependencies=dependencies, primary_claim=claim,
        archived_group_evidence=group_evidence)
    if parents.get('evidence_kind') == 'retained_main_composite':
        evidence = binding['retained_parent_evidence']
        result.update(P6_evidence_kind='retained_main_composite',P6_original_native_execution_verified=False,
            P6_composite_native_execution_verified=False,P6_new_tail_native_execution_verified=True,P6_original_runtime_uncertainty_preserved=True,
            P6_original_native_manifest_sha256=evidence['pointers']['original_native_pointer']['manifest_sha256'])
    if parents.get('evidence_kind') == 'retained_postcal_partial':
        state = binding['retained_postcal_parent_evidence']['state']
        result.update(P6_evidence_kind='retained_postcal_partial',P6_original_native_execution_verified=False,
            P6_original_complete_test_attested=False,P6_original_runtime_uncertainty_preserved=True,
            P6_original_runtime_status=parents['original_runtime_status'],P7_parent_cold_import_verified=True,
            P6_original_complete_numeric_windows=state['original_complete_numeric_windows'],
            P6_original_missing_windows=state['original_missing_windows'],
            P6_original_rejected_windows=state['original_rejected_windows'],P6_original_clock_gaps=state['original_clock_gaps'])
    return result


def analyze(data, path, seal, output, group_pointer=None):
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    data, _, _ = seal.root_identity(data, h.ARCHIVE)
    output = output.resolve()
    need(output.is_relative_to(data/'Experiments') and not output.exists(), 'fresh_analysis')
    output.mkdir()
    result = initial_result()
    try:
        result = readback(data, path, seal, group_pointer)
    except Exception as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('analysis_complete', 'case_id', 'error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--archive-adapter-sha256', required=True)
    p.add_argument('--native-group-pointer', type=Path)
    a = p.parse_args()
    sys.dont_write_bytecode = True
    need(h.sha(a.archive_adapter.read_bytes()) == a.archive_adapter_sha256, 'archive_adapter_bytes')
    seal = h.load('P7_batch_archive', a.archive_adapter)
    return analyze(a.data_root, a.gate_pointer, seal, a.output, a.native_group_pointer)


if __name__ == '__main__':
    raise SystemExit(main())
