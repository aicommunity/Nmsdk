"""Audit every sample and event of the engineering long-stream readout gate."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

COLUMNS = ['tick', 'time', 'source', 'path1', 'path2', 'soma1', 'soma2', 'lt_input', 'neuron_output']
SHORT = ([.01, .04, .08], [20, 100, 260], 2000, 600, 200001)
LONG = ([x for block in range(8) for x in ([.01 if block == 0 else 3., .08, .16, .24])],
    [69600*block+offset for block in range(8) for offset in (200, 1800, 5000, 9800)], 20000, 527000, 527001)
PREFIX = 'Scripts/StructTrain/AxoneTimeLearner/'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EventAccumulator:
    def __init__(self):
        self.values = []
        self.open = False

    def sample(self, tick, value):
        if value > .5:
            if not self.open:
                self.values.append({'onset_tick': tick, 'end_tick': tick+1, 'peak': value, 'right_censored': False})
            else:
                self.values[-1]['peak'] = max(self.values[-1]['peak'], value)
            self.open = True
        elif self.open:
            self.values[-1]['end_tick'] = tick
            self.open = False

    def finish(self, count):
        if self.open:
            self.values[-1].update(end_tick=count, right_censored=True)
        return self.values


def audit_csv(path, frequency, end):
    accumulators = {name: EventAccumulator() for name in ('source', 'path1', 'path2', 'neuron_output')}
    count = 0
    with path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        need(reader.fieldnames == COLUMNS, 'long_readout_columns')
        for tick, row in enumerate(reader):
            need(tick <= end and None not in row and all(value is not None for value in row.values()), 'long_readout_partial_or_extra_row')
            actual = {name: float(row[name]) for name in COLUMNS}
            need(all(math.isfinite(value) for value in actual.values()), 'long_readout_nonfinite_sample')
            need(actual['tick'] == tick and abs(actual['time']-tick/frequency) <= 1e-12, 'long_readout_missing_duplicate_or_wrong_clock')
            need(actual['source'] in (0., 1.), 'long_readout_nonbinary_source')
            for name, accumulator in accumulators.items():
                accumulator.sample(tick, actual[name])
            count += 1
    need(count == end+1, 'long_readout_incomplete_csv')
    return {name: accumulator.finish(count) for name, accumulator in accumulators.items()}


def audit_window(path, canonical, profile):
    isi, onsets, frequency, end, budget = profile
    value = read(path)
    need(value['kind'] == 'axone_native_readout_check' and value['schema_version'] == 1
        and value['capture_complete'] is True and value['samples'] == end+1 and value['reasons'] == []
        and value['training_performed'] is False and value['training_certificate_created'] is False
        and value['recognition_verdict'] is None, 'long_readout_complete_claim')
    identity = value['identity']
    need(identity['frequency_hz'] == frequency and identity['root_order'] == ['DatasetMatrix', 'Axon', 'Neuron']
        and len(identity['paths']) == 2, 'long_readout_physical_scope')
    hashes = {}
    for label in ('tree', 'receiver'):
        before, after = value[label+'_model_identity'], value[label+'_model_identity_after']
        for snapshot in (before, after):
            need(snapshot['valid'] is True and snapshot['diagnostics'] == []
                and canonical(snapshot['model']) == snapshot['sha256'], 'long_readout_invalid_typed_snapshot')
            paths = [node['path'] for node in snapshot['model']['nodes']]
            need(len(paths) == len(set(paths)), 'long_readout_duplicate_physical_node')
        need(before == after and before['sha256'] == identity[label+'_sha256'], 'long_readout_model_changed')
        hashes[label] = before['sha256']
    stimulus = value['stimulus']
    need(stimulus['source_isi_s'] == isi and stimulus['source_event_count'] == len(isi)
        and stimulus['path_count'] == 2 and stimulus['frequency_hz'] == frequency and stimulus['end_tick'] == end
        and stimulus.get('maximum_samples', 200001) == budget and stimulus['amplitude'] == 1.
        and stimulus['pulse_width_s'] == .001 and stimulus['output_event_threshold'] == .5
        and stimulus['begin_s'] == 0. and abs(stimulus['end_s']-end/frequency) <= 1e-12
        and stimulus['run_id'] and stimulus['trial_id'], 'long_readout_effective_request_changed')
    actual = audit_csv(path.with_suffix('.csv'), frequency, end)
    source = actual['source']
    need(source == value['source_events'] and [event['onset_tick'] for event in source] == onsets
        and all(event['peak'] == 1. and not event['right_censored']
            and abs(event['end_tick']-event['onset_tick']-.001*frequency) <= 2 for event in source),
        'long_readout_actual_source_coverage')
    need([actual['path1'], actual['path2']] == value['terminal_events']
        and actual['neuron_output'] == value['neuron_events'], 'long_readout_events_disagree_with_csv')
    if path.stem == 'silent_receiver':
        need(actual['neuron_output'] == [], 'long_readout_silent_receiver_responded')
    return {'fixture': path.parent.name, 'metadata_sha256': sha(path), 'csv_sha256': sha(path.with_suffix('.csv')),
        'samples': end+1, 'frequency_hz': frequency, 'source_events': len(source),
        'actual_source_onsets': onsets, 'terminal_event_counts': [len(actual[name]) for name in ('path1', 'path2')],
        'neuron_event_count': len(actual['neuron_output']), 'typed_model_sha256': hashes,
        'frozen_model_unchanged': True, 'every_raw_sample_and_reported_event_checked': True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256'):
        p.add_argument('--'+name, required=True)
    a = p.parse_args()
    sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    need(sha(a.archive_adapter) == a.archive_adapter_sha256, 'long_readout_archive_adapter_changed')
    adapter = load(a.archive_adapter, 'long_readout_archive_adapter')
    data, _, _ = adapter.root_identity(a.data_root, a.archive_id)
    out = a.output.resolve()
    need(out.is_relative_to(data/'Experiments') and not out.exists(), 'long_readout_fresh_analysis_required')
    out.mkdir(parents=True)
    result = {'kind': 'axone_long_stream_readout_analysis', 'schema_version': 1, 'analysis_complete': False,
        'model_executed': False, 'training': False, 'classification': False, 'full_P7_completed': False,
        'producer_sha256': sha(Path(__file__)), 'windows': []}
    try:
        helper = load(Path(__file__).with_name('main_evaluation_lineage.py'), 'long_readout_lineage')
        pointer = helper.verified_pointer(data, a.gate_pointer, adapter, True)
        gate = helper.member(data, pointer['attempt_relative'])
        protocol = read(gate/'source-protocol.json')
        verdict = read(gate/'result.json')
        need(protocol['kind'] == 'axone_long_stream_readout_contract' and protocol['protocol_id'] == 'P7-long-stream-readout-v2'
            and protocol['runtime_execution_allowed'] is True and verdict['complete'] is True
            and verdict['native_checks_passed'] is True and verdict['expected_cases'] == len(protocol['expected_test_ids']) == 10
            and verdict.get('selected_test_id') is None, 'long_readout_full_native_gate_required')
        source, declared = helper.checked_source({'gate': gate, 'protocol': protocol})
        producer = declared.get(PREFIX+'Analyze-Server15LongStreamReadout.py')
        need(producer and producer['canonical_lf_sha256'] == sha(Path(__file__)), 'long_readout_unregistered_analysis_producer')
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        tests = list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests) == 10 and {test.get('classname')+'.'+test.get('name') for test in tests} == set(protocol['expected_test_ids'])
            and all(test.get('status') == 'run' and test.get('result') == 'completed'
                and not list(test.iter('failure')) and not list(test.iter('skipped')) for test in tests), 'long_readout_native_xml_inventory')
        folder = gate/'native-gate/native/AxoneNativeProbe'
        complete = {
            'CapturesThirtyTwoEventsPastOriginalLimitWithOneReset/eight_bursts_one_continuous_capture': LONG,
            'CapturesThreeSourceEventsAcrossTwoFrozenLearnedPaths/three_source_two_paths': SHORT,
            'SilentReceiverIsACompleteObservationWithNoRecognitionClaim/silent_receiver': SHORT}
        invalid = {
            'ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues/one_ulp_source': 'axone_readout_native_source_control_changed',
            'ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues/wrong_frequency': 'axone_readout_native_source_control_changed',
            'ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues/wrong_delay': 'axone_readout_generator_controls_changed',
            'LongWindowsRequireAnExplicitBoundBeforeObserving/explicit_long_window_not_executed': 'axone_readout_incomplete_capture',
            'DetectsPatternMutationDuringReadout/pattern_mutation': 'axone_readout_pattern_changed',
            'DetectsFrozenAxonEditDuringReadout/axon_edit': 'axone_readout_frozen_physics_changed',
            'DetectsMissingTickAndRootReset/missing_tick': 'axone_readout_missing_duplicate_or_nonuniform_tick',
            'DetectsMissingTickAndRootReset/unexpected_reset': 'axone_readout_network_lifecycle_changed',
            'IncompleteWindowSinkFailureAndReusedTrialRemainInvalid/partial_window': 'axone_readout_incomplete_capture',
            'IncompleteWindowSinkFailureAndReusedTrialRemainInvalid/sink_failure': 'readout_fixture_sink_failure'}
        names = [name.split('.', 1)[1] for name in protocol['expected_test_ids']]
        files = {path.relative_to(folder).as_posix() for name in names for path in (folder/name).glob('*') if path.is_file()}
        csv_names = {*complete, 'DetectsPatternMutationDuringReadout/pattern_mutation', 'DetectsFrozenAxonEditDuringReadout/axon_edit'}
        expected = {name+'.json' for name in {*complete, *invalid}} | {name+'.csv' for name in csv_names}
        need(files == expected, 'long_readout_raw_artifact_inventory')
        for name, profile in complete.items():
            result['windows'].append(audit_window(folder/(name+'.json'), canonical_model_sha256, profile))
        result['invalid_observations'] = []
        for name, reason in invalid.items():
            path = folder/(name+'.json')
            value = read(path)
            need(value['kind'] == 'axone_native_readout_check' and value['schema_version'] == 1
                and value['capture_complete'] is False and value['training_performed'] is False
                and value['training_certificate_created'] is False and value['recognition_verdict'] is None
                and 0 <= value['samples'] < 601 and reason in value['reasons'], 'long_readout_invalid_observation_promoted')
            if 'explicit_long_window_not_executed' in name:
                need(value['samples'] == 0 and value['stimulus']['maximum_samples'] == 200002, 'long_readout_arming_is_not_execution')
            result['invalid_observations'].append({'fixture': name, 'samples': value['samples'], 'reasons': value['reasons'], 'sha256': sha(path)})
        need(helper.verified_pointer(data, a.gate_pointer, adapter, True) == pointer, 'long_readout_parent_changed_during_analysis')
        need(source_closure(source) == read(gate/'runtime.json')['source_closure'], 'long_readout_sdk_changed_during_analysis')
        result.update(analysis_complete=True, source_commit=verdict['source_commit'],
            native_manifest_sha256=pointer['manifest']['sha256'], native_cases=10, completed_windows=3,
            total_audited_complete_samples=527001+601+601, expected_long_source_events=32,
            scope='Engineering full-length passive readout and regressions only; no trained-model robustness result.')
    except Exception as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({key: result.get(key) for key in ('analysis_complete', 'completed_windows', 'error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
