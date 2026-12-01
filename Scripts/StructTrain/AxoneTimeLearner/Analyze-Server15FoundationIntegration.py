"""Join two independent audits of one real 143-case native execution."""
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
    require(hashlib.sha256(path.read_bytes()).hexdigest() == expected.lower(), 'foundation_dependency_changed')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def equal_rows(actual, reference):
    require(len(actual) == len(reference) == 20 and actual == reference,
            'foundation_passive_primary_or_measured_features_changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'source-analysis-pointer', 'passive-analysis-pointer',
                 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    adapter = load(args.archive_adapter, args.archive_adapter_sha256, 'foundation_archive')
    helper = load(args.gate_helper, args.gate_helper_sha256, 'foundation_native')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(), 'fresh_foundation_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_foundation_integration_analysis', 'schema_version': 1,
              'analysis_complete': False, 'model_executed': False, 'scientific_verdict': None,
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        gate, envelope, pointer = helper.native_gate(data, args.gate_pointer, 143, adapter, args)
        runtime = read(gate/'runtime.json'); source = Path(runtime['windows_source_root']).resolve(strict=True)
        scope_path = Path(__file__).with_name('foundation_contract.py')
        scopes = load(scope_path, hashlib.sha256(scope_path.read_bytes()).hexdigest(), 'foundation_scopes')
        for role in ('source_binding', 'passive_transfer'):
            scopes.scope_contract(envelope, role, source)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source) == runtime['source_closure'], 'foundation_sdk_changed')

        def analysis(path, kind):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id,
                verify_pointer=path, maximum_bytes=4*1024**3, maximum_files=20000))
            document = read(path)
            require(document['status']['role'] == 'analysis' and document['status']['analysis_complete'] is True,
                    'foundation_input_analysis_failed')
            value = read(data/document['attempt_relative']/'result.json')
            require(value['kind'] == kind and value['analysis_complete'] is True, 'foundation_input_analysis_kind')
            return value, document

        source_audit, source_pointer = analysis(args.source_analysis_pointer, 'axone_source_binding_integration_analysis')
        passive_audit, passive_pointer = analysis(args.passive_analysis_pointer, 'passive_dendritic_transfer_analysis')
        for role, value, count in (('source_binding', source_audit, 107), ('passive_transfer', passive_audit, 36)):
            require(value['input_manifest_sha256'] == pointer['manifest']['sha256']
                    and value['native_cases'] == 143 and value['audited_scope_cases'] == count
                    and value['input_protocol_id'] == envelope['protocol_id']
                    and value['scope_protocol_id'] == envelope['protocol_id']+'/'+role,
                    'foundation_scope_analysis_not_bound_to_whole_gate')
        reference_id = envelope['passive_reference_analysis_id']
        reference, reference_pointer = analysis(data/'Seals'/reference_id/'pointer.archive.json', 'passive_dendritic_transfer_analysis')
        require(reference_pointer['manifest']['sha256'] == envelope['passive_reference_analysis_manifest_sha256'],
                'foundation_wrong_passive_reference')
        equal_rows(passive_audit['rows'], reference['rows'])
        require(passive_audit['all_actual_samples_checked'] == reference['all_actual_samples_checked'] == 600020,
                'foundation_passive_sample_count_changed')
        mutants = []
        for name in ('missing_condition', 'changed_measured_delay', 'changed_primary_hash'):
            altered = copy.deepcopy(passive_audit['rows'])
            if name == 'missing_condition':
                altered.pop()
            elif name == 'changed_measured_delay':
                altered[0]['measured_extra_peak_delay_s'] = 1.
            else:
                altered[0]['primary_csv_sha256'] = '0'*64
            try:
                equal_rows(altered, reference['rows'])
            except RuntimeError as error:
                mutants.append({'name': name, 'rejected': True, 'reason': str(error)})
            else:
                raise RuntimeError('foundation_false_equality_accepted')
        require(source_closure(source) == runtime['source_closure'], 'foundation_analysis_changed_sdk')
        result.update(analysis_complete=True, native_cases=143, audited_scope_cases={'source_binding': 107, 'passive_transfer': 36},
            input_protocol_id=envelope['protocol_id'], input_manifest_sha256=pointer['manifest']['sha256'],
            source_analysis_manifest_sha256=source_pointer['manifest']['sha256'],
            passive_analysis_manifest_sha256=passive_pointer['manifest']['sha256'],
            passive_reference_analysis_manifest_sha256=reference_pointer['manifest']['sha256'],
            passive_conditions_equal=20, passive_samples_checked=600020, measured_features_and_csv_sha256_equal=True,
            mutation_controls=mutants, subset_native_xml_created=False, new_figures_required=False,
            source_legacy_payload_files=len(source_audit['unchanged_legacy_payloads']),
            speedup_claimed=False, P3_paired_training_complete=False, P8_complete=False)
    except Exception:
        result['failure'] = traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
