"""Read all eleven closed cold-construction observations; never run a model."""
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


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def check_cold(value, method):
    if method == 'managed':
        need(value == {}, 'managed_must_not_add_feedback')
        return
    roots = (['Teacher'] if method == 'physical_teacher' else []) + ['Feedback'+str(i) for i in range(1, 5)]
    need(value == {'root_was_already_initialized': True, 'new_feedback_roots': roots,
                  'new_roots_initialized_explicitly': True, 'feedforward_identities_preserved': True,
                  'feedforward_physics_preserved': True}, 'late_feedback_contract_not_verified')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'gate-helper', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        p.add_argument('--'+name, required=True)
    p.add_argument('--all-spans', action='store_true')
    a = p.parse_args(); sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    for path, expected in ((a.archive_adapter, a.archive_adapter_sha256), (a.gate_helper, a.gate_helper_sha256)):
        need(hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'analysis_dependency_changed')
    adapter, helper = load(a.archive_adapter, 'cold_adapter'), load(a.gate_helper, 'cold_gate')
    data, _, _ = adapter.root_identity(a.data_root, a.archive_id)
    out = a.output.resolve(); need(out.is_relative_to(data/'Experiments') and not out.exists(), 'fresh_output_required')
    out.mkdir(parents=True)
    count = 50 if a.all_spans else 11
    result = {'kind': 'axone_all_spans_local_m4_initialization_analysis' if a.all_spans else 'axone_local_m4_initialization_analysis', 'schema_version': 1,
              'analysis_complete': False, 'model_executed': False, 'training_performed': False,
              'classification_evaluated': False, 'scientific_verdict': None,
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        gate, protocol, pointer = helper.native_gate(data, a.gate_pointer, count, adapter, a)
        need(protocol['kind'] == ('axone_all_spans_local_m4_initialization_contract' if a.all_spans else 'axone_local_m4_initialization_contract') and
             protocol['protocol_id'] in (('P5-all-spans-local-m4-initialization-v1',) if a.all_spans else
                 ('P5-local-m4-initialization-v1', 'P5-local-m4-initialization-v2', 'P5-local-m4-initialization-v3', 'P5-local-m4-initialization-v4')) and
             protocol['model_calculate_called_by_tests'] is False, 'cold_protocol_required')
        runtime = read(gate/'runtime.json'); source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        need(source_closure(source) == runtime['source_closure'], 'frozen_sdk_changed')
        for record in protocol['source_records']:
            raw = (source/record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            need(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() ==
                 record['canonical_lf_sha256'], 'declared_source_changed')
        codec = load(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py', 'cold_codec')
        root = gate/('native-gate/native/AxoneAllSpansLocalM4Initialization' if a.all_spans else 'native-gate/native/AxoneLocalM4Initialization')
        ids = {s.rsplit('/', 1)[1] for s in protocol['expected_test_ids']}
        need({p.name for p in root.iterdir()} == ids, 'cold_case_inventory_changed')
        rows = []
        for case_id in sorted(ids):
            folder = root/case_id; study = read(folder/'study.json')
            need(study['kind'] == 'axone_local_m4_initialization_observation' and study['id'] == case_id and
                 study['complete'] is True and study['training_performed'] is False and
                 study['model_calculate_calls'] == study['physical_samples_observed'] == 0 and
                 study['time_before_s'] == study['time_after_s'] == 0, 'cold_calculated_or_incomplete')
            records = study['artifacts']; by_name = {r['path']: r for r in records}
            expected = {'condition.json', 'initial-model.json.zlib', 'cold-initialization.json.zlib', 'initial-feedforward.json.zlib'}
            need(len(by_name) == len(records) == 4 and set(by_name) == expected and
                 {p.name for p in folder.iterdir()} == expected | {'study.json'}, 'cold_primary_inventory_changed')
            raw = {name: codec.payload(folder, record) for name, record in by_name.items()}
            config_path = source/('Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/'+
                ('all-spans-local-m4-runtime-v1/' if a.all_spans else 'local-m4-v1/')+case_id+'.json')
            need(raw['condition.json'] == config_path.read_bytes(), 'cold_executed_config_changed')
            config = json.loads(raw['condition.json']); identity = json.loads(raw['initial-model.json.zlib'])
            if a.all_spans:
                need(config['span_ms'] in (25, 50, 100, 200, 480) and study['span_ms'] == config['span_ms'] and
                     case_id.startswith('span'+str(config['span_ms'])+'_') and config['runtime_execution_allowed'] is True,
                     'all_span_cold_condition_scope_changed')
            need(identity['valid'] is True and not identity['diagnostics'] and
                 canonical_model_sha256(identity['model']) == identity['sha256'], 'cold_full_model_invalid')
            cold = json.loads(raw['cold-initialization.json.zlib']); check_cold(cold, config['method'])
            physical = json.loads(raw['initial-feedforward.json.zlib'])
            need(physical['frequency_hz'] == 20000 and len(physical['paths']) == 4 and
                 len({p['id'] for p in physical['paths']}) == 4, 'cold_feedforward_layout_changed')
            rows.append({'id': case_id, 'method': config['method'], 'span_ms': config.get('span_ms', 25), 'full_model_sha256': identity['sha256'],
                         'tree_sha256': physical['tree_sha256'], 'receiver_sha256': physical['receiver_sha256'],
                         'new_roots': cold.get('new_feedback_roots', []), 'physical_samples_observed': 0})
        methods = {method: sum(r['method'] == method for r in rows)
                   for method in ('managed', 'physical_teacher', 'receiver_activity')}
        need(methods == ({'managed': 10, 'physical_teacher': 20, 'receiver_activity': 20} if a.all_spans else
                        {'managed': 2, 'physical_teacher': 5, 'receiver_activity': 4}), 'cold_method_coverage_changed')
        coverage = {span: sum(row['span_ms'] == span for row in rows) for span in (25, 50, 100, 200, 480)}
        if a.all_spans:
            need(set(coverage.values()) == {10}, 'cold_all_five_durations_required')
        mutations = []
        value = {'root_was_already_initialized': True, 'new_feedback_roots': ['Teacher']+['Feedback'+str(i) for i in range(1, 5)],
                 'new_roots_initialized_explicitly': True, 'feedforward_identities_preserved': True, 'feedforward_physics_preserved': True}
        check_cold(value, 'physical_teacher')
        for label in ('feedforward_identities_preserved', 'feedforward_physics_preserved', 'new_roots_initialized_explicitly'):
            bad = copy.deepcopy(value); bad[label] = False
            try:
                check_cold(bad, 'physical_teacher')
            except RuntimeError:
                mutations.append(label)
            else:
                raise RuntimeError('cold_negative_observation_was_accepted')
        result.update(analysis_complete=True, native_cases=count, methods=methods, conditions=rows, construction_coverage=coverage,
                      mutation_checks=mutations, native_pointer_sha256=hashlib.sha256(a.gate_pointer.read_bytes()).hexdigest(),
                      native_manifest_sha256=pointer['manifest']['sha256'],
                      native_pointer_archive_relative=a.gate_pointer.relative_to(data).as_posix(),
                      windows_source_root=str(source), source_closure=runtime['source_closure'],
                      duration_coverage_result=False, scope='Cold construction only; no training or classification result.')
    except Exception as error:
        result.update(error=str(error), traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('conditions', 'traceback')}, ensure_ascii=False))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
