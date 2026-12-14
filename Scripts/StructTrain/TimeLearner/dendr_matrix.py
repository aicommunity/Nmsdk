"""Pinned historical declarations and the finite DendrTimeLearner-2 matrix.

This is preparation, not Native admission. The 2000 Hz corpus is deliberately
unbound until the ordinary generator's actual events have been measured.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from .generated_metadata import write_json_record
from .native_evidence import load, parse_json_bytes, require
from .runtime import file_record

SOURCE_COMMIT = '90488b88dd1d9a23ac490416fea2928bc72c3593'
SOURCE_REPOSITORY = 'git@github.com:aicommunity/Nmsdk-Bin.git'
PREFIX = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
INDEX = PREFIX+'P4/main-dendritic-training-index.json'
SPANS = (25, 50, 100, 200, 480)
MAX_SOURCE_BYTES = 32*1024**2


def _git(repository, *arguments, data=None):
    environment = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    result = subprocess.run(['git', '-c', 'core.longpaths=true', '-c', 'gc.auto=0',
                             '-c', 'maintenance.auto=false', '-C', str(repository),
                             *arguments], input=data, capture_output=True, timeout=90,
                            env=environment)
    require(result.returncode == 0, 'dendr_source_git_failure:'+result.stderr[-2000:].decode('utf-8', 'replace'))
    return result.stdout


def _git_tree(repository):
    raw = _git(repository, 'ls-tree', '-r', '-l', '-z', SOURCE_COMMIT,
               PREFIX+'P4', PREFIX+'P6/main-inputs-v1')
    entries = {}
    for row in raw.split(b'\0'):
        if not row:
            continue
        header, name = row.split(b'\t', 1)
        mode, kind, oid, size = header.split()
        if kind == b'blob':
            entries[name.decode('utf-8')] = (oid.decode(), int(size))
    return entries


def _blobs(repository, tree, names):
    names = list(dict.fromkeys(names))
    require(all(name in tree for name in names), 'dendr_source_path_missing')
    require(sum(tree[name][1] for name in names) <= MAX_SOURCE_BYTES,
            'dendr_source_snapshot_byte_budget')
    raw = _git(repository, 'cat-file', '--batch',
               data=''.join(tree[name][0]+'\n' for name in names).encode())
    result = {}; offset = 0
    for name in names:
        end = raw.index(b'\n', offset)
        header = raw[offset:end].split()
        require(len(header) == 3 and header[0].decode() == tree[name][0] and
                header[1] == b'blob' and int(header[2]) == tree[name][1],
                'dendr_source_blob_missing_or_changed:'+name)
        size = tree[name][1]; content = raw[end+1:end+1+size]
        require(len(content) == size and raw[end+1+size:end+2+size] == b'\n',
                'dendr_source_blob_stream')
        oid = hashlib.sha1(b'blob '+str(size).encode()+b'\0'+content).hexdigest()
        require(oid == tree[name][0], 'dendr_source_blob_identity')
        result[name] = content; offset = end+2+size
    require(offset == len(raw), 'dendr_source_blob_stream_trailing_bytes')
    return result


def _source_record(tree, name, raw, snapshot_path):
    return dict(repository=SOURCE_REPOSITORY, commit=SOURCE_COMMIT, path=name,
                blob_sha1=tree[name][0], bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(), snapshot_path=snapshot_path)


def extract_sources(repository, output):
    """Retain exact Git bytes and source identities; never edit the source repo."""
    output = Path(output).absolute()
    require(not output.exists() and output.parent.resolve(strict=True) == output.parent,
            'dendr_source_snapshot_new_directory_required')
    tree = _git_tree(repository)
    index_raw = _blobs(repository, tree, [INDEX])[INDEX]
    index = parse_json_bytes(index_raw)
    require(index.get('kind') == 'dendritic_main_training_index' and
            index.get('runtime_execution_allowed') is False and
            len(index['configurations']) == 520, 'dendr_source_index')
    wrapper_paths = []
    for case_id, ref in index['configurations'].items():
        require(re.fullmatch(r'(classic|branch)_span[0-9]+_c(1000|25)pf_(ns|rs)_(canonical|hetero_s[0-9]{2})_b[0-9]+', case_id),
                'dendr_source_case_id')
        expected = 'Bin/'+PREFIX+'P4/main-dendritic-training-source-v1/'+case_id+'.json'
        require(ref['workspace_path'] == expected, 'dendr_source_case_path')
        wrapper_paths.append(expected[4:])
    wrappers = _blobs(repository, tree, wrapper_paths)
    body_paths = []
    for case_id, ref in index['configurations'].items():
        name = ref['workspace_path'][4:]; raw = wrappers[name]
        require(len(raw) == ref['canonical_lf_bytes'] and
                hashlib.sha256(raw).hexdigest() == ref['canonical_lf_sha256'],
                'dendr_source_index_binding')
        value = parse_json_bytes(raw)
        expected = 'Bin/'+PREFIX+'P4/main-matrix-inputs-v1/'+case_id+'.json'
        require(value['source_condition_record']['workspace_path'] == expected,
                'dendr_source_input_path')
        body_paths.append(expected[4:])
    corpus_paths = [PREFIX+f'P6/main-inputs-v1/span{d}_f20000.json' for d in SPANS]
    bodies = _blobs(repository, tree, body_paths+corpus_paths)
    require(sum(map(len, wrappers.values()))+sum(map(len, bodies.values())) <= MAX_SOURCE_BYTES,
            'dendr_source_snapshot_byte_budget')
    output.mkdir()
    for name in ('inputs', 'contracts', 'historical-corpora-20000'):
        (output/name).mkdir()
    records = {}
    for name, raw in {INDEX:index_raw, **wrappers, **bodies}.items():
        if name == INDEX:
            local = 'original-index.json'
        elif '/main-dendritic-training-source-v1/' in name:
            local = 'contracts/'+PurePosixPath(name).name
        elif '/main-matrix-inputs-v1/' in name:
            local = 'inputs/'+PurePosixPath(name).name
        else:
            local = 'historical-corpora-20000/'+PurePosixPath(name).name
        path = output/local
        with path.open('xb') as stream:
            stream.write(raw)
        captured = file_record(path)
        require(captured['sha256'] == hashlib.sha256(raw).hexdigest() and
                captured['size'] == len(raw), 'dendr_source_snapshot_copy_changed')
        records[name] = _source_record(tree, name, raw, local)
    manifest = dict(kind='dendr_timelearner2_source_snapshot', schema_version=1,
        source_repository=SOURCE_REPOSITORY, source_commit=SOURCE_COMMIT,
        files=records, source_conditions=520, nominal_spans_ms=list(SPANS),
        historical_20000_corpora_are_not_the_new_evaluation_corpus=True,
        runtime_execution_allowed=False, native_calls=0, scientific_verdict=None)
    write_json_record(output/'manifest.json', manifest, output_root=output)
    return manifest


def _read_record(root, record):
    local = PurePosixPath(record['snapshot_path'])
    require(not local.is_absolute() and '..' not in local.parts,
            'dendr_source_snapshot_path')
    path = root/local
    require(path.resolve(strict=True).is_relative_to(root) and not path.is_symlink(),
            'dendr_source_snapshot_alias')
    raw = path.read_bytes()
    require(len(raw) == record['bytes'] and hashlib.sha256(raw).hexdigest() == record['sha256'],
            'dendr_source_snapshot_digest')
    require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == record['blob_sha1'],
            'dendr_source_snapshot_blob')
    return parse_json_bytes(raw)


def method_conditions(snapshot):
    root = Path(snapshot).resolve(strict=True)
    manifest = load(root/'manifest.json')
    require(manifest.get('kind') == 'dendr_timelearner2_source_snapshot' and
            manifest.get('source_commit') == SOURCE_COMMIT and manifest.get('source_conditions') == 520 and
            manifest.get('runtime_execution_allowed') is False, 'dendr_source_snapshot_manifest')
    records = manifest['files']; index = _read_record(root, records[INDEX])
    expected_cases = {
        f'{method}_span{span}_c{capacity}pf_{norm}_{initial}_b{budget}'
        for method in ('classic', 'branch') for span in SPANS
        for capacity in (1000, 25) for norm in ('ns', 'rs')
        for initial, budget in ([('canonical', b) for b in (128, 512, 2048)] +
                                [(f'hetero_s{seed:02}', 2048) for seed in range(10)])}
    require(index.get('kind') == 'dendritic_main_training_index' and
            index.get('runtime_execution_allowed') is False and
            set(index['configurations']) == expected_cases, 'dendr_source_full_factor_coverage')
    output = []
    for case_id, ref in index['configurations'].items():
        contract = _read_record(root, records[ref['workspace_path'][4:]])
        require(contract.get('kind') == 'dendritic_main_training_source_configuration' and
                contract.get('schema_version') == 1 and contract.get('id') == case_id and
                contract.get('models_executed') is False and contract.get('scientific_result') is None and
                records[ref['workspace_path'][4:]]['sha256'] == ref['canonical_lf_sha256'] and
                records[ref['workspace_path'][4:]]['bytes'] == ref['canonical_lf_bytes'],
                'dendr_source_contract_identity')
        original_ref = contract['source_condition_record']
        original_record = records[original_ref['workspace_path'][4:]]
        source = _read_record(root, original_record)
        require(original_record['sha256'] == original_ref['canonical_lf_sha256'] and
                original_record['bytes'] == original_ref['canonical_lf_bytes'], 'dendr_source_contract_binding')
        require(source.get('kind') == 'axone_main_matrix_input_condition' and
                source.get('schema_version') == 1 and source['id'] == case_id and source['method'] in ('classic', 'branch') and
                source['M'] == 4 and source['frequency_hz'] == 20000 and
                source['runtime_execution_allowed'] is False and
                contract['runtime_execution_allowed'] is False and
                source['normalization'] in ('ns', 'rs') and source['nominal_span_ms'] in SPANS and
                source['receiver_capacity_f'] in (1e-9, 2.5e-11) and
                source.get('models_executed') is False and source.get('scientific_result') is None,
                'dendr_source_condition')
        require(source['input_fingerprint_sha256'] == contract['paired_input_fingerprint_sha256'],
                'dendr_source_paired_fingerprint')
        training = source['training']; effective = contract['effective_training_contract']
        budget = training['maximum_actual_presentations']
        expected_id = (f"{source['method']}_span{source['nominal_span_ms']}_c"
            f"{1000 if source['receiver_capacity_f'] == 1e-9 else 25}pf_"
            f"{source['normalization']}_{source['initial_state']['kind']}_b{budget}")
        require(expected_id == case_id, 'dendr_source_factor_identity')
        corpus_ref = contract['corpus_record']
        corpus_record = records[corpus_ref['workspace_path'][4:]]
        require(corpus_ref['canonical_lf_sha256'] == corpus_record['sha256'] and
                corpus_ref['canonical_lf_bytes'] == corpus_record['bytes'], 'dendr_source_corpus_binding')
        _read_record(root, corpus_record)
        require(budget in (128, 512, 2048) and
                contract['composite_budget']['physical_packet_limit'] == budget and
                effective['target_and_declared_omit_one_only'] is True and
                effective['cal_or_test_used_for_training'] is False and
                effective['nominal_and_cal_test_graph_receives_full_packet'] is True,
                'dendr_source_effective_contract')
        branch = source['method'] == 'branch'
        require(effective['all_banks_receive_each_training_packet'] is (not branch) and
                effective['branch_overlay'] == ('selected_physical_bank_only_with_exact_restoration' if branch else None),
                'dendr_source_branch_measurement_context')
        variants = ('B', 'F', 'F1', 'F5') if source['initial_state']['kind'] == 'canonical' and budget == 2048 else ('B',)
        for variant in variants:
            condition = dict(kind='dendr_timelearner2_method_condition', schema_version=1,
                id='dtl2_'+case_id+'_'+variant.lower(), source_case_id=case_id,
                method=source['method'], normalization=source['normalization'],
                nominal_span_ms=source['nominal_span_ms'], receiver_capacity_f=source['receiver_capacity_f'],
                initial_state=deepcopy(source['initial_state']), initial_mapping_measured_at_hz=20000,
                source_input_fingerprint_sha256=source['input_fingerprint_sha256'], source_input_record=original_record,
                effective_training_contract=deepcopy(effective), variant=variant,
                training=dict(physical_packet_limit=budget, packets_per_composite_group=6,
                    reference_logical_probes=4, maximum_logical_probes_after_references=budget//6-4,
                    maximum_search_logical_probes=(budget-(0 if variant == 'B' else 60))//6-4,
                    unused_physical_remainder=budget%6, final_verification_repeats=1 if variant == 'B' else 2,
                    reserved_final_and_restore_presentations=0 if variant == 'B' else 60,
                    amplitude_absolute_tolerance=1e-5,
                    amplitude_relative_tolerance={'B':0., 'F':0., 'F1':.01, 'F5':.05}[variant],
                    synchronization_tolerance_s=training['synchronization_tolerance_s'],
                    maximum_passive_length=contract['maximum_passive_length']),
                frequency_policy=dict(id='cold-2000-then-20000-v1', primary_hz=2000, fallback_hz=20000,
                    maximum_frequency_realizations=2, choose_before_calibration_and_test=True,
                    cold_start_and_new_references=True, preserve_physical_inputs_and_budgets=True),
                observation=dict(duration_s=1.5, samples_by_frequency={'2000':3001, '20000':30001}),
                evaluation=deepcopy(source['evaluation']),
                measured_coarse_corpus_reference=None, native_admission_reference=None, runtime_binding=None,
                runtime_execution_allowed=False, models_executed=False, scientific_result=None)
            output.append(condition)
    require(len(output) == 640 and len({c['id'] for c in output}) == 640, 'dendr_matrix_condition_coverage')
    require(Counter(c['variant'] for c in output) == {'B':520, 'F':40, 'F1':40, 'F5':40},
            'dendr_matrix_variant_coverage')
    require(Counter(c['nominal_span_ms'] for c in output) == {d:128 for d in SPANS},
            'dendr_matrix_span_coverage')
    require(Counter(c['training']['physical_packet_limit'] for c in output) == {128:40, 512:40, 2048:560},
            'dendr_matrix_budget_coverage')
    return sorted(output, key=lambda c:c['id'])


def write_matrix(snapshot, output):
    conditions = method_conditions(snapshot)
    output = Path(output).absolute()
    require(not output.exists() and output.parent.resolve(strict=True) == output.parent,
            'dendr_matrix_new_directory_required')
    output.mkdir()
    records = {}
    for condition in conditions:
        path = output/(condition['id']+'.json')
        receipt = write_json_record(path, condition, output_root=output)
        records[condition['id']] = dict(path=path.name, bytes=receipt['file']['size'],
                                        sha256=receipt['file']['sha256'])
    index = dict(kind='dendr_timelearner2_method_matrix', schema_version=1, conditions=records,
        method_conditions=640, maximum_scientific_frequency_trains=1280, maximum_technical_retries=8,
        source_commit=SOURCE_COMMIT, runtime_execution_allowed=False, native_calls=0,
        source_only=True, scientific_verdict=None)
    write_json_record(output/'index.json', index, output_root=output)
    return index


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('snapshot', 'prepare'))
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    try:
        result = (extract_sources(args.source, args.output) if args.action == 'snapshot'
                  else write_matrix(args.source, args.output))
        print(json.dumps(dict(output=str(args.output), source_commit=SOURCE_COMMIT,
            conditions=result.get('method_conditions', result.get('source_conditions')),
            runtime_execution_allowed=False, native_calls=0, scientific_verdict=None)))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps(dict(kind='dendr_timelearner2_matrix_error', reason=str(error),
            native_calls=0, scientific_verdict=None)), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
