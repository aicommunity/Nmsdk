"""Read one real P7 engineering replay, including every complete batch artifact."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
import main_evaluation_lineage as h

KIND = 'axone_robustness_window_control_case_analysis'


def load_batch_reader():
    return h.load('P7_control_batch_reader', Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))


def fingerprints(study):
    rows = study.get('artifacts')
    c.need(type(rows) is list and rows and len({r['path'] for r in rows}) == len(rows), 'artifact_inventory')
    result = []
    for row in sorted(rows, key=lambda r: r['path']):
        c.need(type(row.get('raw_bytes')) is int and row['raw_bytes'] > 0 and
               type(row.get('raw_sha256')) is str and re.fullmatch('[0-9a-f]{64}', row['raw_sha256']), 'artifact_fingerprint')
        result.append({k: row[k] for k in ('path', 'raw_bytes', 'raw_sha256')})
    return result


def parity(rows):
    """Check already supplied summaries only; never authorize a native group."""
    c.need(type(rows) is dict and set(rows) == set(c.CASES), 'parity_eleven_cases')
    baseline = rows['serial_0'];intervals = {}
    common = ('controlled_condition_id', 'source_commit', 'P6_native_manifest_sha256',
              'P6_analysis_manifest_sha256', 'runtime_content_sha256', 'actual_windows',
              'actual_samples', 'raw_artifact_fingerprints')
    for case in c.CASES:
        value = rows[case]
        c.need(value.get('kind') == KIND and value.get('analysis_complete') is True and
               value.get('native_execution_verified') is True and value.get('engineering_only') is True and
               type(value.get('primary_scientific_replicates')) is int and value['primary_scientific_replicates'] == 0 and
               value.get('models_executed') is False and value.get('case_id') == case and
               all(value.get(key) == baseline.get(key) and key in value for key in common), 'parity_case_scope_or_bytes')
        c.native.identifier(value['controlled_condition_id'])
        c.need(type(value['source_commit']) is str and re.fullmatch('[0-9a-f]{40}', value['source_commit']) and
               all(type(value[k]) is str and re.fullmatch('[0-9a-f]{64}', value[k]) for k in
                   ('P6_native_manifest_sha256', 'P6_analysis_manifest_sha256', 'runtime_content_sha256')) and
               all(type(value[k]) is int and value[k] > 0 for k in ('actual_windows', 'actual_samples')) and
               fingerprints({'artifacts': value['raw_artifact_fingerprints']}) == value['raw_artifact_fingerprints'], 'parity_physical_inventory')
        times = value['process']['process_times']
        c.need(all(type(times[k]) in (int, str) and re.fullmatch('[0-9]+', str(times[k]))
                   for k in ('creation_filetime', 'exit_filetime')), 'parity_process_times')
        interval = [int(times[k]) for k in ('creation_filetime', 'exit_filetime')]
        c.need(0 < interval[0] < interval[1] and value['process'].get('closed_process_and_actual_loaded_file_bytes_verified') is True,
               'parity_closed_process')
        intervals[case] = interval
    parallel = [intervals[case] for case in c.CASES[1:]]
    c.need(intervals['serial_0'][1] <= min(v[0] for v in parallel) and
           max(v[0] for v in parallel) < min(v[1] for v in parallel), 'parity_serial_then_ten_overlap')
    return {'kind': 'axone_robustness_control_parity_metadata', 'schema_version': 1,
            'engineering_metadata_only': True, 'native_group_execution_authorized': False,
            'all_physical_artifact_bytes_equal': True, 'all_ten_native_intervals_overlap': True,
            'native_process_intervals_filetime': intervals, 'primary_scientific_replicates': 0}


def native_case(data, path, seal):
    pointer = h.verified_pointer(data, path, seal, True)
    gate = h.member(data, pointer['attempt_relative'])
    verdict = h.read(gate/'result.json');recipe = h.read(gate/'source-protocol.json')
    selected = verdict.get('selected_test_id')
    c.need(selected in c.declared_tests(recipe) and verdict.get('complete') is True and
           verdict.get('native_checks_passed') is True and type(verdict.get('expected_cases')) is int and
           verdict['expected_cases'] == 1, 'real_control_native_scope')
    tests = list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    c.need(len(tests) == 1 and tests[0].get('classname')+'.'+tests[0].get('name') == selected and
           tests[0].get('status') == 'run' and tests[0].get('result') == 'completed' and
           not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')), 'real_control_JUnit')
    from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
    verify_gate(gate)
    return {'pointer': pointer, 'pointer_path': Path(path).resolve(strict=True), 'gate': gate,
            'protocol': recipe, 'case_id': selected[len(c.PREFIX):]}


def analyze(data, path, seal, output):
    c.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    data, _, _ = seal.root_identity(data, h.ARCHIVE)
    output = output.resolve()
    c.need(output.is_relative_to(data/'Experiments') and not output.exists(), 'fresh_control_analysis')
    output.mkdir()
    result = {'kind': KIND, 'schema_version': 1, 'analysis_complete': False, 'native_execution_verified': False,
              'engineering_only': True, 'primary_scientific_replicates': 0, 'models_executed': False,
              'training_performed': False, 'calibration_performed': False, 'scientific_matrix_complete': False,
              'producer_sha256': h.sha(Path(__file__).read_bytes())}
    try:
        native = native_case(data, path, seal);source, declared = h.checked_source(native)
        from Scripts.StructTrain.AxoneTimeLearner.arbor_transfer_audit import producer_modules
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json
        producer_modules(source, seal)
        reader = load_batch_reader()
        plan = reader.source_document(source, declared, native['protocol']['control_plan_record'])
        condition = reader.source_document(source, declared, plan['condition_record'])
        admission = c.recheck(source, data, native['protocol'], condition, c.PREFIX+native['case_id'], seal)
        c.need(h.read(native['gate']/'P7-parent-admission-before.json') == admission ==
               h.read(native['gate']/'P7-parent-admission-after.json'), 'control_parent_admission_capture')
        codec = h.load('P7_control_codec', source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        events = h.load('P7_control_events', source/(h.SCRIPTS+'Analyze-Server15LongStreamReadout.py')).EventAccumulator
        binding, execution, partition, corpus = [reader.source_document(source, declared, condition[key]) for key in
            ('parent_binding_record', 'plan_record', 'batch_source_record', 'corpus_record')]
        locked, archive, parents = reader.parent(data, binding, corpus, seal, codec)
        process = reader.audit_process(native['gate'])
        folder = native['gate']/'native-gate/native/AxoneRobustnessWindowControl'/native['case_id']
        study = h.read(folder/'study.json')
        c.need(study.get('engineering_control') is True and study.get('control_case_id') == native['case_id'] and
               type(study.get('primary_scientific_replicates')) is int and study['primary_scientific_replicates'] == 0 and
               study.get('control_plan_record') == native['protocol']['control_plan_record'], 'control_study_scope')
        waveform = reader.audit_batch(folder, study, condition, binding, execution, partition, corpus,
                                       locked, archive, codec, canonical, events)
        for pointer_path, original, is_native in [(native['pointer_path'], native['pointer'], True),
                (parents['native_pointer'], parents['native'], True), (parents['analysis_pointer'], parents['analysis'], False)]:
            c.need(h.verified_pointer(data, pointer_path, seal, is_native) == original, 'control_archive_changed')
        c.need(c.recheck(source, data, native['protocol'], condition, c.PREFIX+native['case_id'], seal) == admission and
               h.checked_source(native)[0] == source, 'control_source_or_parent_changed')
        runtime = h.read(native['gate']/'runtime.json')
        result.update(analysis_complete=True, native_execution_verified=True, case_id=native['case_id'],
            controlled_condition_id=condition['id'], actual_windows=waveform['actual_windows'],
            actual_samples=waveform['actual_samples'], raw_artifact_fingerprints=fingerprints(study),
            source_commit=runtime['source_closure']['root']['head'], runtime_content_sha256=digest_json(runtime_content_identity(runtime)),
            native_manifest_sha256=native['pointer']['manifest']['sha256'],
            P6_native_manifest_sha256=parents['native']['manifest']['sha256'],
            P6_analysis_manifest_sha256=parents['analysis']['manifest']['sha256'],
            process=process, waveform=waveform, reader_dependencies=producer_modules(source, seal))
    except Exception:
        result['error'] = traceback.format_exc()
    (output/'result.json').write_bytes(c.b.encode(result))
    print(json.dumps({key: result.get(key) for key in ('analysis_complete', 'case_id', 'error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--archive-adapter-sha256', required=True)
    a = p.parse_args();sys.dont_write_bytecode = True
    c.need(h.sha(a.archive_adapter.read_bytes()) == a.archive_adapter_sha256, 'archive_adapter_bytes')
    return analyze(a.data_root, a.gate_pointer, h.load('P7_control_archive', a.archive_adapter), a.output)


if __name__ == '__main__':
    raise SystemExit(main())
