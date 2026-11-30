"""Audit joint source/binding identity checks against immutable physical baselines."""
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


def compare_legacy_payloads(gate, baseline, expected_files):
    expected = sorted(p for p in (baseline/'native-gate/native').rglob('*') if p.is_file())
    require(len(expected) == expected_files == 150, 'joint_legacy_payload_inventory')
    matches, actual = {}, {}
    for path in expected:
        relative = path.relative_to(baseline).as_posix()
        current = gate/relative
        require(current.is_file() and current.read_bytes() == path.read_bytes(), 'joint_legacy_payload_changed:' + relative)
        matches[relative] = {'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}
        actual[relative] = {'bytes': current.stat().st_size, 'sha256': sha(current.read_bytes())}
    check_legacy_inventory(actual, matches)
    return matches


def check_legacy_inventory(actual, expected):
    require(actual == expected, 'joint_legacy_payload_inventory_changed')


def corrected_recognition_reference(args,data,adapter,helper,native_pointer,dendrite,dendritic_pointer,digest_json):
    require(args.combined_foundation and args.recognition_reference_pointer and args.correction_protocol,
            'recognition_correction_requires_explicit_combined_scope')
    correction=read(args.correction_protocol)
    require(correction.get('kind')=='axone_foundation_recognition_reference_correction' and
            correction.get('schema_version')==1 and
            correction.get('protocol_id')=='P2-foundation-recognition-reference-correction-v2' and
            correction.get('corrected_auditor_sha256')==sha(Path(__file__).read_bytes()) and
            correction.get('foundation_native_manifest_sha256')==native_pointer['manifest']['sha256'] and
            correction.get('previous_reference_manifest_sha256')==dendritic_pointer['manifest']['sha256'] and
            correction.get('posthoc_protocol_correction') is True and
            correction.get('full_passive_reexecution_allowed') is False,
            'recognition_correction_declaration_changed')
    prior=correction['failed_original_source_analysis']
    require(prior['archive_relative']=='Seals/foundation-full-6d672d96-01-source-analysis-01/pointer.archive.json',
            'recognition_correction_wrong_original_failure')
    failed_path=data/prior['archive_relative']
    require(sha(failed_path.read_bytes())==prior['sha256'],'recognition_correction_original_failure_changed')
    adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=failed_path,
                                     maximum_bytes=4*1024**3,maximum_files=20000))
    failed=read(failed_path)
    require(failed['status']['role']=='analysis' and failed['status']['analysis_complete'] is False and
            failed['manifest']['sha256']==prior['manifest_sha256'],'recognition_correction_original_not_failed')
    missing=['native-gate/native-composite/package6-recognition/'+family+'/whole-target-trial.json'
             for family in ('classic','branch')]
    old_manifest=read(data/dendritic_pointer['manifest_relative'])
    require(correction['missing_previous_members']==missing and
            all(name not in old_manifest['files'] and not (dendrite/name).exists() for name in missing),
            'recognition_correction_missing_reference_not_demonstrated')
    declared=correction['replacement_reference']
    require(declared['archive_relative']=='Seals/historical-recognition-reference-full-9db86b41-01/pointer.archive.json' and
            args.recognition_reference_pointer.resolve(strict=True)==(data/declared['archive_relative']).resolve(strict=True) and
            sha(args.recognition_reference_pointer.read_bytes())==declared['sha256'],
            'recognition_correction_replacement_pointer_changed')
    reference,recipe,pointer=helper.native_gate(data,args.recognition_reference_pointer,2,adapter,args)
    require(pointer['manifest']['sha256']==declared['manifest_sha256'] and
            recipe['kind']=='axone_historical_recognition_reference_contract' and
            recipe['protocol_id']=='P2-historical-recognition-reference-v1' and
            recipe['expected_test_ids']==[
                'NativeCandidateWindowSource6Recognition.ClassicFrozenWholePatternKeepsSourceExactSeparate',
                'NativeCandidateWindowSource6Recognition.BranchFrozenWholePatternKeepsSourceExactSeparate'] and
            recipe['reference_source_commit']=='9db86b414e900878efb9d8de376d986e8d8aedd5' and
            recipe['reference_capture_producer_sha256']==correction['reference_capture_producer_sha256'],
            'recognition_correction_replacement_scope_changed')
    previous=read(dendrite/'result.json');new=read(reference/'result.json')
    previous_runtime=read(dendrite/'runtime.json');new_runtime=read(reference/'runtime.json')
    old_supervisor=Path(previous_runtime['windows_source_root'])/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'
    old_supervisor_sha=sha(old_supervisor.read_bytes());new_supervisor_sha=correction['reference_capture_producer_sha256']
    permitted={'path':'build_flags.axon_supervisor_sha256','previous_sha256':old_supervisor_sha,
               'replacement_sha256':new_supervisor_sha}
    new_identity=copy.deepcopy(new_runtime['runtime_identity']);old_identity=previous_runtime['runtime_identity']
    require(correction.get('permitted_runtime_identity_difference')==permitted and
            old_identity['build_flags']['axon_supervisor_sha256']==old_supervisor_sha and
            new_identity['build_flags']['axon_supervisor_sha256']==new_supervisor_sha and
            digest_json(old_identity)==previous['runtime_fingerprint']==previous_runtime['runtime_fingerprint'] and
            digest_json(new_identity)==new['runtime_fingerprint']==new_runtime['runtime_fingerprint'],
            'recognition_correction_supervisor_difference_not_exactly_declared')
    new_identity['build_flags']['axon_supervisor_sha256']=old_supervisor_sha
    require(new['source_commit']==previous['source_commit']=='9db86b414e900878efb9d8de376d986e8d8aedd5' and
            new_identity==old_identity and
            read(reference/'runtime-files-before.json')==read(dendrite/'runtime-files-before.json') and
            new_runtime['source_closure']==previous_runtime['source_closure'],
            'recognition_correction_previous_sdk_or_runtime_not_identical')
    return reference,{'declaration_sha256':sha(args.correction_protocol.read_bytes()),
                      'declaration':correction,'replacement_manifest_sha256':pointer['manifest']['sha256'],
                      'runtime_identity_only_declared_supervisor_changed':True,
                      'complete_runtime_file_inventory_equal':True,'source_closure_equal':True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'pilot-pointer', 'dendritic-pointer',
                 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--combined-foundation', action='store_true')
    parser.add_argument('--recognition-reference-pointer',type=Path)
    parser.add_argument('--correction-protocol',type=Path)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    adapter = module(args.archive_adapter, args.archive_adapter_sha256, 'source_guard_archive')
    helper = module(args.gate_helper, args.gate_helper_sha256, 'source_guard_cost')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_source_guard_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_source_binding_integration_analysis', 'schema_version': 1,
              'analysis_complete': False, 'scientific_verdict': None, 'model_executed': False,
              'producer_sha256': sha(Path(__file__).read_bytes())}
    try:
        native_count = 143 if args.combined_foundation else 107
        gate, contract, pointer = helper.native_gate(data, args.gate_pointer, native_count, adapter, args)
        input_protocol_id = contract['protocol_id']
        runtime = read(gate / 'runtime.json')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        if args.combined_foundation:
            scope_path = source/'Scripts/StructTrain/AxoneTimeLearner/foundation_contract.py'
            scopes = module(scope_path, sha(scope_path.read_bytes()), 'foundation_source_scope')
            contract = scopes.scope_contract(contract, 'source_binding', source)
        pilot, _, pilot_pointer = helper.native_gate(data, args.pilot_pointer, 6, adapter, args)
        dendrite, dendritic_contract, dendritic_pointer = helper.native_gate(data, args.dendritic_pointer, 36, adapter, args)
        require(contract['kind'] == 'axone_source_binding_integration_contract'
                and contract['protocol_id'] == ('P2-P8-foundation-integration-v2/source_binding'
                    if args.combined_foundation else 'P2-P8-source-binding-integration-v7')
                and contract['guard_skipping'] is False and contract['actual_value_checks_every_sample'] is True
                and contract['deferred_values'] == ['Frequency', 'Delay'], 'source_guard_contract_changed')
        require(pilot_pointer['attempt_relative'] == 'NativeChecks/managed-m4-pilot-full-ec479435-01'
                and dendritic_pointer['attempt_relative'] == 'NativeChecks/passive-transfer-full-9db86b41-01'
                and dendritic_contract['kind'] == 'passive_dendritic_transfer_contract'
                and dendritic_contract['protocol_id'] == 'P3-passive-transfer-v5', 'source_guard_baseline_changed')
        recognition_reference=dendrite;correction=None
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,digest_json
        if args.recognition_reference_pointer is not None or args.correction_protocol is not None:
            recognition_reference,correction=corrected_recognition_reference(
                args,data,adapter,helper,pointer,dendrite,dendritic_pointer,digest_json)
        require(source_closure(source) == runtime['source_closure'], 'source_guard_sdk_changed')
        for record in contract['source_records']:
            path = (source/record['workspace_path']).resolve(strict=True)
            require(path.is_relative_to(source), 'joint_source_outside_sdk')
            raw = path.read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and sha(raw) == record['canonical_lf_sha256'], 'joint_declared_source_changed')
        regression = contract['regression']
        baseline_pointer_path = data/'Seals'/regression['baseline_native_id']/'pointer.archive.json'
        baseline, baseline_contract, baseline_pointer = helper.native_gate(data, baseline_pointer_path, 53, adapter, args)
        require(baseline_pointer['manifest']['sha256'] == regression['baseline_native_manifest_sha256'] and
                set(baseline_contract['expected_test_ids']).issubset(contract['expected_test_ids']), 'joint_wrong_legacy_group')
        baseline_analysis_pointer_path = data/'Seals'/regression['baseline_analysis_id']/'pointer.archive.json'
        adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id,
            verify_pointer=baseline_analysis_pointer_path, maximum_bytes=4*1024**3, maximum_files=20000))
        baseline_analysis_pointer = read(baseline_analysis_pointer_path)
        require(baseline_analysis_pointer['status']['role'] == 'analysis' and baseline_analysis_pointer['status']['analysis_complete'] is True,
                'joint_legacy_analysis_not_complete')
        baseline_analysis = read(data/baseline_analysis_pointer['attempt_relative']/'result.json')
        require(baseline_analysis['kind'] == 'axone_local_training_analysis' and baseline_analysis['analysis_complete'] is True and
                baseline_analysis['input_manifest_sha256'] == baseline_pointer['manifest']['sha256'], 'joint_legacy_analysis_lineage')
        legacy_payloads = compare_legacy_payloads(gate, baseline, regression['primary_native_artifact_files'])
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
        for test, filename, expected in (
            ('TypedSourceGuardDistinguishesUnInitFromNativeReset', 'typed-source-uninit.json',
             {'case': 'uninit_identity', 'same_model_readback': True, 'native_reset_preserved': True,
              'old_guard_rejected': True, 'fresh_capture_accepted': True}),
            ('TypedSourceGuardRejectsSourceAndDriverOwnerRoundTrips', 'typed-source-owners.json',
             {'case': 'owner_round_trips', 'same_model_readback': True, 'source_round_trip_rejected': True,
              'driver_round_trip_rejected': True, 'fresh_capture_accepted': True}),
            ('TypedSourceGuardRejectsActualStorageReuseAtTheSameAddress', 'typed-source-pool.json',
             {'case': 'native_storage_same_address', 'same_address': True, 'owner_lifecycle_current': True,
              'same_model_readback': True, 'old_guard_rejected': True, 'fresh_capture_accepted': True})):
            expected.update(kind='axone_typed_source_binding_control', source_calculated=False)
            actual = read(gate/'native-gate/native/AxoneNativeProbe'/test/filename)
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
            raw, prior = (gate / relative).read_bytes(), (recognition_reference / relative).read_bytes()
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
        for mutation in ('missing_legacy_file', 'changed_legacy_bytes', 'changed_legacy_hash'):
            altered = copy.deepcopy(legacy_payloads)
            first = next(iter(altered))
            if mutation == 'missing_legacy_file':
                del altered[first]
            elif mutation == 'changed_legacy_bytes':
                altered[first]['bytes'] += 1
            else:
                altered[first]['sha256'] = '0'*64
            mutations.append(reject_mutant(mutation, lambda: check_legacy_inventory(altered, legacy_payloads)))
        require(source_closure(source) == runtime['source_closure'], 'joint_analysis_changed_sdk')
        result.update(analysis_complete=True, native_cases=native_count, audited_scope_cases=107,
                      input_protocol_id=input_protocol_id, scope_protocol_id=contract['protocol_id'], all_cost_windows=12,
                      cost_samples=12 * 3001, frozen_windows=frozen, controls=controls,
                      cost=cost, mutation_checks=mutations,
                      input_manifest_sha256=pointer['manifest']['sha256'],
                      pilot_manifest_sha256=pilot_pointer['manifest']['sha256'],
                      dendritic_manifest_sha256=dendritic_pointer['manifest']['sha256'],
                      legacy_native_manifest_sha256=baseline_pointer['manifest']['sha256'],
                      legacy_analysis_manifest_sha256=baseline_analysis_pointer['manifest']['sha256'],
                      unchanged_legacy_payloads=legacy_payloads, P8_complete=False,
                      recognition_reference_correction=correction,
                      speedup_claimed=False, training_performed=False)
    except Exception:
        result['failure'] = traceback.format_exc()
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
