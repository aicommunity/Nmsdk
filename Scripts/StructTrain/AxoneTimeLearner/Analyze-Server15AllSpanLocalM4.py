"""Join all five real, independently audited P5 batches; never replay a model."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
import traceback


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'archive-adapter', 'cold-pointer', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256'):
        p.add_argument('--'+name, required=True)
    p.add_argument('--training-pointers', type=Path, nargs=5, required=True)
    a = p.parse_args(); sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and digest(a.archive_adapter) == a.archive_adapter_sha256,
         'all_spans_summary_server_and_adapter')
    spec = importlib.util.spec_from_file_location('all_spans_summary_adapter', a.archive_adapter)
    adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(adapter)
    data, _, _ = adapter.root_identity(a.data_root, a.archive_id)
    out = a.output.resolve(); need(out.is_relative_to(data/'Experiments') and not out.exists(), 'fresh_summary_required')
    out.mkdir(parents=True)
    result = {'kind': 'axone_all_spans_local_m4_training_summary', 'schema_version': 1, 'analysis_complete': False,
              'model_executed': False, 'classification_evaluated': False, 'scientific_verdict': None,
              'producer_sha256': digest(Path(__file__))}
    try:
        def verified(path, role):
            adapter.verify(argparse.Namespace(data_root=data, archive_id=a.archive_id, verify_pointer=path,
                maximum_bytes=8*1024**3, maximum_files=20000))
            pointer = read(path)
            need(pointer['status']['role'] == role, 'summary_parent_role_changed')
            if role == 'analysis':
                need(pointer['status']['analysis_complete'] is True, 'summary_parent_analysis_not_accepted')
            return pointer, data/pointer['attempt_relative']

        _, cold_folder = verified(a.cold_pointer, 'analysis'); cold = read(cold_folder/'result.json')
        need(cold['kind'] == 'axone_all_spans_local_m4_initialization_analysis' and cold['analysis_complete'] is True and
             cold['native_cases'] == 50 and cold['construction_coverage'] == {str(s): 10 for s in (25, 50, 100, 200, 480)},
             'summary_complete_cold_fifty_required')
        source = Path(cold['windows_source_root']).resolve(strict=True); sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        need(source_closure(source) == cold['source_closure'], 'summary_frozen_sdk_changed')
        manifest = read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/all-spans-local-m4-runtime-v1/conditions.json')
        configurations = {read(source/name)['id']: read(source/name) for name in manifest['condition_paths']}
        need(len(configurations) == len(manifest['condition_paths']) == 50, 'summary_configuration_inventory_changed')
        rows = []; parents = []; spans = set(); native_digests = set()
        for path in a.training_pointers:
            _, folder = verified(path, 'analysis'); report = read(folder/'result.json'); span = report['span_ms']
            need(span in (25, 50, 100, 200, 480) and span not in spans and
                 report['kind'] == 'axone_all_spans_local_m4_training_analysis' and report['analysis_complete'] is True and
                 report['native_cases'] == 11 and report['calibration_and_test_executed'] is False and
                 report['cold_analysis_pointer_sha256'] == digest(a.cold_pointer) and
                 report['source_closure'] == cold['source_closure'] and report['windows_source_root'] == str(source),
                 'summary_span_scope_or_parent_changed')
            spans.add(span)
            native_path = data/report['native_pointer_archive_relative']
            need(native_path.is_relative_to(data/'Seals') and digest(native_path) == report['native_pointer_sha256'],
                 'summary_native_pointer_changed')
            native_pointer, native = verified(native_path, 'native'); status = native_pointer['status']
            need(status['native_checks_passed'] is True and status['complete'] is True and status['validity'] == 'valid' and
                 status['process_closure'] == 'bound_windows_job_closed' and
                 status['process_evidence']['runtime_provenance'] == 'loaded_files_captured' and
                 status['process_evidence']['cooperative_capture'] == 'completed' and
                 native_pointer['manifest']['sha256'] == report['native_manifest_sha256'], 'summary_native_not_closed_captured_pass')
            native_protocol = read(native/'source-protocol.json')
            need(native_protocol['protocol_id'] == f'P5-all-spans-local-m4-training-span{span}-v1' and
                 read(native/'result.json')['expected_cases'] == 11, 'summary_wrong_native_duration')
            need(report['native_manifest_sha256'] not in native_digests, 'summary_duplicate_native_parent')
            native_digests.add(report['native_manifest_sha256'])
            conditions = report['conditions']
            expected = {key for key, value in configurations.items() if value['span_ms'] == span}
            need(len(conditions) == 10 and {row['id'] for row in conditions} == expected and
                 report['actual_training_windows'] == sum(row['presentations'] for row in conditions),
                 'summary_missing_or_duplicate_scientific_condition')
            for row in conditions:
                case = configurations[row['id']]
                need(row['span_ms'] == span and row['method'] == case['method'] and
                     row['plasticity_enabled'] is case['plasticity_enabled'] and row['initial_ticks'] == case['initial_delay_ticks'],
                     'summary_condition_factor_changed')
                rows.append({k: v for k, v in row.items() if k != 'details'})
            parents.append({'span_ms': span, 'analysis_pointer': path.relative_to(data).as_posix(),
                'analysis_pointer_sha256': digest(path), 'native_pointer': native_path.relative_to(data).as_posix(),
                'native_manifest_sha256': report['native_manifest_sha256']})
        need(len(rows) == len({r['id'] for r in rows}) == 50 and {r['id'] for r in rows} == set(configurations),
             'summary_all_fifty_conditions_required')
        by_span = {str(span): {'conditions': 10, 'exact': sum(row['exact'] for row in rows if row['span_ms'] == span),
            'states': dict(Counter(row['state'] for row in rows if row['span_ms'] == span)),
            'actual_training_windows': sum(row['presentations'] for row in rows if row['span_ms'] == span)}
            for span in sorted(spans)}
        result.update(analysis_complete=True, scientific_conditions=50, native_cases=55, builder_checks=5, cold_cases=50,
                      by_span=by_span, conditions=rows, parents=parents,
                      actual_training_windows=sum(row['presentations'] for row in rows),
                      actual_training_samples=sum(row['presentations'] for row in rows)*30001,
                      cold_analysis_pointer_sha256=digest(a.cold_pointer),
                      calibration_and_test_executed=False, cross_method_comparison_performed=False,
                      scope='Complete descriptive P5 training inventory; Exact is not a classification result or a completion requirement.')
    except Exception:
        result['failure'] = traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('conditions', 'parents', 'failure')}, ensure_ascii=False))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
