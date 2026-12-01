"""Independently replay native declared-window DATA and legacy source captures."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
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


def load(path, expected, name):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == expected.lower(), 'policy_analysis_dependency_changed')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'baseline-pointer', 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    adapter = load(args.archive_adapter, args.archive_adapter_sha256, 'policy_archive')
    helper = load(args.gate_helper, args.gate_helper_sha256, 'policy_gate')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(), 'fresh_policy_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_dendritic_policy_analysis', 'schema_version': 1, 'analysis_complete': False,
        'model_executed': False, 'scientific_verdict': None,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        gate, contract, pointer = helper.native_gate(data, args.gate_pointer, 223, adapter, args)
        baseline, _, baseline_pointer = helper.native_gate(data, args.baseline_pointer, 143, adapter, args)
        require(contract['kind'] == 'axone_dendritic_policy_contract'
                and contract['protocol_id'] == 'P3-P4-dendritic-policy-v1', 'policy_contract_changed')
        require(baseline_pointer['attempt_relative'] == 'NativeChecks/foundation-full-6d672d96-01', 'wrong_policy_baseline')
        runtime = read(gate/'runtime.json'); source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.candidate_window_archive_evidence import audit_candidate_window_archive
        from Scripts.StructTrain.TimeLearner.composite_primary import filesystem_primary_resolver, primary_path
        require(source_closure(source) == runtime['source_closure'], 'policy_sdk_changed')
        for record in contract['source_records']:
            raw = (source/record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes']
                    and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'], 'policy_source_record_changed')
        checked = []
        first = None
        for branch in (False, True):
            for frequency in (2000, 20000):
                for normalization, suffix in (('N0', 'ns'), ('N1', 'rs')):
                    name = ('branch' if branch else 'classic')+'_'+str(frequency)+'_'+suffix
                    folder = gate/'native-gate/native/DendriticPolicyFoundation'/name
                    study = read(folder/'study.json'); records = study['artifacts']
                    require(len(records) == len({r['path'] for r in records}), 'policy_duplicate_artifact')
                    expected = {'study.json'}
                    for record in records:
                        name = primary_path(record['path']); expected.add(name)
                        path = folder/name; raw = path.read_bytes()
                        require(path.resolve(strict=True).is_relative_to(folder.resolve())
                            and len(raw) == record['bytes'] and hashlib.sha256(raw).hexdigest() == record['sha256'],
                            'policy_native_artifact_changed')
                    require({p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()} == expected,
                            'policy_case_file_inventory_changed')
                    config, plan = read(folder/'configuration.json'), read(folder/'runtime-plan.json')
                    require(study['kind'] == 'axone_dendritic_policy_native_admission' and study['complete'] is True
                            and study['branch'] is branch and study['frequency_hz'] == frequency and study['M'] == 4
                            and study['normalization'] == normalization and study['finished_within_tick_bound'] is True
                            and study['reference_inputs'] == 4 and study['model_parameters_unchanged'] is True
                            and study['classification_evaluated'] is False, 'policy_native_admission_scope')
                    require(config['schema_version'] == 7 and config['model']['branch'] is branch
                            and config['model']['frequency_hz'] == frequency and config['model']['normalization'] == normalization
                            and [p['attachment'] for p in config['model']['inputs']] == [4, 3, 2, 1]
                            and config['model']['initial_isi'] == [.01, .08, .08, .08], 'policy_native_model_declaration')
                    policy = config['composite_measurement']['candidate_window_policy']
                    require(policy['schema_version'] == 2 and policy['policy_id'] == 'declared-native-envelope-window-v2',
                            'policy_native_wrong_window_version')
                    require(study['logger_present'] is True
                            and study['logger_mask_during_calculation'] == (study['logger_mask_before'] & ~4)
                            and study['logger_mask_after_calculation'] == study['logger_mask_before'],
                            'policy_logger_mask_changed')
                    archive = read(folder/'composite-measurements/index.json')
                    resolver = filesystem_primary_resolver(folder)
                    audit = audit_candidate_window_archive(archive, config, runtime_plan=plan, external_resolver=resolver)
                    counters = archive['counters']['attempt']
                    require(audit['reference_set_recomputed'] is True and audit['archive_counters_recomputed'] is True
                            and 0 < counters['native_probes'] == study['native_presentations'] == study['prepared_presentations'] <= 48
                            and counters['sampled_frames'] == study['raw_samples'] == study['recorded_samples']
                            and 0 < study['model_ticks'] <= 60*frequency and study['model_epoch'] == 0,
                            'policy_native_counters_or_epoch')
                    require(read(folder/'before.json')['valid'] is True and read(folder/'after.json')['valid'] is True,
                            'policy_invalid_native_graph')
                    checked.append({'branch': branch, 'frequency_hz': frequency, 'normalization': normalization,
                        'presentations': counters['native_probes'], 'samples': counters['sampled_frames'],
                        'outcome': study['state'], 'reason': study['reason'], 'independent_archive_replay': audit})
                    if first is None:
                        first = archive, config, plan, resolver

        def inventory(root):
            require(root.is_dir(), 'policy_legacy_source_directory_missing')
            return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size,
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(root.rglob('*')) if p.is_file()}

        prior = inventory(baseline/'native-gate/native-composite')
        actual = inventory(gate/'native-gate/native-composite')
        require(prior and actual == prior, 'policy_changed_legacy_source_or_recognition_payload')
        mutations = []
        for name in ('false_window_factor', 'missing_raw_primary', 'false_source_profile'):
            archive, config, plan, resolver = first
            altered = copy.deepcopy(config)
            if name == 'false_window_factor':
                altered['composite_measurement']['candidate_window_policy']['inputs'][0]['base_left_guard_frames'] = 1
            elif name == 'false_source_profile':
                altered['stimulus_profile']['amplitude'] = .5
            else:
                resolver = lambda path: b''
            try:
                audit_candidate_window_archive(archive, altered, runtime_plan=plan, external_resolver=resolver)
            except (RuntimeError, ValueError) as error:
                mutations.append({'name': name, 'rejected': True, 'reason': str(error)})
            else:
                raise RuntimeError('policy_false_primary_or_declaration_accepted')
        require(source_closure(source) == runtime['source_closure'], 'policy_analysis_changed_sdk')
        result.update(analysis_complete=True, native_cases=223, native_admission_models=8, cases=checked,
            legacy_payload_files=len(prior), legacy_payloads=prior, mutation_controls=mutations,
            input_manifest_sha256=pointer['manifest']['sha256'], baseline_manifest_sha256=baseline_pointer['manifest']['sha256'],
            native_process_evidence=pointer['status']['process_evidence'], main_matrix_training_performed=False,
            classification_evaluated=False, speedup_claimed=False)
    except Exception:
        result['failure'] = traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'models': len(result.get('cases', []))}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
