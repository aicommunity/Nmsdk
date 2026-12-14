"""Read sealed node-profile growth evidence without executing a model."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import socket
import struct
import sys
import traceback


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scalar(node, name, kind):
    parameter = node['parameters'][name]
    require(parameter['binding'] is False and parameter['data']['type'] == kind,
            'unexpected_profile_parameter:' + name)
    value = parameter['data']['value']
    if kind == 'binary64':
        require(isinstance(value, str) and re.fullmatch('[0-9a-f]{16}', value), 'invalid_profile_binary64')
        value = struct.unpack('>d', bytes.fromhex(value))[0]
        require(math.isfinite(value), 'nonfinite_profile_parameter')
    elif kind == 'boolean':
        require(type(value) is bool, 'invalid_profile_boolean')
    elif kind in ('signed_integer', 'unsigned_integer'):
        require(isinstance(value, str) and re.fullmatch('-?[0-9]+', value), 'invalid_profile_integer')
        value = int(value)
    return value


def rename_classes(model, names):
    for node in model['nodes']:
        node['class'] = names.get(node['class'], node['class'])
        for key in ('MembraneClassName', 'ExcChannelClassName', 'InhChannelClassName'):
            if key in node['parameters']:
                parameter = node['parameters'][key]
                require(parameter['binding'] is False and parameter['data']['type'] == 'utf8',
                        'bound_profile_image_name')
                parameter['data']['value'] = names.get(parameter['data']['value'], parameter['data']['value'])
    return model


def identity(value, canonical):
    require(value['valid'] is True and value['diagnostics'] == [] and
            value['sha256'] == canonical(value['model']), 'profile_identity_invalid')
    nodes = {node['path']: node for node in value['model']['nodes']}
    require(len(nodes) == len(value['model']['nodes']), 'duplicate_profile_nodes')
    return nodes


def physics(nodes, count, profile):
    segments = {path for path in nodes if re.fullmatch(r'\$\.Segment[1-9][0-9]*', path)}
    require(segments == {f'$.Segment{i}' for i in range(1, count + 1)}, 'profile_segment_inventory')
    for node in nodes.values():
        require(node['frequency_hz'] == str(profile['frequency_hz']) and
                scalar(node, 'TimeStep', 'unsigned_integer') == profile['frequency_hz'], 'profile_effective_clock')
    for i in range(1, count + 1):
        prefix = f'$.Segment{i}'
        for channel in ('ExcChannel', 'InhChannel'):
            require(scalar(nodes[prefix + '.Soma.' + channel], 'Capacity', 'binary64') == profile['capacity_f'],
                    'profile_effective_capacity')
        zone = nodes[prefix + '.LTZone']
        for name, key in (('TimeConstant', 'lt_time_constant_s'), ('Threshold', 'threshold'),
                          ('ThresholdOff', 'threshold_off'), ('PulseAmplitude', 'pulse_amplitude')):
            require(scalar(zone, name, 'binary64') == profile[key], 'profile_lt_parameter:' + name)
        for name, key in (('UseLTZIntegtation', 'integrate'), ('UseSpikeStabilizer', 'stabilize_spike')):
            require(scalar(zone, name, 'boolean') == profile[key], 'profile_lt_flag:' + name)


def section(model, prefix):
    result = {}
    for original in model['nodes']:
        if original['path'] == prefix or original['path'].startswith(prefix + '.'):
            node = copy.deepcopy(original)
            node['path'] = '$' + node['path'][len(prefix):]
            result[node['path']] = node
    bindings = []
    for binding in model['bindings']:
        if not all(binding[key].startswith(prefix + '.') or binding[key].startswith(prefix + ':')
                   for key in ('source', 'target')):
            continue
        value = dict(binding)
        for key in ('source', 'target'):
            value[key] = '$' + value[key][len(prefix):]
        bindings.append(json.dumps(value, sort_keys=True))
    return result, sorted(bindings)


def trace(path, count, frequency):
    columns = ['tick', 'time', 'source', 'control', 'profile']
    columns += [f'control_node{i}{suffix}' for i in range(1, 4) for suffix in ('', '_soma', '_lt')]
    columns += [f'node{i}{suffix}' for i in range(1, count + 1) for suffix in ('', '_soma', '_lt')]
    data = {key: [] for key in columns}
    with path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == columns, 'profile_trace_columns')
        for tick, row in enumerate(reader):
            require(None not in row and all(value is not None for value in row.values()), 'profile_incomplete_row')
            values = {key: float(row[key]) for key in columns}
            require(all(math.isfinite(value) for value in values.values()) and values['tick'] == tick and
                    abs(values['time'] - tick / frequency) <= 1e-12, 'profile_invalid_trace_grid')
            for key, value in values.items():
                data[key].append(value)
    require(len(data['time']) == 5001, 'profile_incomplete_window')
    for key in ('source', 'control', 'profile') + tuple(f'node{i}' for i in range(1, count + 1)):
        require(set(data[key]).issubset({0., 1.}), 'profile_nonbinary_pulse:' + key)
    require(data['profile'] == data[f'node{count}'], 'profile_terminal_differs_from_last_node')
    for i in range(1, 4):
        for suffix in ('', '_soma', '_lt'):
            require(data[f'node{i}{suffix}'] == data[f'control_node{i}{suffix}'], 'profile_prefix_waveform_changed')
    return data


def events(values):
    result = []
    for tick, value in enumerate(values):
        if value > .5 and (tick == 0 or values[tick - 1] <= .5):
            result.append({'onset_tick': tick, 'end_tick': tick + 1})
        elif value <= .5 and tick and values[tick - 1] > .5:
            result[-1]['end_tick'] = tick
    if result and values[-1] > .5:
        result[-1]['end_tick'] = len(values)
    for event in result:
        event['left_censored'] = event['onset_tick'] == 0
        event['right_censored'] = event['end_tick'] == len(values)
    return result


def audit_case(folder, case, profile, canonical, calibrated):
    require({path.name for path in folder.iterdir()} == {'before.csv', 'after.csv', 'result.json'}, 'profile_case_artifacts')
    metadata = read(folder / 'result.json')
    require(metadata['kind'] == 'axone_uniform_node_growth' and metadata['schema_version'] == 1 and
            metadata['carrier'] == case['carrier'] and metadata['training_performed'] is False and
            metadata['connected_receiver_edit'] is False, 'profile_case_claim_changed')
    before, direct, grown = (metadata[key] for key in ('initial_profile_identity', 'direct_overlay_identity', 'grown_identity'))
    before_nodes, direct_nodes, grown_nodes = (identity(value, canonical) for value in (before, direct, grown))
    for nodes, count in ((before_nodes, 3), (direct_nodes, 3), (grown_nodes, 7)):
        physics(nodes, count, profile)
    require(case['initial_nodes'] == 3 and case['grown_nodes'] == 7 and case['samples_per_window'] == 5001 and
            case['window_end_tick'] == 5000, 'profile_declared_geometry_changed')
    count_property = 'NumSegments' if case['carrier'] == 'NAxoneChain' else 'NumNodes'
    for nodes, count in ((before_nodes, 3), (direct_nodes, 3), (grown_nodes, 7)):
        require(scalar(nodes['$'], count_property, 'signed_integer') == count, 'profile_effective_segment_count')
    model = copy.deepcopy(before['model'])
    prefix = 'AxoneUniform_' + case['id']
    names = {prefix + '_Membrane': profile['base_membrane']}
    for role, name in (('Exc', 'ExcChannel'), ('Inh', 'InhChannel')):
        names[prefix + '_' + name] = direct_nodes['$.Segment1.Soma.' + name]['class']
    require(rename_classes(model, names) == direct['model'], 'profile_direct_semantics_changed')
    for i in range(1, 8):
        reference = section(before['model'], f'$.Segment{min(i, 3)}')
        require(section(grown['model'], f'$.Segment{i}') == reference, 'profile_growth_node_physics_or_internal_wiring_changed')
    records = {}
    raw = {}
    for phase, count, claim in (('before', 3, 'baseline'), ('after', 7, 'grown')):
        path = folder / (phase + '.csv')
        data = trace(path, count, profile['frequency_hz'])
        raw[phase] = data
        source_events, output_events = events(data['source']), events(data['profile'])
        require([event['onset_tick'] for event in source_events] == calibrated['calibrated_source_ticks'] and
                all(not event['left_censored'] and not event['right_censored'] and
                    abs((event['end_tick'] - event['onset_tick']) / profile['frequency_hz'] - .001) <= 1 / profile['frequency_hz']
                    for event in source_events), 'profile_actual_source_changed')
        equal = data['control'] == data['profile']
        declared = metadata[claim]
        require(declared == {'samples': 5001, 'source_events': 4, 'output_events': len(output_events),
                             'control_waveform_equal': equal, 'prefix_waveforms_equal': True}, 'profile_native_summary_mismatch')
        if phase == 'before':
            require(equal and len(output_events) == 4, 'profile_baseline_not_equivalent')
        records[phase] = {'samples': 5001, 'csv_sha256': sha(path), 'source_events': source_events,
                          'output_events': output_events, 'output_count': len(output_events),
                          'all_original_prefix_samples_equal': True,
                          'node_events': [events(data[f'node{i}']) for i in range(1, count + 1)]}
    for key in raw['before']:
        if key not in ('profile',):
            require(raw['before'][key] == raw['after'][key], 'profile_unchanged_prefix_replay_differs:' + key)
    return {'id': case['id'], 'capture_valid': True, 'carrier': case['carrier'], 'initial_nodes': 3, 'grown_nodes': 7,
            'direct_semantics_equivalent': True, 'grown_node_physics_inherited': True, 'records': records,
            'model_sha256': {name: metadata[name]['sha256'] for name in
                             ('initial_profile_identity', 'direct_overlay_identity', 'grown_identity')}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    require(sha(args.archive_adapter) == args.archive_adapter_sha256, 'profile_archive_adapter_changed')
    spec = importlib.util.spec_from_file_location('profile_archive', args.archive_adapter)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_profile_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_uniform_node_profile_analysis', 'schema_version': 1, 'analysis_complete': False,
              'scientific_verdict': None, 'model_executed': False, 'training': False, 'full_P2_accepted': False,
              'connected_receiver_edit': False, 'producer_sha256': sha(Path(__file__)), 'rows': []}
    try:
        adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id, verify_pointer=args.gate_pointer,
                                         maximum_bytes=4 * 1024**3, maximum_files=20000))
        pointer = read(args.gate_pointer)
        status = pointer['status']
        require(status['role'] == 'native' and status['native_checks_passed'] is True and status['validity'] == 'valid' and
                status['process_closure'] == 'bound_windows_job_closed' and
                status['process_evidence']['runtime_provenance'] == 'loaded_files_captured' and
                status['process_evidence']['cooperative_capture'] == 'completed', 'complete_captured_profile_gate_required')
        gate = data / pointer['attempt_relative']
        runtime, verdict, contract = (read(gate / name) for name in ('runtime.json', 'result.json', 'source-protocol.json'))
        require(contract['kind'] == 'axone_uniform_node_profile_contract' and contract['schema_version'] == 1 and
                verdict['expected_cases'] == 4 and len(contract['expected_test_ids']) == 4 and
                [case['id'] for case in contract['cases']] == ['chain', 'chain_delay'], 'complete_profile_inventory_required')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source) == runtime['source_closure'], 'profile_sdk_changed')
        calibration_path = source / 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/manual-delay-calibrated-v1/span25_f20000.json'
        calibrated = read(calibration_path)
        require(calibrated['frequency_hz'] == contract['profile']['frequency_hz'] == 20000, 'profile_calibration_clock')
        directory = gate / 'native-gate/native/AxoneNodeStorageProfile'
        require({path.name for path in directory.iterdir()} == {'chain', 'chain_delay'}, 'profile_artifact_inventory')
        for case in contract['cases']:
            result['rows'].append(audit_case(directory / case['id'], case, contract['profile'], canonical_model_sha256, calibrated))
        require(source_closure(source) == runtime['source_closure'], 'profile_analysis_changed_sdk')
        result.update(analysis_complete=True, input_manifest_sha256=pointer['manifest']['sha256'],
                      source_commit=verdict['source_commit'], source_calibration_sha256=sha(calibration_path),
                      archive_adapter_sha256=args.archive_adapter_sha256,
                      native_assertion_only=['base image immutability and registration collision', 'invalid recipe before publication',
                                             'old native object addresses retained during growth'],
                      scope='Full typed direct/profile equivalence, all grown-node physics and internal bindings, four complete raw windows and unchanged prefix waveforms. Quiescent chains without receivers; no structural learning or connected-graph transaction.')
    except BaseException as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    with (output / 'result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'cases': len(result['rows']), 'error': result.get('error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
