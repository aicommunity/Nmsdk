"""Read closed source-guard data; compare every frame with immutable baselines."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def module(path, expected, name):
    require(sha(path.read_bytes()) == expected, 'source_guard_dependency_changed')
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def check_control(value, expected):
    require(value == expected, 'source_guard_control_changed')


def check_frozen(raw, reference):
    require(raw == reference, 'source_guard_frozen_window_not_byte_equal')
    value = json.loads(raw)
    require(value['kind'] == 'native_recognition_trial' and value['schema_version'] == 2
            and value['armed'] is True and value['complete'] is True and value['valid'] is True
            and value['censored'] is False and value['evaluation_verdict'] is None
            and value['model_before'] == value['model_after'], 'source_guard_frozen_window_invalid')
    frequency = value['frequency_hz']
    require(frequency == 2000 and len(value['samples']) == 601, 'source_guard_frozen_window_incomplete')
    for index, frame in enumerate(value['samples']):
        require(abs(frame['time'] - value['begin'] - index / frequency) <= 1e-12,
                'source_guard_frozen_clock_changed')
        numbers = [frame['time'], frame['stimulus'], frame['lt_output'], frame['lt_potential'],
                   *frame['soma'], *frame['stimulus_history'], *frame['spike_history']]
        require(all(type(number) in (int, float) and math.isfinite(number) for number in numbers),
                'source_guard_frozen_nonfinite_frame')
    return {'frames': len(value['samples']), 'sha256': sha(raw),
            'source_events': value['stimulus_times'], 'spikes': value['spike_times'],
            'model_revision': value['model_before']}


def reject_mutant(label, callback):
    try:
        callback()
    except (RuntimeError, ValueError):
        return {'id': label, 'rejected': True}
    raise RuntimeError('source_guard_mutation_not_rejected:' + label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'pilot-pointer', 'dendritic-pointer',
                 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    adapter = module(args.archive_adapter, args.archive_adapter_sha256, 'source_guard_archive')
    helper = module(args.gate_helper, args.gate_helper_sha256, 'source_guard_cost')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_source_guard_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_typed_source_guard_analysis', 'schema_version': 1,
              'analysis_complete': False, 'scientific_verdict': None, 'model_executed': False,
              'producer_sha256': sha(Path(__file__).read_bytes())}
    try:
        gate, contract, pointer = helper.native_gate(data, args.gate_pointer, 40, adapter, args)
        pilot, _, pilot_pointer = helper.native_gate(data, args.pilot_pointer, 6, adapter, args)
        dendrite, dendritic_contract, dendritic_pointer = helper.native_gate(data, args.dendritic_pointer, 36, adapter, args)
        require(contract['kind'] == 'axone_typed_source_guard_contract'
                and contract['protocol_id'] == 'P2-typed-source-guard-v2'
                and contract['guard_skipping'] is False and contract['actual_value_checks_every_sample'] is True
                and contract['deferred_values'] == ['Frequency', 'Delay'], 'source_guard_contract_changed')
        require(pilot_pointer['attempt_relative'] == 'NativeChecks/managed-m4-pilot-full-ec479435-01'
                and dendritic_pointer['attempt_relative'] == 'NativeChecks/passive-transfer-full-9db86b41-01'
                and dendritic_contract['kind'] == 'passive_dendritic_transfer_contract'
                and dendritic_contract['protocol_id'] == 'P3-passive-transfer-v5', 'source_guard_baseline_changed')
        runtime = read(gate / 'runtime.json')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source) == runtime['source_closure'], 'source_guard_sdk_changed')
        for record in contract['source_records']:
            raw = (source / record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and sha(raw) == record['canonical_lf_sha256'],
                    'source_guard_declared_source_changed')
        pilot_raw = (pilot / 'native-gate/native/AxoneManagedPilot/span25_c25pf/probe0.csv').read_bytes()
        pilot_identity = read(pilot / 'native-gate/native/AxoneManagedPilot/span25_c25pf/probe0.json')['identity']
        reference = b''.join(pilot_raw.splitlines(keepends=True)[:3002])
        cost = {}
        reports = {}
        for folder, logging in (('probe_cost', False), ('calculate_logging_cost', True)):
            root = gate / 'native-gate/native/AxoneManagedPilot' / folder
            require({p.name for p in root.iterdir()} == {'initial-identity.json', 'cost.json', *[f'run{i}.csv' for i in range(6)]},
                    'source_guard_cost_inventory_changed')
            report = read(root / 'cost.json')
            initial = read(root / 'initial-identity.json')
            for key in ('kind', 'schema_version', 'source', 'frequency_hz', 'root_order', 'paths'):
                require(initial[key] == pilot_identity[key], 'source_guard_initial_layout_or_source_changed')
            csvs = {f'run{i}': (root / f'run{i}.csv').read_bytes() for i in range(6)}
            cost[folder] = helper.check_payload(report, csvs, reference, logging_contrast=logging)
            reports[folder] = (report, csvs)
        controls = {}
        expectations = {
            'TypedSourceGuardAllowsNativeResetAndOnlyDefersTwoLiveValues': ('typed-source-reset.json', 'native_reset_and_deferred_values'),
            'TypedSourceGuardReadsExactSemanticAndPresentationParameters': ('typed-source-values.json', 'exact_values'),
            'TypedSourceGuardFreezesEvenDeferredValueBindingsAndPropertyMasks': ('typed-source-bindings.json', 'bindings_and_masks'),
            'TypedSourceGuardRejectsRemovedSourceWithoutReadingStaleProperties': ('typed-source-removed.json', 'removed_source')}
        for test, (filename, case) in expectations.items():
            expected = {'kind': 'axone_typed_source_guard_control', 'case': case, 'source_calculated': False, 'valid': True}
            if case == 'exact_values':
                expected['rejected'] = ['amplitude_one_ulp', 'unused_interval_one_ulp', 'pattern_mode', 'calculation_limit',
                                        'diagnostic_limit', 'diagnostic_mask', 'coordinate', 'nonfinite_amplitude']
            actual = read(gate / 'native-gate/native/AxoneNativeProbe' / test / filename)
            check_control(actual, expected)
            controls[test] = actual
        for suite, test in (('probe', 'ProbeRejectsOneUlpSourceMutationAndUnexpectedDeferredValues'),
                            ('readout', 'ReadoutRejectsOneUlpSourceMutationAndUnexpectedDeferredValues')):
            for case in ('one_ulp_source', 'wrong_frequency', 'wrong_delay'):
                actual = read(gate / 'native-gate/native/AxoneNativeProbe' / test / (case + '.json'))
                require(actual['capture_complete'] is False and actual['reasons'], 'source_guard_consumer_missed_mutation')
                controls[suite + ':' + case] = {'capture_complete': False, 'reasons': actual['reasons']}
        frozen = {}
        frozen_raw = None
        frozen_reference = None
        for method in ('classic', 'branch'):
            relative = Path('native-gate/native-composite/package6-recognition') / method / 'whole-target-trial.json'
            raw, prior = (gate / relative).read_bytes(), (dendrite / relative).read_bytes()
            frozen[method] = check_frozen(raw, prior)
            frozen_raw, frozen_reference = raw, prior
            negative = read(gate / 'native-gate/native-composite/typed-source-guard' / method / 'one-ulp-source.json')
            require(negative['valid'] is False and negative['complete'] is False
                    and negative['reason'] == 'recognition_stimulus_control_changed', 'source_guard_recognition_missed_mutation')
        report, csvs = reports['probe_cost']
        resigned = copy.deepcopy(report)
        changed_csvs = dict(csvs)
        lines = changed_csvs['run0'].splitlines(keepends=True)
        cells = lines[1].decode().strip().split(',')
        cells[2] = '0.125'
        lines[1] = (','.join(cells) + '\n').encode()
        changed_csvs['run0'] = b''.join(lines)
        resigned['runs'][0]['csv_sha256'] = sha(changed_csvs['run0'])
        changed_frozen = json.loads(frozen_raw)
        changed_frozen['samples'][0]['stimulus_history'] = [123.]
        changed_control = copy.deepcopy(next(iter(controls.values())))
        original_control = copy.deepcopy(changed_control)
        changed_control['valid'] = False
        mutations = [
            reject_mutant('resigned_false_raw_sample', lambda: helper.check_payload(resigned, changed_csvs, reference)),
            reject_mutant('false_source_history', lambda: check_frozen(json.dumps(changed_frozen).encode(), frozen_reference)),
            reject_mutant('false_control_status', lambda: check_control(changed_control, original_control))]
        result.update(analysis_complete=True, native_cases=40, all_cost_windows=12,
                      cost_samples=12 * 3001, frozen_windows=frozen, controls=controls,
                      cost=cost, mutation_checks=mutations,
                      input_manifest_sha256=pointer['manifest']['sha256'],
                      pilot_manifest_sha256=pilot_pointer['manifest']['sha256'],
                      dendritic_manifest_sha256=dendritic_pointer['manifest']['sha256'],
                      speedup_claimed=False, training_performed=False)
    except Exception:
        result['failure'] = traceback.format_exc()
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
