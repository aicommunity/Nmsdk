"""Check the closed binding gate and byte equality of all accepted physical payloads."""
from __future__ import annotations
import argparse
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(folder.rglob('*')) if p.is_file()}


def same_payloads(actual, expected):
    require(actual == expected, 'accepted_native_payloads_changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    require(sha(args.archive_adapter) == args.archive_adapter_sha256, 'archive_adapter_changed')
    spec = importlib.util.spec_from_file_location('binding_archive', args.archive_adapter)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(), 'fresh_binding_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_binding_identity_analysis', 'schema_version': 1, 'analysis_complete': False,
        'model_executed': False, 'scientific_verdict': None, 'P8_complete': False,
        'producer_sha256': sha(Path(__file__))}
    try:
        def verified(pointer_path, role):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id,
                verify_pointer=pointer_path, maximum_bytes=4*1024**3, maximum_files=20000))
            pointer = read(pointer_path)
            require(pointer['status']['role'] == role, 'binding_input_role')
            if role == 'native':
                require(pointer['status']['process_closure'] == 'bound_windows_job_closed' and
                    pointer['status']['validity'] == 'valid' and pointer['status']['native_checks_passed'] is True and
                    pointer['status']['process_evidence']['runtime_provenance'] == 'loaded_files_captured' and
                    pointer['status']['process_evidence']['cooperative_capture'] == 'completed', 'binding_native_not_closed')
            else:
                require(pointer['status']['analysis_complete'] is True, 'binding_baseline_not_audited')
            attempt = (data/pointer['attempt_relative']).resolve(strict=True)
            require(attempt.is_relative_to(data), 'binding_input_outside_archive')
            return pointer, attempt
        pointer, gate = verified(args.gate_pointer, 'native')
        contract, verdict, runtime = (read(gate/name) for name in ('source-protocol.json', 'result.json', 'runtime.json'))
        require(contract['kind'] == 'axone_binding_identity_contract' and contract['protocol_id'] == 'P8-binding-identity-v1' and
            verdict['expected_cases'] == len(contract['expected_test_ids']) == 74 and verdict['native_checks_passed'] is True,
            'binding_full_inventory')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source) == runtime['source_closure'], 'binding_sdk_changed')
        for record in contract['source_records']:
            path = (source/record['workspace_path']).resolve(strict=True)
            require(path.is_relative_to(source), 'binding_source_outside_sdk')
            raw = path.read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'],
                'binding_declared_source_changed')
        regression = contract['regression']
        baseline_pointer, baseline = verified(data/'Seals'/regression['baseline_native_id']/'pointer.archive.json', 'native')
        require(baseline_pointer['manifest']['sha256'] == regression['baseline_native_manifest_sha256'], 'binding_wrong_baseline')
        baseline_analysis_pointer, baseline_analysis = verified(data/'Seals'/regression['baseline_analysis_id']/'pointer.archive.json', 'analysis')
        old_analysis = read(baseline_analysis/'result.json')
        require(old_analysis['kind'] == 'axone_local_training_analysis' and old_analysis['input_manifest_sha256'] ==
            baseline_pointer['manifest']['sha256'] and old_analysis['analysis_complete'] is True, 'binding_baseline_analysis_lineage')
        old_contract = read(baseline/'source-protocol.json')
        require(len(old_contract['expected_test_ids']) == 53 and set(old_contract['expected_test_ids']).issubset(contract['expected_test_ids']),
            'binding_legacy_cases_missing')
        expected, actual = inventory(baseline/'native-gate/native'), inventory(gate/'native-gate/native')
        require(len(expected) == regression['primary_native_artifact_files'] == 150, 'binding_baseline_payload_inventory')
        same_payloads(actual, expected)
        mutants = []
        for mutation in ('missing_file', 'changed_bytes', 'changed_hash'):
            altered = {name: dict(record) for name, record in actual.items()}
            first = next(iter(altered))
            if mutation == 'missing_file':
                del altered[first]
            elif mutation == 'changed_bytes':
                altered[first]['bytes'] += 1
            else:
                altered[first]['sha256'] = '0'*64
            try:
                same_payloads(altered, expected)
            except RuntimeError:
                mutants.append(mutation)
            else:
                raise RuntimeError('binding_mutant_was_accepted')
        require(source_closure(source) == runtime['source_closure'], 'binding_analysis_changed_sdk')
        result.update(analysis_complete=True, input_manifest_sha256=pointer['manifest']['sha256'],
            baseline_native_manifest_sha256=baseline_pointer['manifest']['sha256'],
            baseline_analysis_manifest_sha256=baseline_analysis_pointer['manifest']['sha256'],
            native_cases=74, unchanged_native_payloads=actual, rejected_mutants=mutants,
            scope='74 native assertions and byte equality of all 150 prior physical payloads, including local and managed learning and receiver-bank edits. No new P5, main matrix or multi-recipient P8 acceptance.')
    except BaseException as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    with (output/'result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'error': result.get('error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
