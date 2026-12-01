"""Audit imported P5 models, threshold selection and all prospective evaluation frames."""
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


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def audit_calibration(report, measured, threshold):
    require(report['kind'] == 'axone_threshold_calibration_attempt' and report['schema_version'] == 1
            and report['maximum_presentations'] == 51 and report['initial_threshold'] == 1.
            and report['minimum_threshold'] == 1e-9 and report['maximum_threshold'] == 1.
            and report['response_anchor'] == 'last_stimulus' and report['response_begin_offset'] == 0.
            and report['response_end_offset'] is None and report['reject_target_outside_window'] is True,
            'm4_eval_calibration_design_changed')
    characterization = [row for row in measured if row['phase'] == 'Characterization']
    require(len(characterization) == 17 and all(row['spikes'] == 0 and row['threshold'] == 1. for row in characterization),
            'm4_eval_nonspiking_characterization_incomplete')
    target = next(row for row in characterization if row['target'])
    foil_max = max(row['maximum_full'] for row in characterization if not row['target'])
    proposal = report['proposal']
    require(proposal['target_minimum_inside'] == target['maximum_inside']
            and proposal['target_maximum_outside'] == target['maximum_outside']
            and proposal['foil_maximum_full'] == foil_max, 'm4_eval_threshold_not_actual_comparator')
    lower, upper = max(1e-9, foil_max, target['maximum_outside']), min(1., target['maximum_inside'])
    require(proposal['lower_bound'] == lower and proposal['upper_bound'] == upper, 'm4_eval_threshold_bracket_changed')

    def permitted(value):
        return math.isfinite(value) and 1e-9 <= value <= 1. and value > foil_max and value > target['maximum_outside'] and value < target['maximum_inside']

    proposed = next((value for value in ((lower + upper) / 2., 1e-9, 1.) if permitted(value)), None)
    require(proposed == proposal['threshold'] == report['proposed_threshold'], 'm4_eval_threshold_proposal_algorithm_changed')
    require(report['requested_presentations'] == report['actual_presentations'] == report['completed_observations'] == len(measured)
            and report['expected_current_threshold'] == threshold, 'm4_eval_calibration_inventory_changed')
    require([row['id'] for row in measured] == [row['id'] for row in report['external_observation_index']], 'm4_eval_calibration_journal_order')
    phases = ['Characterization'] + (['Candidate'] if proposed is not None else [])
    if any(row['phase'] == 'Confirmation' for row in measured):
        phases.append('Confirmation')
    require([row['phase'] for row in measured] == [phase for phase in phases for _ in range(17)]
            and [row['id'] for row in measured] == [f'cal{i}' for i in range(len(measured))], 'm4_eval_calibration_phase_order')
    confirmed = False
    if proposed is None:
        require(len(measured) == 17 and report['state'] == 'NoMeasuredGap' and threshold == 1.
                and report['threshold_edit'] == {} and report['candidate_assessment'] == {}
                and report['fresh_confirmation_assessment'] == {}, 'm4_eval_no_gap_outcome_changed')
    else:
        require(threshold == proposed, 'm4_eval_applied_threshold_changed')
        candidate = [row for row in measured if row['phase'] == 'Candidate']
        confirmation = [row for row in measured if row['phase'] == 'Confirmation']
        require(len(candidate) == 17 and all(row['threshold'] == proposed for row in candidate + confirmation),
                'm4_eval_candidate_incomplete')

        def met(rows):
            return all((row['hit'] and not row['target_outside_spikes']) if row['target'] else not row['hit'] for row in rows)

        candidate_met = met(candidate)
        require(report['candidate_assessment']['criterion_met'] is candidate_met, 'm4_eval_candidate_assessment_changed')
        if not candidate_met:
            require(not confirmation and len(measured) == 34 and report['state'] == 'CandidateRejected'
                    and report['fresh_confirmation_assessment'] == {}, 'm4_eval_rejected_candidate_continued')
        else:
            require(len(confirmation) == 17 and len(measured) == 51, 'm4_eval_fresh_confirmation_missing')
            confirmed = met(confirmation)
            require(report['fresh_confirmation_assessment']['criterion_met'] is confirmed
                    and report['state'] == ('Confirmed' if confirmed else 'ConfirmationFailed'), 'm4_eval_confirmation_changed')
    require(report['calibration_complete'] is confirmed, 'm4_eval_false_calibration_claim')
    return {'confirmed': confirmed, 'state': report['state'], 'threshold': threshold,
            'lower_bound': lower, 'upper_bound': upper, 'target_minimum_inside': target['maximum_inside'],
            'target_maximum_outside': target['maximum_outside'], 'foil_maximum_full': foil_max}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data-root', 'gate-pointer', 'archive-adapter', 'gate-helper', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('archive-id', 'archive-adapter-sha256', 'gate-helper-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    require(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_required')
    require(sha(args.archive_adapter.read_bytes()) == args.archive_adapter_sha256
            and sha(args.gate_helper.read_bytes()) == args.gate_helper_sha256, 'm4_eval_dependency_changed')
    adapter, helper = load(args.archive_adapter, 'm4_eval_archive'), load(args.gate_helper, 'm4_eval_gate')
    data, _, _ = adapter.root_identity(args.data_root, args.archive_id)
    output = args.output.resolve()
    require(output.is_relative_to(data / 'Experiments') and not output.exists(), 'fresh_m4_evaluation_analysis_required')
    output.mkdir(parents=True)
    result = {'kind': 'axone_local_m4_evaluation_analysis', 'schema_version': 1, 'analysis_complete': False,
              'model_executed': False, 'scientific_verdict': None, 'producer_sha256': sha(Path(__file__).read_bytes())}
    try:
        gate, contract, pointer = helper.native_gate(data, args.gate_pointer, 12, adapter, args)
        require(contract['kind'] == 'axone_local_m4_evaluation_contract' and contract['protocol_id'] == 'P6-local-m4-evaluation-v4'
                and contract['model_execution_allowed'] is True, 'm4_eval_runnable_contract_required')
        runtime = read(gate / 'runtime.json')
        source = Path(runtime['windows_source_root']).resolve(strict=True)
        sys.path.insert(0, str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        require(source_closure(source) == runtime['source_closure'], 'm4_eval_sdk_changed')
        for record in contract['source_records']:
            raw = (source / record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            require(len(raw) == record['canonical_lf_bytes'] and sha(raw) == record['canonical_lf_sha256'], 'm4_eval_declared_source_changed')
        scripts = source / 'Scripts/StructTrain/AxoneTimeLearner'
        generator = load(scripts / 'generate_local_m4_evaluation_contract.py', 'm4_eval_generator')
        codec = load(scripts / 'Analyze-Server15CanonicalStudy.py', 'm4_eval_codec')
        inputs_raw = (source / generator.INPUTS).read_bytes()
        inputs = json.loads(inputs_raw)
        require(inputs['native_manifest_sha256'] == contract['parent_native_manifest_sha256']
                and inputs['analysis_manifest_sha256'] == contract['parent_analysis_manifest_sha256']
                and [row['id'] for row in inputs['cases']] == generator.IDS, 'm4_eval_parent_binding_changed')
        parent_pointer = data / inputs['native_pointer_relative']
        parent, parent_contract, parent_native = helper.native_gate(data, parent_pointer, 12, adapter, args)
        parent_analysis_pointer = data / inputs['analysis_pointer_relative']
        adapter.verify(argparse.Namespace(data_root=data, archive_id=args.archive_id, verify_pointer=parent_analysis_pointer,
                                         maximum_bytes=8*1024**3, maximum_files=20000))
        parent_analysis = read(data / read(parent_analysis_pointer)['attempt_relative'] / 'result.json')
        require(parent_native['manifest']['sha256'] == inputs['native_manifest_sha256']
                and parent_contract['kind'] == 'axone_local_m4_training_contract'
                and parent_contract['protocol_id'] == 'P5-local-m4-training-v4'
                and read(parent_analysis_pointer)['manifest']['sha256'] == inputs['analysis_manifest_sha256']
                and parent_analysis['kind'] == 'axone_local_m4_training_analysis'
                and parent_analysis['analysis_complete'] is True and parent_analysis['native_manifest_sha256'] == inputs['native_manifest_sha256'],
                'm4_eval_unverified_parent_training')
        parent_outcomes = {row['id']: row for row in parent_analysis['conditions']}
        require(list(parent_outcomes) == generator.IDS, 'm4_eval_parent_condition_inventory_changed')
        corpus_raw = (source / generator.P5 / 'corpus.json').read_bytes()
        corpus = json.loads(corpus_raw)
        require(sha(corpus_raw) == inputs['corpus_sha256'], 'm4_eval_corpus_changed')
        expected_rows = {row['id']: row for name in ('historical_matrix', 'calibration_foils', 'independent_test_foils') for row in corpus[name]}
        target = corpus['target']
        old = read(source / generator.BASE / 'P6/common-inputs-v1/span25_f20000.json')
        excluded = {tuple(row['expected_source_ticks']) for name in ('historical_matrix', 'calibration_foils', 'independent_test_foils') for row in old[name]}
        sampler = load(scripts / 'generate_common_input_corpus.py', 'm4_eval_sampler')
        for group, role, count, seed in (('calibration_foils', 'calibration_foil', 16, 0x4158503500000019),
                                        ('independent_test_foils', 'test_foil', 256, 0x4158503510000019)):
            expected, _ = sampler.sample_group(25, role, count, seed, target['historical_isi_decimal_s'][0], target['expected_source_ticks'], excluded, 40)
            for row in expected:
                row['id'] = 'p5v1_' + row['id']
            require(corpus[group] == expected, 'm4_eval_corpus_not_prospective_disjoint_sampler')
        summaries, mutation_checks = [], []
        mutation_done = False
        for binding in inputs['cases']:
            name = binding['id']
            folder = gate / 'native-gate/native/AxoneLocalM4Evaluation' / name
            study = read(folder / 'study.json')
            require(study['complete'] is True and study['classification_evaluated'] is True and study['training_attestation_transferred'] is False,
                    'm4_eval_study_incomplete')
            by_name = {record['path']: record for record in study['artifacts']}
            require(len(by_name) == len(study['artifacts']) and {path.name for path in folder.iterdir()} == {'study.json', *by_name}, 'm4_eval_file_inventory_changed')

            def payload(name):
                path = name if name in by_name else name + '.zlib'
                require(path in by_name, 'm4_eval_primary_missing')
                return codec.payload(folder, by_name[path])

            case_raw = (source / generator.OUTPUT / (name + '.json')).read_bytes()
            require(payload('condition.json') == case_raw and payload('training-inputs.json') == inputs_raw
                    and payload('corpus.json') == corpus_raw, 'm4_eval_executed_inputs_changed')
            case = json.loads(case_raw)
            require(case['id'] == name and case['method'] == binding['method'] and case['role'] == binding['role']
                    and case['training_condition_sha256'] == binding['condition_sha256']
                    == sha((source / case['training_condition_workspace_path']).read_bytes()), 'm4_eval_condition_binding_changed')
            source_archive_raw, training_raw = payload('source-archive.json'), payload('source-training.json')
            require(sha(source_archive_raw) == binding['archive']['raw_sha256'] and sha(training_raw) == binding['training_report']['raw_sha256'],
                    'm4_eval_imported_wrong_parent_model')
            archive, training = json.loads(source_archive_raw), json.loads(training_raw)
            unsigned = dict(archive)
            digest = unsigned.pop('sha256')
            require(canonical(unsigned) == digest and archive['training_attested'] is False and archive['dynamic_checkpoint'] is False
                    and training['training_complete'] is binding['training_complete'] and training['state'] == binding['training_state'],
                    'm4_eval_parent_archive_or_claim_changed')
            require(binding['training_complete'] is parent_outcomes[name]['exact'] and binding['training_state'] == parent_outcomes[name]['state']
                    and binding['training_presentations'] == parent_outcomes[name]['presentations'], 'm4_eval_binding_disagrees_with_parent_audit')
            imported = json.loads(payload('imported-identity.json'))
            require(imported == archive['physical_identity'], 'm4_eval_import_not_original_graph')
            cal = json.loads(payload('calibration.json'))
            lock = json.loads(payload('pre-test-lock.json'))
            evaluation_archive = json.loads(payload('evaluation-archive.json'))
            unsigned_evaluation = dict(evaluation_archive)
            digest_evaluation = unsigned_evaluation.pop('sha256')
            require(canonical(unsigned_evaluation) == digest_evaluation and evaluation_archive['training_attested'] is False
                    and evaluation_archive['dynamic_checkpoint'] is False and evaluation_archive['lineage_role'] == 'external_reference_only'
                    and evaluation_archive['physical_identity'] == lock['identity']
                    and evaluation_archive['lineage']['training_report_sha256'] == sha(training_raw)
                    and evaluation_archive['lineage']['parent_training_manifest_sha256'] == inputs['native_manifest_sha256'], 'm4_eval_frozen_evaluation_archive_changed')
            calibrated, counts, historical, checked = [], {'TP': 0, 'FP': 0, 'FN': 0, 'TN': 0, 'target_trials_with_outside_spikes': 0}, {'TP': 0, 'FP': 0, 'FN': 0, 'TN': 0, 'target_trials_with_outside_spikes': 0}, []
            expected_files = {'condition.json', 'training-inputs.json.zlib', 'source-archive.json.zlib', 'source-training.json.zlib',
                              'corpus.json.zlib', 'imported-identity.json.zlib', 'calibration.json.zlib', 'evaluation-archive.json.zlib', 'pre-test-lock.json.zlib'}
            receiver_baseline, first_target = None, None
            receiver_snapshots = {}
            previous_cal_end = previous_test_end = None
            seen = set()
            for record in study['index']:
                for key in ('trace', 'observation', 'physical'):
                    require(by_name.get(record[key]['path']) == record[key], 'm4_eval_window_artifact_not_declared')
                    expected_files.add(record[key]['path'])
                row = expected_rows[record['corpus_id']]
                raw = codec.payload(folder, record['trace'])
                observation = json.loads(codec.payload(folder, record['observation']))
                measured, rows = codec.recognition(raw, observation, row, canonical)
                trial = (observation['run_id'], observation['trial_id'])
                require(trial not in seen, 'm4_eval_reused_trial_identity')
                seen.add(trial)
                physical = json.loads(codec.payload(folder, record['physical']))
                identity = physical['identity']
                for key, digest_name in (('tree_model_identity', 'tree_sha256'), ('receiver_model_identity', 'receiver_sha256')):
                    typed = physical[key]
                    require(typed['valid'] is True and typed['diagnostics'] == [] and canonical(typed['model']) == typed['sha256'] == identity[digest_name]
                            and typed == physical[key + '_after'], 'm4_eval_physics_changed_within_window')
                protected = codec.protected_receiver(physical['receiver_model_identity'])
                receiver_snapshots[codec.snapshot_threshold(physical['receiver_model_identity'])] = physical['receiver_model_identity']
                if receiver_baseline is None:
                    receiver_baseline = protected
                    require(identity['receiver_sha256'] == imported['receiver_sha256'], 'm4_eval_initial_receiver_differs_from_parent')
                require(protected == receiver_baseline and identity['tree_sha256'] == imported['tree_sha256']
                        and identity['source'] == imported['source'] and identity['paths'] == imported['paths']
                        and identity['root_order'] == ['DatasetMatrix', 'Axon', 'Neuron'], 'm4_eval_unowned_graph_or_source_changed')
                record, correction = codec.window_threshold_record(record, physical, cal, False)
                require(correction is None and observation['model_before'] == canonical(identity), 'm4_eval_recognition_revision_changed')
                measured.update(id=record['id'], phase=record['phase'], threshold=record['threshold'])
                if record['phase'] in ('Characterization', 'Candidate', 'Confirmation'):
                    require((previous_cal_end is None and observation['begin'] == 0.) or
                            (previous_cal_end is not None and codec.equal(observation['begin'], previous_cal_end + 1/20000)), 'm4_eval_calibration_clock_changed')
                    previous_cal_end = observation['end']
                    journal = cal['external_observation_index'][len(calibrated)]
                    require(journal['id'] == record['id'] and journal['purpose'] == record['phase'] and journal['threshold'] == record['threshold']
                            and journal['observation_sha256'] == canonical(observation), 'm4_eval_calibration_observation_not_actual')
                    calibrated.append(measured)
                else:
                    require(identity == lock['identity'] and record['threshold'] == lock['threshold'] == study['evaluation_threshold'], 'm4_eval_test_adapted_model')
                    if record['phase'] == 'cold_target_replay':
                        require(record['id'] == 'target-replay' and first_target == raw and observation['begin'] == 0., 'm4_eval_cold_target_not_bit_equal')
                    else:
                        require((previous_test_end is None and observation['begin'] == 0.) or
                                (previous_test_end is not None and codec.equal(observation['begin'], previous_test_end + 1/20000)), 'm4_eval_test_clock_changed')
                        previous_test_end = observation['end']
                        matrix = counts if record['phase'] == 'independent_Test' else historical
                        require(record['phase'] in ('independent_Test', 'historical_matrix'), 'm4_eval_unknown_evaluation_phase')
                        matrix[('TP' if measured['hit'] else 'FN') if measured['target'] else ('FP' if measured['hit'] else 'TN')] += 1
                        matrix['target_trials_with_outside_spikes'] += int(bool(measured['target_outside_spikes']))
                        if record['id'] == 'test0':
                            first_target = raw
                checked.append(measured)
                if not mutation_done:
                    bad_observation = copy.deepcopy(observation)
                    bad_observation['samples'][0]['stimulus_history'] = [123.]
                    bad_record = dict(record, threshold=record['threshold']+.001)
                    bad_raw_rows = raw.splitlines(keepends=True)
                    cells = bad_raw_rows[1].decode().strip().split(',')
                    cells[codec.FIELDS.index('lt_decision')] = str(float(cells[codec.FIELDS.index('lt_decision')]) + 1.)
                    bad_raw_rows[1] = (','.join(cells)+'\n').encode()
                    for label, action in (
                        ('false_source_history', lambda: codec.recognition(raw, bad_observation, row, canonical)),
                        ('false_comparator_sample', lambda: codec.recognition(b''.join(bad_raw_rows), observation, row, canonical)),
                        ('false_sampling_threshold', lambda: codec.window_threshold_record(bad_record, physical, cal, False))):
                        try:
                            action()
                        except (RuntimeError, ValueError):
                            mutation_checks.append({'id': label, 'rejected': True})
                        else:
                            raise RuntimeError('m4_eval_mutation_not_rejected:' + label)
                    mutation_done = True
            require(set(by_name) == expected_files and len(checked) == len(calibrated)+266, 'm4_eval_missing_or_extra_evaluation_files')
            for phase in ('Characterization', 'Candidate', 'Confirmation'):
                phase_rows = [record['corpus_id'] for record in study['index'] if record['phase'] == phase]
                if phase_rows:
                    require(phase_rows == [row['id'] for row in [target, *corpus['calibration_foils']]], 'm4_eval_calibration_corpus_order')
            require([record['corpus_id'] for record in study['index'] if record['phase'] == 'independent_Test'] ==
                    [row['id'] for row in [target, *corpus['independent_test_foils']]]
                    and [record['corpus_id'] for record in study['index'] if record['phase'] == 'historical_matrix'] ==
                    [row['id'] for row in corpus['historical_matrix']], 'm4_eval_test_or_historical_corpus_order')
            calibration = audit_calibration(cal, calibrated, study['evaluation_threshold'])
            if cal['proposed_threshold'] is not None:
                edit = cal['threshold_edit']
                require(edit['before'] == receiver_snapshots[1.] and edit['after'] == receiver_snapshots[cal['proposed_threshold']]
                        and codec.protected_receiver(edit['before']) == codec.protected_receiver(edit['after']) == receiver_baseline,
                        'm4_eval_threshold_edit_changed_other_receiver_parameters')
            accepted = binding['training_complete'] and calibration['confirmed']
            require(study['classifier_accepted_before_test'] is lock['classifier_accepted_before_test'] is accepted
                    and study['diagnostic_evaluation'] is lock['diagnostic_evaluation'] is (not accepted)
                    and study['source_training_complete'] is lock['training_complete'] is binding['training_complete']
                    and study['calibration_complete'] is lock['calibration_complete'] is calibration['confirmed'], 'm4_eval_false_classifier_acceptance')
            require(counts['TP'] + counts['FN'] == 1 and counts['FP'] + counts['TN'] == 256
                    and sum(historical[key] for key in ('TP', 'FP', 'FN', 'TN')) == 8, 'm4_eval_confusion_inventory_changed')
            summaries.append({'id': name, 'method': case['method'], 'role': case['role'],
                              'source_training_state': binding['training_state'], 'source_training_complete': binding['training_complete'],
                              'classifier_accepted_before_test': accepted, 'diagnostic_evaluation': not accepted,
                              'calibration': calibration, 'independent_counts': counts, 'historical_counts': historical,
                              'actual_windows': len(checked), 'actual_samples': len(checked)*30001,
                              'terminal_packet_extra_windows': sum(any(number > 4 for number in row['terminal_event_counts']) for row in checked),
                              'terminal_packet_loss_windows': sum(any(number < 4 for number in row['terminal_event_counts']) for row in checked),
                              'cold_target_replay_all_samples_equal': True})
        require(source_closure(source) == runtime['source_closure'], 'm4_eval_analysis_changed_sdk')
        result.update(analysis_complete=True, native_cases=12, conditions=summaries, mutation_checks=mutation_checks,
                      native_manifest_sha256=pointer['manifest']['sha256'], parent_native_manifest_sha256=inputs['native_manifest_sha256'],
                      parent_analysis_manifest_sha256=inputs['analysis_manifest_sha256'], prospective_corpus_sha256=inputs['corpus_sha256'],
                      actual_evaluation_windows=sum(row['actual_windows'] for row in summaries),
                      actual_samples=sum(row['actual_samples'] for row in summaries), figures_reviewed=False,
                      scope='All 11 imported outcomes and all prospective evaluation samples. Diagnostic outcomes remain separate; figures and the absolute-1e-5 main matrix are not accepted here.')
    except Exception:
        result['failure'] = traceback.format_exc()
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'output': str(output)}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
