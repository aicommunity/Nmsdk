"""Audit every M4 training sample, delivered feedback, local update and final test."""
from __future__ import annotations
import argparse
import copy
import csv
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import traceback


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


# These exact implementations record OutputPulseTimes only AFTER the complete
# window. NPulseGenerator clears that cache when the one-shot driver turns its
# Frequency off. The complete event ledger is observation.stimuli / the raw CSV.
# An unlabelled field from any other producer is NOT silently reinterpreted.
LEGACY_END_CACHE_SOURCES = {
    'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp': '9cc9ecd0d61288c63d04546780c1450df869dcc830e1f24de6a6bbf601083416',
    'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp': 'fe724874b5c468f2f9263f3b934f669e039e54699e7f67327a12aeda11d06972',
    'Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp': '00c65c4981aebc8ba4f6ccd6c511b4110832e6a7257eba7ad036c684dd24dfc0',
}


def end_history_cache(metadata, key, last_front, pulse_width, window_end, legacy_registered):
    scope = metadata.get(key+'_scope')
    require(scope == 'native_cache_at_window_end' or (scope is None and legacy_registered),
            'p5_unregistered_or_unknown_history_cache_scope')
    require(math.isfinite(last_front) and math.isfinite(pulse_width) and pulse_width > 0.
            and last_front+pulse_width < window_end, 'p5_history_cache_not_after_one_shot_stop')
    require(metadata[key] == [], 'p5_inactive_generator_end_cache_not_empty')


def read(path):
    return json.loads(path.read_bytes())


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def certificate(report, captures, local):
    value = report.get('final_certificate')
    if not value:
        require(report['training_complete'] is False, 'p5_missing_final_certificate')
        return False
    initial, final = captures[:4], captures[-4:]
    require(len(initial) == len(final) == 4 and all(c['valid'] for c in initial + final)
            and all(c['purpose'] == 'FinalVerification' and c['input'] == i for i, c in enumerate(final)),
            'p5_final_not_fresh_four_input_set')
    require(len({c['revision'] for c in final}) == 1
            and value['model_revision'] == report['current_model_revision'] == final[0]['revision']
            and value['model_epoch'] == report['model_epoch'] == final[0]['epoch']
            and value['reference_model_revision'] == initial[0]['revision']
            and value['reference_model_epoch'] == 0 and len(value['residuals']) == 4, 'p5_final_context_changed')
    anchor = final[-1]['observation']
    anchor_peak = anchor['peaks'][-1]
    anchor_origin = anchor['stimuli'][0]['time']
    exact = True
    for i, residual in enumerate(value['residuals']):
        observation = final[i]['observation']
        peak = observation['peaks'][i]
        origin = observation['stimuli'][0]['time']
        target = initial[i]['observation']['peaks'][i]['raw_potential']
        amplitude = peak['raw_potential'] - target
        low = peak['time'] - origin - (anchor_peak['plateau_end'] - anchor_origin)
        high = peak['plateau_end'] - origin - (anchor_peak['time'] - anchor_origin)
        tolerance = .01 * abs(target)
        within_a, within_t = abs(amplitude) <= tolerance, max(abs(low), abs(high)) <= .0001
        require(residual['trial_id'] == final[i]['trial_id'] and residual['input_id'] == f'axon_p{i+1}'
                and residual['target_raw_potential'] == target and residual['measured_raw_potential'] == peak['raw_potential']
                and residual['amplitude_residual'] == amplitude and residual['amplitude_tolerance'] == tolerance
                and residual['within_amplitude'] is within_a and residual['within_timing'] is within_t, 'p5_final_amplitude_or_flags_changed')
        local.near(residual['timing_low'], low, 'p5_final_timing_low')
        local.near(residual['timing_high'], high, 'p5_final_timing_high')
        exact = exact and within_a and within_t
    require(value['exact'] is exact and report['training_complete'] is exact
            and (report['state'] == 'Exact') is exact, 'p5_false_exact_claim')
    return exact


def batch(edit, increments, latent, before, enabled, epoch, local):
    proposed = list(latent)
    candidate = list(before)
    clipped = []
    for i in range(3):
        unbounded = latent[i] + increments[i] * 20000
        proposed[i] = min(12000., max(1., unbounded))
        candidate[i] = math.floor(proposed[i] + .5)
        if unbounded != proposed[i]:
            clipped.append(i)
    changed = enabled and candidate != before
    require(edit['plasticity_enabled'] is enabled and edit['before_ticks'] == before
            and edit['proposed_ticks'] == candidate and edit['clipped_paths'] == clipped
            and edit['changed'] is changed and edit['before_epoch'] == epoch, 'p5_local_batch_proposal_changed')
    local.near_vector(edit['before_latent_ticks'], latent, 'p5_local_latent_before')
    local.near_vector(edit['increments_s'], increments, 'p5_local_event_sum')
    local.near_vector(edit['proposed_latent_ticks'], proposed, 'p5_local_latent_proposal')
    actual = candidate if changed else before
    latent = proposed if enabled else latent
    local.near_vector(edit['latent_ticks'], latent, 'p5_local_latent_after')
    require(edit['after_ticks'] == actual and edit['resulting_epoch'] == epoch + int(changed), 'p5_local_actual_batch_changed')
    return latent, actual, epoch + int(changed)


def feedback_rows(raw, core, case, local):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8'), newline=''))
    fields = ['tick', 'time', 'feedback_origin', *[f'feedback{i}' for i in range(1, 5)]]
    require(reader.fieldnames == fields, 'p5_feedback_columns_changed')
    rows = []
    for tick, item in enumerate(reader):
        require(tick < len(core) and item['tick'] == str(tick) and set(item) == set(fields), 'p5_feedback_tick_or_shape_changed')
        row = {key: float(value) for key, value in item.items()}
        require(all(math.isfinite(value) for value in row.values()) and row['time'] == core[tick]['time'], 'p5_feedback_clock_changed')
        for key in fields[2:]:
            require(row[key] in (0., 1.), 'p5_feedback_not_binary')
        rows.append(dict(core[tick], **{key: row[key] for key in fields[2:]}))
    require(len(rows) == len(core), 'p5_feedback_window_incomplete')
    origin = local.fronts([row['feedback_origin'] for row in rows])
    if case['method'] == 'physical_teacher':
        expected = case.get('expected_teacher_front_ticks', {'rising': [600], 'falling': [620]})
        require(origin == (expected['rising'], expected['falling']), 'p5_teacher_not_declared_ordinary_pulse')
    else:
        require(all(row['feedback_origin'] == row['neuron_output'] for row in rows), 'p5_receiver_feedback_not_actual_output')
    for i in range(1, 5):
        require(all(row[f'feedback{i}'] == (rows[tick-40]['feedback_origin'] if tick >= 40 else 0.)
                    for tick, row in enumerate(rows)), 'p5_feedback_not_complete_delayed_origin')
    return rows, origin[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'canonical-pointer', 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--all-spans', action='store_true')
    parser.add_argument('--cold-pointer', type=Path)
    parser.add_argument('--temporary-projections', action='store_true', help='Use declared E: scratch for shared-reader projections; retain complete native primary data.')
    parser.add_argument('--reader-source-commit', help='Independent registered reader revision; does not replace the native model source revision.')
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    require(args.reader_source_commit is None or (len(args.reader_source_commit)==40 and all(c in '0123456789abcdef' for c in args.reader_source_commit)), 'p5_reader_revision_format')
    import hashlib
    require(hashlib.sha256(args.archive_adapter.read_bytes()).hexdigest() == args.archive_adapter_sha256
            and hashlib.sha256(args.gate_helper.read_bytes()).hexdigest() == args.gate_helper_sha256, 'p5_analysis_dependency_changed')
    adapter, helper = load(args.archive_adapter, 'p5_archive'), load(args.gate_helper, 'p5_gate')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'p5_fresh_analysis_required')
    output.mkdir(parents=True)
    shutil.copyfile(Path(__file__),output/'analysis-producer.py')
    result = {'kind': 'axone_all_spans_local_m4_training_analysis' if args.all_spans else 'axone_local_m4_training_analysis', 'schema_version': 1, 'analysis_complete': False,
              'scientific_verdict': None, 'classification_evaluated': False, 'model_executed': False,
              'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'reader_source_commit': args.reader_source_commit}
    scratch = None
    try:
        native_count = 11 if args.all_spans else 12
        gate, contract, pointer = helper.native_gate(data, args.gate_pointer, native_count, adapter, args)
        prior, _, prior_pointer = helper.native_gate(data, args.canonical_pointer, 2, adapter, args)
        span = contract.get('span_ms', 25) if args.all_spans else 25
        if args.all_spans:
            require(span in (25, 50, 100, 200, 480) and
                    contract['kind'] == 'axone_all_spans_local_m4_span_training_contract' and
                    contract['protocol_id'] == f'P5-all-spans-local-m4-training-span{span}-v1', 'p5_all_spans_runtime_contract_required')
        else:
            require(contract['kind'] == 'axone_local_m4_training_contract' and contract['protocol_id'] in
                    ('P5-local-m4-training-v4', 'P5-local-m4-training-v5', 'P5-local-m4-training-v6', 'P5-local-m4-training-v7'), 'p5_pilot_runtime_contract_required')
        require(prior_pointer['manifest']['sha256'] == 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02', 'p5_reference_changed')
        runtime = read(gate / 'runtime.json')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence as auditor
        require(source_closure(source) == runtime['source_closure'], 'p5_sdk_changed')
        history_sources = {name: hashlib.sha256((source/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                           for name in LEGACY_END_CACHE_SOURCES}
        legacy_history = history_sources == LEGACY_END_CACHE_SOURCES
        result['history_cache_semantics'] = {'scope':'native_cache_at_window_end', 'legacy_exact_code_registered':legacy_history,
            'code_records':history_sources, 'cumulative_source_events':'observation.stimuli cross-checked against complete raw source fronts',
            'source_rows_validated':0, 'teacher_rows_validated':0}
        if args.all_spans:
            require(args.cold_pointer is not None, 'p5_all_spans_cold_pointer_required')
            adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id, verify_pointer=args.cold_pointer,
                maximum_bytes=8*1024**3, maximum_files=20000))
            cold_pointer = read(args.cold_pointer)
            cold = read(data/cold_pointer['attempt_relative']/'result.json')
            require(cold_pointer['status']['role'] == 'analysis' and cold_pointer['status']['analysis_complete'] is True and
                    cold['kind'] == 'axone_all_spans_local_m4_initialization_analysis' and cold['analysis_complete'] is True and
                    cold['native_cases'] == 50 and cold['windows_source_root'] == str(source) and
                    cold['source_closure'] == runtime['source_closure'] and
                    cold['construction_coverage'] == {str(s): 10 for s in (25, 50, 100, 200, 480)},
                    'p5_all_spans_same_sdk_cold_fifty_not_accepted')
            result['cold_analysis_pointer_sha256'] = hashlib.sha256(args.cold_pointer.read_bytes()).hexdigest()
        for record in contract['source_records']:
            raw = (source / record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'], 'p5_declared_source_changed')
        scripts = source / 'Scripts/StructTrain/AxoneTimeLearner'
        codec = load(scripts / 'Analyze-Server15CanonicalStudy.py', 'p5_codec')
        local = load(scripts / 'Analyze-Server15LocalTraining.py', 'p5_local_math')
        managed = load(scripts / 'Analyze-Server15CanonicalTraining.py', 'p5_managed_math')
        base = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
        manifest = read(source / base / ('P5/all-spans-local-m4-runtime-v1/conditions.json' if args.all_spans else 'P5/local-m4-v1/conditions.json'))
        corpus = read(source / base / (f'P6/main-inputs-v1/span{span}_f20000.json' if args.all_spans else 'P5/local-m4-v1/corpus.json'))
        old_corpus = read(source / base / f'P6/common-inputs-v1/span{span}_f20000.json')
        excluded = {tuple(row['expected_source_ticks']) for name in ('historical_matrix', 'calibration_foils', 'independent_test_foils')
                    for row in old_corpus[name]}
        require(corpus['target'] == old_corpus['target'] and corpus['historical_matrix'] == old_corpus['historical_matrix'], 'p5_historical_source_changed')
        if args.all_spans and span == 25:
            previous_p5 = read(source / base / 'P5/local-m4-v1/corpus.json')
            for group in ('calibration_foils', 'independent_test_foils'):
                excluded.update(tuple(row['expected_source_ticks']) for row in previous_p5[group])
        sampler = load(scripts / 'generate_common_input_corpus.py', 'p5_prospective_sampler')
        for group, role, count, seed, trace_name in (
            ('calibration_foils', 'calibration_foil', 16, 0x4158503500000019, 'calibration'),
            ('independent_test_foils', 'test_foil', 256, 0x4158503510000019, 'test')):
            if args.all_spans:
                seed = (0x41584D3600000000 if trace_name == 'calibration' else 0x41584D3610000000) + span
            expected, trace = sampler.sample_group(span, role, count, seed, corpus['target']['historical_isi_decimal_s'][0],
                                                   corpus['target']['expected_source_ticks'], excluded, 40)
            for row in expected:
                row['id'] = ('mainv1_' if args.all_spans else 'p5v1_') + row['id']
            require(corpus[group] == expected and corpus['sampler'][trace_name] == trace, 'p5_prospective_corpus_not_declared_disjoint_draw')
        old_folder = prior / 'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        old_study = read(old_folder / 'study.json')
        old_first = next(row for row in old_study['index'] if row['phase'] == 'Train')
        old_trace = codec.payload(old_folder, old_first['trace'])
        old_meta = json.loads(codec.payload(old_folder, old_first['evidence']))
        expected_tree = managed.protected_tree(old_meta['tree_model_identity'])
        expected_receiver = old_meta['receiver_model_identity']
        summaries, first_by_seed = [], {}
        projection_root = output
        if args.all_spans or args.temporary_projections:
            scratch_base = data/'AnalysisScratch'; scratch_base.mkdir(exist_ok=True)
            require(not scratch_base.is_symlink() and not scratch_base.is_junction(), 'p5_scratch_reparse_root')
            scratch_base = scratch_base.resolve(strict=True)
            scratch = Path(tempfile.mkdtemp(prefix=output.name+'-', dir=scratch_base)).resolve(strict=True)
            require(scratch.parent == scratch_base and scratch.is_relative_to(data), 'p5_scratch_outside_own_scope')
            projection_root = scratch
            result.update(native_primary_retained=True, auxiliary_projection_inputs_retained=False,
                temporary_projection_directory=str(scratch), temporary_projections_removed=False,
                per_condition_projection_budget_bytes=2*1024**3,
                projection_recipe='Shared-reader CSV removes only lt_decision/lt_output columns; wave CSV selects time/source/soma1..4; native full CSV/JSON and both payload hashes remain in the sealed native archive.')
        mutation_rows = mutation_entry = mutation_rules = mutation_core = None
        mutation_edit = mutation_delta = mutation_enabled = mutation_case = None
        config_paths = manifest['condition_paths']
        if args.all_spans:
            require(len(config_paths) == len(set(config_paths)) == 50, 'p5_all_spans_runtime_manifest_incomplete')
            config_paths = [name for name in config_paths if Path(name).name.startswith(f'span{span}_')]
            require(len(config_paths) == 10 and set(contract['expected_test_ids']) == {
                'AxoneManagedBuilderCheck.RejectsDendriticCableBeforeChangingTheColdNetwork', *[
                'P5AllSpansLocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/'+Path(name).stem for name in config_paths]},
                'p5_all_spans_native_configuration_inventory_changed')
        for config_path in config_paths:
            case = read(source / config_path)
            if args.all_spans:
                require(case['kind'] == 'axone_all_spans_local_m4_condition' and case['runtime_execution_allowed'] is True and
                        case['span_ms'] == span and case['source_isi_s'] == corpus['target']['isi_s'] and
                        case['expected_source_ticks'] == corpus['target']['expected_source_ticks'], 'p5_all_spans_config_not_common_target')
                declared = case['source_configuration_record']; original_raw = (source/declared['workspace_path']).read_bytes()
                require(len(original_raw) == declared['bytes'] and hashlib.sha256(original_raw).hexdigest() == declared['sha256'],
                        'p5_all_spans_source_configuration_changed')
                original = json.loads(original_raw); projected_case = copy.deepcopy(case)
                for name in ('source_configuration_record', 'cold_initialization_reference', 'expected_teacher_front_ticks', 'runtime_contract_id'):
                    projected_case.pop(name)
                projected_case.update(kind=original['kind'], runtime_execution_allowed=False)
                require(projected_case == original and case['evaluation_corpus_sha256'] == hashlib.sha256(
                    (source/case['evaluation_corpus_workspace_path']).read_bytes()).hexdigest(), 'p5_all_spans_bound_physics_or_corpus_changed')
                teacher = case['teacher_first_isi_s']; width = case['source']['pulse_width_s']
                require(teacher > sum(case['source_isi_s']) and case['expected_teacher_front_ticks'] == {
                    'rising': [math.ceil(teacher*20000-1e-9)], 'falling': [math.ceil((teacher+width)*20000-1e-9)]},
                    'p5_all_spans_teacher_projection_changed')
            case_base_id = Path(case['source_prototype_workspace_path']).stem if args.all_spans else case['id']
            folder = gate / ('native-gate/native/AxoneAllSpansLocalM4' if args.all_spans else 'native-gate/native/AxoneLocalM4') / case['id']
            study = read(folder / 'study.json')
            require(study['complete'] is True and study['classification_evaluated'] is False and study['training_attestation_transferred'] is False, 'p5_study_not_complete')
            by_name = {record['path']: record for record in study['artifacts']}
            require(len(by_name) == len(study['artifacts']) and {p.name for p in folder.iterdir()} == {'study.json', *by_name}, 'p5_primary_inventory_changed')

            def raw_file(name):
                path = name if name in by_name else name + '.zlib'
                require(path in by_name, 'p5_primary_missing')
                return codec.payload(folder, by_name[path])

            require(raw_file('condition.json') == (source / config_path).read_bytes(), 'p5_executed_condition_changed')
            report = json.loads(raw_file('training.json'))
            initial_feedforward = json.loads(raw_file('initial-feedforward.json'))
            initial_model = json.loads(raw_file('initial-model.json'))
            require(initial_model['valid'] is True and canonical(initial_model['model']) == initial_model['sha256'], 'p5_initial_full_model_invalid')
            is_managed = case['method'] == 'managed'
            if args.all_spans or contract['protocol_id'] in ('P5-local-m4-training-v5', 'P5-local-m4-training-v6', 'P5-local-m4-training-v7'):
                cold = json.loads(raw_file('cold-initialization.json'))
                if is_managed:
                    require(cold == {}, 'p5_managed_unexpected_feedback_initialization')
                else:
                    expected_roots = (['Teacher'] if case['method'] == 'physical_teacher' else []) + [
                        'Feedback'+str(i) for i in range(1, 5)]
                    require(cold == {'root_was_already_initialized': True,
                            'new_feedback_roots': expected_roots, 'new_roots_initialized_explicitly': True,
                            'feedforward_identities_preserved': True, 'feedforward_physics_preserved': True},
                            'p5_late_feedback_initialization_not_verified')
            if not is_managed:
                require(report['kind'] == 'axone_local_training_attempt' and report['rules'] == [case['rule']] * 4
                        and report['feedback_context']['mode'] == case['method']
                        and report['plasticity_enabled'] is case['plasticity_enabled']
                        and report['declared_learning_presentations'] == case['learning_presentations']
                        and report['feedback_event_threshold'] == .5, 'p5_local_rule_configuration_changed')
                for route in report['feedback_context']['routes']:
                    require(route['valid'] is True and canonical(route['model']) == route['sha256'], 'p5_feedback_identity_invalid')
                    node = next(value for value in route['model']['nodes'] if value['path'] == '$')
                    require(managed.scalar(node, 'DelayTime') == .002, 'p5_feedback_delay_changed')
            journal = [entry for entry in report['journal'] if entry['kind'] == 'presentation']
            index = study['index']
            expected_files = {'condition.json', 'initial-model.json.zlib', 'initial-feedforward.json.zlib',
                              'training.json.zlib', 'final-feedforward.json.zlib', 'evaluation-source-archive.json.zlib'}
            if args.all_spans or contract['protocol_id'] in ('P5-local-m4-training-v5', 'P5-local-m4-training-v6', 'P5-local-m4-training-v7'):
                expected_files.add('cold-initialization.json.zlib')
            expected_files |= {f'train{i}.{extension}.zlib' for i in range(len(index)) for extension in ('csv', 'json')}
            if not is_managed:
                expected_files |= {f'train{i}-feedback.csv.zlib' for i in range(len(index))}
            require(set(by_name) == expected_files, 'p5_undeclared_or_missing_training_artifact')
            require(0 < len(index) <= case['maximum_presentations'] and study['training_presentations'] == len(index)
                    == report['actual_presentations'] == report['requested_presentations']
                    and report['source_isi_s'] == case['source_isi_s'] and report['maximum_delay_ticks'] == 12000,
                    'p5_training_count_or_source_changed')
            projected = projection_root / case['id']
            projected.mkdir()
            waves_root = projected / 'waves'
            waves_root.mkdir()
            captures, increments, first_raw = [], [], None
            projection_bytes = 0
            seen_trials = set()
            latent, epoch = list(map(float, case['initial_delay_ticks'])), 0
            edits = [] if is_managed else report['edit_journal']
            local_epoch = 0
            last_ticks = list(case['initial_delay_ticks'])
            for number, record in enumerate(index):
                require(record['id'] == f'train{number}' and record['phase'] == 'Train'
                        and by_name.get(record['trace']['path']) == record['trace']
                        and by_name.get(record['evidence']['path']) == record['evidence'], 'p5_window_order_or_binding_changed')
                raw = codec.payload(folder, record['trace'])
                rows, fronts = codec.trace(raw, case, 0.)
                metadata = json.loads(codec.payload(folder, record['evidence']))
                packet = metadata['evidence']
                observation, prepared = packet['observation'], packet['prepared']
                trial = (observation['specification']['run_id'], observation['specification']['trial_id'])
                require(trial not in seen_trials and observation['specification']['pattern_hash'] == canonical(case['source_isi_s']),
                        'p5_trial_not_fresh_or_wrong_source')
                seen_trials.add(trial)
                identity = metadata['identity']
                require(metadata['capture_complete'] is True and observation['complete'] is True
                        and observation['sample_count'] == 30001 and metadata['delay_before_ticks'] == last_ticks,
                        'p5_window_not_complete_or_unrecorded_edit')
                revision = canonical(identity)
                require(prepared['base_model_revision'] == prepared['effective_model_revision'] == packet['current_base_revision'] == revision,
                        'p5_probe_identity_not_actual')
                for key, digest in (('tree_model_identity', 'tree_sha256'), ('receiver_model_identity', 'receiver_sha256')):
                    typed = metadata[key]
                    require(typed['valid'] is True and typed['diagnostics'] == [] and canonical(typed['model']) == typed['sha256'] == identity[digest], 'p5_typed_identity_invalid')
                require(managed.protected_tree(metadata['tree_model_identity']) == expected_tree
                        and metadata['receiver_model_identity'] == expected_receiver and identity['source'] == old_meta['identity']['source'],
                        'p5_changed_unowned_axon_receiver_or_source')
                nodes = {node['path']: node for node in metadata['tree_model_identity']['model']['nodes']}
                before = [math.floor(managed.scalar(nodes[f'$.Leaf{i}.Delay1'], 'DelayTime') * 20000) for i in range(1, 5)]
                require(before == metadata['delay_before_ticks'] and before[-1] == 40, 'p5_delay_readback_or_fixed_anchor_changed')
                local.near_vector([event['time'] for event in observation['stimuli']], [tick / 20000 for tick in fronts['source']], 'p5_cumulative_source_events_not_actual')
                local.near_vector([event['relative_to_trial_start'] for event in observation['stimuli']], [tick / 20000 for tick in fronts['source']], 'p5_cumulative_source_relative_events_not_actual')
                end_history_cache(metadata, 'source_history', fronts['source'][-1]/20000,
                    case['source']['pulse_width_s'], rows[-1]['time'], legacy_history)
                result['history_cache_semantics']['source_rows_validated'] += 1
                if number == 0:
                    require(identity == initial_feedforward, 'p5_initial_snapshot_not_first_measured_model')
                    first_raw = raw
                    seed = tuple(case['initial_delay_ticks'])
                    if seed in first_by_seed:
                        require(raw == first_by_seed[seed], 'p5_rule_conditions_initial_samples_differ')
                    else:
                        first_by_seed[seed] = raw
                    if span == 25 and case_base_id.startswith('uniform_'):
                        require(raw == old_trace, 'p5_uniform_initial_samples_differ_from_accepted_canonical')
                projection = projected / f'probe{number}.csv'
                with projection.open('x', encoding='utf-8', newline='') as stream:
                    fields = [key for key in codec.FIELDS if key not in ('lt_decision', 'lt_output')]
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows({key: int(row[key]) if key == 'tick' else row[key] for key in fields} for row in rows)
                value = dict(metadata, kind='axone_managed_native_probe')
                (projected / f'probe{number}.json').write_text(json.dumps(value, allow_nan=False), encoding='utf-8')
                diagnostic = local.wave_diagnostics(rows, observation, auditor, 4)
                preserved = all(len(fronts[f'path{i}']) == 4 and rows[-1][f'path{i}'] == 0.
                                and all(tick >= source_tick for tick, source_tick in zip(fronts[f'path{i}'], fronts['source']))
                                for i in range(1, 5))
                require(metadata['packet_preserved'] is preserved, 'p5_packet_preservation_not_actual')
                valid = metadata['packet_preserved'] and all(entry['validity'] == 'valid' for entry in diagnostic)
                require(observation['valid'] is valid, 'p5_wave_diagnostic_not_actual')
                source_projection = waves_root / f'probe{number}.csv'
                with source_projection.open('x', encoding='utf-8', newline='') as stream:
                    writer = csv.writer(stream)
                    writer.writerow(['time', 'stimulus', *[f'soma{i}' for i in range(4)]])
                    writer.writerows([[row['time'], row['source'], *[row[f'soma{i}'] for i in range(1, 5)]] for row in rows])
                if scratch is not None:
                    projection_bytes += projection.stat().st_size + projection.with_suffix('.json').stat().st_size + source_projection.stat().st_size
                    require(projection_bytes <= 2*1024**3, 'p5_temporary_projection_budget_exceeded_primary_preserved')
                audited = auditor.audit_axone_probe(packet, source_projection)
                require(audited['valid_observation'] is valid, 'p5_shared_wave_audit_disagrees')
                capture = {'purpose': metadata['purpose'], 'input': metadata['input_index'], 'valid': valid,
                           'revision': revision, 'epoch': prepared['model_epoch'], 'observation': observation,
                           'trial_id': observation['specification']['trial_id']}
                captures.append(capture)
                if not is_managed:
                    require(by_name.get(record['feedback_trace']['path']) == record['feedback_trace'], 'p5_feedback_artifact_not_bound')
                    augmented, origin = feedback_rows(codec.payload(folder, record['feedback_trace']), rows, case, local)
                    if 'teacher_history' in metadata:
                        require(len(origin)==1, 'p5_teacher_origin_count')
                        end_history_cache(metadata, 'teacher_history', origin[-1]/20000,
                            case['source']['pulse_width_s'], rows[-1]['time'], legacy_history)
                        result['history_cache_semantics']['teacher_rows_validated'] += 1
                    if number < len(journal):
                        entry = journal[number]
                        require(entry['purpose'] == metadata['purpose'] and entry['input_index'] == metadata['input_index']
                                and entry['model_revision'] == revision and entry['epoch'] == prepared['model_epoch'], 'p5_local_journal_not_actual_window')
                        if entry['purpose'] == 'LocalPlasticity':
                            delta, _ = local.audit_rule(augmented, entry['local_events'], report['rules'], 4)
                            require(local_epoch < len(edits), 'p5_missing_batch_edit')
                            edit = edits[local_epoch]
                            require(edit['learning_presentation'] == local_epoch + 1 and edit['before_revision'] == revision, 'p5_local_edit_revision_changed')
                            latent, actual, epoch = batch(edit, delta, latent, before, case['plasticity_enabled'], epoch, local)
                            require(actual == metadata['delay_after_ticks'], 'p5_local_edit_not_read_back')
                            increments.append(delta)
                            local_epoch += 1
                            if mutation_rows is None:
                                mutation_rows, mutation_entry, mutation_rules = augmented, entry, report['rules']
                                mutation_core = raw
                                mutation_edit, mutation_delta, mutation_enabled = edit, delta, case['plasticity_enabled']
                                mutation_case = case
                            if case_base_id.startswith('uniform_'):
                                require(all(row['path1'] == row['path2'] == row['path3'] for row in augmented)
                                        and edit['increments_s'][0] == edit['increments_s'][1] == edit['increments_s'][2]
                                        and actual[0] == actual[1] == actual[2], 'p5_unexplained_local_symmetry_break')
                        else:
                            require(entry['local_events'] == [] and metadata['delay_after_ticks'] == before, 'p5_local_updates_outside_learning')
                    else:
                        require(number == len(index)-1 and report['state'] == 'InvalidObservation'
                                and metadata['packet_preserved'] is False and metadata['delay_after_ticks'] == before, 'p5_unjournaled_local_window')
                last_ticks = metadata['delay_after_ticks']
            require(last_ticks == study['final_delay_ticks'], 'p5_final_delays_not_last_actual_values')
            if is_managed:
                decorated = dict(report, pilot_case_id=case['id'], receiver_channel_capacity_f=25e-12,
                                 physical_negative_observation=not captures[-1]['valid'], saved_trials=len(index))
                (projected / 'attempt.json').write_text(json.dumps(decorated, allow_nan=False), encoding='utf-8')
                comparison = projected / 'managed-comparison'
                comparison.mkdir()
                detailed = managed.audit_case(projected, {'id': case['id'], 'frequency_hz': 20000, 'maximum_synapses': 1,
                    'initial_delay_ticks': case['initial_delay_ticks'], 'historical_recipe': base + f'/P2/historical-patterns/span{span}ms.json',
                    'receiver': {'channel_capacity_f': 25e-12}}, source, comparison, auditor, canonical, (0., .01, .0001))
                require(detailed['normalization_edits'] == 0, 'p5_managed_changed_receiving_bank')
            else:
                require(local_epoch == len(edits) == report['learning_presentations'] and report['model_epoch'] == epoch,
                        'p5_local_epoch_inventory_changed')
                if report['state'] != 'InvalidObservation':
                    require(len(index) == case['maximum_presentations'] and local_epoch == case['learning_presentations'], 'p5_local_stopped_before_fixed_epochs')
                if not case['plasticity_enabled']:
                    require(last_ticks == case['initial_delay_ticks'] and epoch == 0, 'p5_frozen_control_changed')
                detailed = {'learning_presentations': local_epoch, 'model_epoch': epoch,
                            'boundary_hits': sum(len(edit['clipped_paths']) for edit in edits)}
            exact = certificate(report, captures, local)
            require(study['training_complete'] is exact and study['training_state'] == report['state'], 'p5_study_training_claim_changed')
            if case['role'] == 'prealigned_frozen_control':
                require(exact and len(index) == 9 and epoch == 0, 'p5_positive_frozen_control_failed')
            archive = json.loads(raw_file('evaluation-source-archive.json'))
            unsigned = dict(archive)
            digest = unsigned.pop('sha256')
            require(canonical(unsigned) == digest and archive['training_attested'] is False and archive['dynamic_checkpoint'] is False
                    and archive['lineage_role'] == 'external_reference_only'
                    and archive['lineage']['training_report_sha256'] == hashlib.sha256(raw_file('training.json')).hexdigest(), 'p5_frozen_archive_or_lineage_changed')
            frozen = json.loads(raw_file('final-feedforward.json'))
            require(frozen['root_order'] == ['DatasetMatrix', 'Axon', 'Neuron']
                    and frozen['tree_sha256'] == archive['physical_identity']['tree_sha256']
                    and frozen['receiver_sha256'] == archive['physical_identity']['receiver_sha256'], 'p5_freeze_modified_feedforward_graph')
            graph = archive['graph']['identity']
            require(graph['valid'] is True and canonical(graph['model']) == graph['sha256'], 'p5_archive_typed_graph_invalid')
            graph_nodes = {node['path']: node for node in graph['model']['nodes']}
            archive_ticks = [math.floor(managed.scalar(graph_nodes[f'$.Axon.Leaf{i}.Delay1'], 'DelayTime') * 20000) for i in range(1, 5)]
            require(archive_ticks == last_ticks, 'p5_archive_delay_overlay_not_actual_final_values')
            summaries.append({'id': case['id'], 'span_ms': span, 'method': case['method'], 'role': case['role'],
                              'plasticity_enabled': case['plasticity_enabled'], 'initial_state_id': case_base_id.split('_', 1)[0], 'presentations': len(index),
                              'state': report['state'], 'exact': exact, 'initial_ticks': case['initial_delay_ticks'], 'final_ticks': last_ticks,
                              'details': detailed, 'first_trace_sha256': hashlib.sha256(first_raw).hexdigest()})
            if scratch is not None:
                actual = projected.resolve(strict=True)
                require(actual.parent == scratch and actual.is_relative_to(data/'AnalysisScratch') and
                        not any(p.is_symlink() or p.is_junction() for p in [actual, *actual.rglob('*')]),
                        'p5_unsafe_temporary_projection_removal')
                shutil.rmtree(actual)
        changed_entry = copy.deepcopy(mutation_entry)
        changed_entry['local_events'][0]['delay_increment_s'] += .001
        changed_edit = copy.deepcopy(mutation_edit)
        changed_edit['after_ticks'][0] += 1
        mutated_csv = mutation_core.replace(b'0,0,0,', b'0,0,0.125,', 1)
        require(mutated_csv != mutation_core, 'p5_source_mutation_not_constructed')
        mutations = []
        for name, action in (
            ('false_local_event_increment', lambda: local.audit_rule(mutation_rows, changed_entry['local_events'], mutation_rules, 4)),
            ('false_raw_source', lambda: codec.trace(mutated_csv, mutation_case, 0.)),
            ('false_actual_batch_readback', lambda: batch(changed_edit, mutation_delta, mutation_edit['before_latent_ticks'],
                mutation_edit['before_ticks'], mutation_enabled, mutation_edit['before_epoch'], local)),
            ('stale_nonempty_source_end_cache', lambda: end_history_cache({'source_history':[.01]}, 'source_history', .49, .001, 1.5, True)),
            ('unknown_history_cache_scope', lambda: end_history_cache({'source_history':[], 'source_history_scope':'whole_window'}, 'source_history', .49, .001, 1.5, True)),
            ('unregistered_unlabelled_history_cache', lambda: end_history_cache({'source_history':[]}, 'source_history', .49, .001, 1.5, False))):
            try:
                action()
            except (RuntimeError, ValueError):
                mutations.append({'id': name, 'rejected': True})
            else:
                raise RuntimeError('p5_mutation_not_rejected:' + name)
        result.update(analysis_complete=True, native_cases=native_count, span_ms=span, conditions=summaries, mutation_checks=mutations,
                      actual_training_windows=sum(row['presentations'] for row in summaries),
                      actual_training_samples=sum(row['presentations'] for row in summaries)*30001,
                      native_manifest_sha256=pointer['manifest']['sha256'],
                      native_pointer_archive_relative=args.gate_pointer.relative_to(data).as_posix(),
                      native_pointer_sha256=hashlib.sha256(args.gate_pointer.read_bytes()).hexdigest(),
                      windows_source_root=str(source), source_closure=runtime['source_closure'],
                      calibration_and_test_executed=False, prospective_corpus_native_readback_complete=False,
                      graph_import_replay_complete=False, figures_reviewed=False)
        if scratch is not None:
            require(scratch.parent == (data/'AnalysisScratch').resolve(strict=True) and not list(scratch.iterdir()) and
                    not scratch.is_symlink() and not scratch.is_junction(), 'p5_temporary_root_not_empty_or_replaced')
            scratch.rmdir(); result['temporary_projections_removed'] = True
    except Exception:
        result['failure'] = traceback.format_exc()
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
