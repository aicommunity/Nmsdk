"""Streaming evidence reader for the declared shared-M4 engineering fixtures.

No simulation, threshold fitting, native replay, or training attestation.
Whole calibration histories and fresh passive readouts have different roles.
"""
import copy
import math
import re
import struct
import sys
from pathlib import Path

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.AxoneTimeLearner.archived_axone_wiring import strict_json, xml_graph

MAX_JSON = 32 * 1024**2
MAX_LINE = 1024**2
HEX64 = re.compile(r'[0-9a-f]{64}')


def need(condition, reason):
    if not condition:
        raise ValueError('shared_m4_observation_' + reason)


def after(a, b):
    return a > b + 32 * sys.float_info.epsilon * max(1., abs(a), abs(b))


def equal(a, b):
    return digest(a) == digest(b)


def finite(value):
    need(type(value) in (int, float) and math.isfinite(value), 'nonfinite_or_nonnumeric')
    return float(value)


def integer(value, expected=None):
    need(type(value) is int and value >= 0 and (expected is None or value == expected), 'integer')
    return value


def identity(value):
    need(value['kind'] == 'semantic_model_identity' and value['valid'] is True and value['diagnostics'] == [] and
         value['canonical_encoding'] == 'length-framed-utf8-binary64-v1' and type(value['schema_version']) is int and
         value['schema_version'] in (1, 2) and value['model']['schema_version'] == value['schema_version'] and
         digest(value['model']) == value['sha256'], 'identity')
    return value['sha256']


class Events:
    def __init__(self):
        self.values = []
        self.high = False

    def add(self, tick, value):
        if value > .5:
            if not self.high:
                self.values.append(dict(onset_tick=tick, end_tick=tick+1, peak=value, right_censored=False))
            else:
                self.values[-1]['peak'] = max(self.values[-1]['peak'], value)
            self.high = True
        elif self.high:
            self.values[-1]['end_tick'] = tick
            self.high = False

    def close(self, samples):
        if self.high:
            self.values[-1].update(end_tick=samples, right_censored=True)
        return self.values


class History:
    def __init__(self):
        self.watermark = None
        self.values = []

    def add(self, frame, time):
        need(type(frame) is list and len(frame) <= 30001, 'history_shape')
        previous = None
        for value in frame:
            value = finite(value)
            need(value >= 0 and not after(value, time) and (previous is None or value > previous), 'history_order_or_future')
            previous = value
            if self.watermark is None or value > self.watermark:
                self.values.append(value)
        if previous is not None:
            need(self.watermark is None or not after(self.watermark, previous), 'history_clock_reversed')
            self.watermark = previous
        need(len(self.values) <= 30001, 'history_event_limit')


def header(receivers, native):
    result = ['tick', 'time', 'source']
    for receiver in receivers:
        offset = 1 if native else 0
        result += [receiver + '_terminal' + str(i+offset) for i in range(4)]
        result += [receiver + '_soma' + str(i+offset) for i in range(4)]
        result += [receiver + '_decision', receiver + '_output']
        if native:
            result += [receiver + '_lt_output', receiver + '_threshold_potential',
                       receiver + '_source_history_json', receiver + '_spike_history_json']
    return result


def samples(lines, receivers, *, end_tick, frequency, source_ticks, native):
    """Consume one stream, retaining events and watermarks rather than frames."""
    expected = header(receivers, native)
    separator = '\t' if native else ','
    lines = iter(lines)
    first = next(lines, '')
    need(first.rstrip('\r\n').split(separator) == expected, 'header')
    source = Events()
    rows = {r: dict(terminals=[Events() for _ in range(4)], output=Events(), lt=Events(),
                    source_history=History(), spike_history=History()) for r in receivers}
    count = 0
    stride = 14 if native else 10
    for line in lines:
        need(len(line) <= MAX_LINE and line.endswith('\n'), 'line_extent')
        cells = line.rstrip('\r\n').split(separator)
        need(len(cells) == len(expected) and re.fullmatch(r'[0-9]+', cells[0]) is not None and int(cells[0]) == count, 'row_shape_or_tick')
        need(count <= end_tick, 'extra_samples')
        time, signal = float(cells[1]), float(cells[2])
        need(math.isfinite(time) and abs(time-count/frequency) <= 1e-10 and signal in (0., 1.), 'clock_or_source')
        source.add(count, signal)
        shared_source_frame = None
        for index, receiver in enumerate(receivers):
            values = cells[3+index*stride:3+(index+1)*stride]
            numbers = [float(v) for v in values[:12 if native else 10]]
            need(all(math.isfinite(v) for v in numbers), 'nonfinite_trace')
            row = rows[receiver]
            for i, event in enumerate(row['terminals']):
                event.add(count, numbers[i])
            row['output'].add(count, numbers[9])
            if native:
                row['lt'].add(count, numbers[10])
                source_frame, spike_frame = strict_json(values[12]), strict_json(values[13])
                if shared_source_frame is None:
                    shared_source_frame = source_frame
                need(source_frame == shared_source_frame, 'receiver_source_histories_disagree')
                row['source_history'].add(source_frame, time)
                row['spike_history'].add(spike_frame, time)
        count += 1
    need(count == end_tick+1, 'incomplete_window')
    actual_source = source.close(count)
    need([e['onset_tick'] for e in actual_source] == source_ticks and not source.high, 'source_packet')
    recipients = {}
    for receiver, value in rows.items():
        terminals = [v.close(count) for v in value['terminals']]
        recipients[receiver] = dict(terminal_events=terminals, neuron_events=value['output'].close(count),
                                    terminal_packet_counts_match=[len(v) == len(source_ticks) for v in terminals])
        if native:
            stimuli = value['source_history'].values
            need(len(stimuli) == len(source_ticks) and all(abs(v-t/frequency) <= 1/frequency+1e-12 for v, t in zip(stimuli, source_ticks)),
                 'source_native_history_packet')
            recipients[receiver].update(stimulus_times_s=stimuli, spike_times_s=value['spike_history'].values,
                                       lt_events=value['lt'].close(count))
    return dict(samples=count, source_events=actual_source, receivers=recipients)


def classify(stimuli, spikes, target):
    need(len(stimuli) == 4, 'four_native_stimuli')
    begin, end = stimuli[-1], stimuli[-1] + .1
    early = sum(after(begin, value) for value in spikes)
    late = sum(after(value, end) for value in spikes)
    inside = len(spikes)-early-late
    hit = inside > 0 if target else bool(spikes)
    return dict(correct=hit and early == late == 0 if target else not hit, hit=hit, early=early, inside=inside, late=late,
                response_begin_s=begin, response_end_s=end)


def check_joint(value, actual, trial, receivers, *, end_tick, frequency):
    need(value['kind'] == 'axone_arbor_readout_check' and type(value['schema_version']) is int and value['schema_version'] == 1 and value['capture_complete'] is True and
         value['reasons'] == [] and value['training_performed'] is False and value['classification_attested'] is False, 'joint_scope')
    integer(value['samples'], end_tick+1)
    stimulus = value['stimulus']
    need(stimulus['frequency_hz'] == frequency and stimulus['end_tick'] == end_tick and stimulus['begin_s'] == 0 and
         abs(stimulus['end_s']-end_tick/frequency) <= 1e-12 and stimulus['source_isi_s'] == trial['isi_s'] and
         stimulus['expected_source_ticks'] == trial['source_ticks'] and stimulus['amplitude'] == 1 and
         stimulus['pulse_width_s'] == .001 and stimulus['output_event_threshold'] == .5, 'joint_stimulus')
    need(equal(value['source_events'], actual['source_events']), 'joint_source_events')
    need(all(abs((e['end_tick']-e['onset_tick'])/frequency-.001) <= 2/frequency+1e-12 for e in actual['source_events']),
         'source_pulse_width')
    need([r['id'] for r in value['receivers']] == receivers, 'joint_receiver_order')
    tree = identity(value['tree_before'])
    need(value['tree_before'] == value['tree_after'], 'joint_tree_changed')
    composites, receiver_hashes = {}, []
    for row in value['receivers']:
        receiver = row['id']
        before = identity(row['model_before'])
        need(row['model_before'] == row['model_after'], 'joint_receiver_changed')
        need(equal(row['terminal_events'], actual['receivers'][receiver]['terminal_events']) and
             equal(row['neuron_events'], actual['receivers'][receiver]['neuron_events']), 'joint_physical_events')
        composites[receiver] = digest(dict(tree=tree, receiver=before, frequency_hz=frequency))
        receiver_hashes.append(before)
    return dict(tree=tree, receivers=receiver_hashes, composites=composites)


def check_native(value, actual, trial, receivers, composite, filename, target_hashes):
    need(value['kind'] == 'axone_shared_m4_native_window' and value['raw_samples'] == filename and
         [r['receiver_id'] for r in value['observations']] == receivers, 'native_window_scope')
    pattern = digest(trial['isi_s'])
    classifications = []
    classes = []
    for receiver, observation in zip(receivers, value['observations']):
        raw = actual['receivers'][receiver]
        target = pattern == target_hashes[receiver]
        need(observation['complete'] is True and observation['valid'] is True and observation['sample_id'] == trial['id'] and
             observation['label'] == ('target' if target else 'foil') and observation['pattern_sha256'] == pattern and
             observation['samples'] == actual['samples'] and observation['model_before'] == observation['model_after'] == composite[receiver],
             'native_observation')
        need(equal(observation['stimulus_times_s'], raw['stimulus_times_s']) and equal(observation['spike_times_s'], raw['spike_times_s']),
             'native_raw_histories')
        need(observation['threshold_potential_path'] == '$.LTZone.Potential' and type(observation['threshold_potential_class']) is str and
             bool(observation['threshold_potential_class']), 'native_threshold_source')
        classes.append(observation['threshold_potential_class'])
        classifications.append(dict(receiver=receiver, trial=trial['id'], label=observation['label'], pattern_sha256=pattern,
                                    complete=True, samples=actual['samples'], model_sha256=composite[receiver],
                                    stimulus_times_s=raw['stimulus_times_s'], spike_times_s=raw['spike_times_s'],
                                    **classify(raw['stimulus_times_s'], raw['spike_times_s'], target)))
    return classifications, classes


def read_json(path):
    need(0 < path.stat().st_size <= MAX_JSON, 'json_extent')
    return strict_json(path.read_bytes())


def archive_profile(value, condition):
    need(value['kind'] == 'axone_arbor_network_archive' and type(value['schema_version']) is int and value['schema_version'] == 1 and value['dynamic_checkpoint'] is False and
         value['training_attested'] is False and value['classifier_attested'] is False and
         digest({k: v for k, v in value.items() if k != 'sha256'}) == value['sha256'], 'final_archive_scope')
    graph = value['graph']
    identity(graph['identity'])
    nodes = {n['path']: n for n in graph['identity']['model']['nodes']}
    need(len(nodes) == len(graph['identity']['model']['nodes']), 'duplicate_archive_node')
    xml, _ = xml_graph(graph, nodes)
    roster = value['bindings']['receivers']
    need([r['id'] for r in roster] == ['r'+str(i+1) for i in range(condition['recipients'])], 'archive_receiver_roster')

    def parameter(path, name, kind):
        declaration = nodes[path]['parameters'][name]
        need(declaration['binding'] is False and declaration['data']['type'] == kind, 'archive_parameter_binding')
        matches = [f for section in ('Parameters', 'State') for s in xml[path].findall(section) for f in s.findall(name)]
        need(len(matches) == 1 and not list(matches[0]), 'archive_xml_parameter')
        text = matches[0].text or ''
        typed = declaration['data']['value']
        if kind == 'signed_integer':
            need(matches[0].get('Type') == 'int' and text == typed, 'archive_integer_parameter')
            return int(typed)
        need(kind == 'binary64' and matches[0].get('Type') == 'double' and re.fullmatch(r'[0-9a-f]{16}', typed) is not None,
             'archive_float_parameter')
        result = struct.unpack('>d', bytes.fromhex(typed))[0]
        need(math.isfinite(result) and float(text) == result, 'archive_float_parameter')
        return result

    classes = []
    for receiver in roster:
        prefix = '$.' + receiver['receiver']
        need(len(receiver['paths']) == 4, 'archive_four_paths')
        zone = prefix + '.LTZone'
        need(parameter(zone, 'Threshold', 'binary64') == 1., 'archive_threshold')
        classes.append(nodes[zone]['class'])
        for path, bank in zip(receiver['paths'], condition['receiving_banks']):
            membrane = prefix + '.' + path['membrane']
            count = parameter(membrane, 'NumExcitatorySynapses', 'signed_integer')
            need(count == bank['synapses'], 'archive_Ns')
            actual = [n for n in nodes[membrane]['child_order'] if n.startswith('ExcSynapse')]
            need(actual == ['ExcSynapse'+str(i+1) for i in range(count)], 'archive_bank_members')
            for synapse in actual:
                need(parameter(membrane+'.'+synapse, 'Resistance', 'binary64') == bank['resistance_ohm'], 'archive_Rs')
    return dict(identity=graph['identity'], threshold_classes=classes, receivers=len(roster))


def design(condition, search, receivers):
    value = search['design']
    need(digest(value) == search['design_sha256'], 'search_design_digest')
    trials = [dict(t, end_tick=30000) for t in condition['trials']]
    criteria = [dict(receiver_id=r, target_pattern_sha256=digest(condition['trials'][i % 8]['isi_s']), anchor='last_stimulus',
                     begin_offset_s=0., end_offset_s=.1, reject_target_outside_window=True) for i, r in enumerate(receivers)]
    need(value['mode'] == ('relative_pairs' if condition['search_mode'] == 'relative' else 'uniform_shift_control') and
         value['step_ticks'] == [1] and value['maximum_candidates'] == 2 and value['maximum_commits'] == 1 and
         value['maximum_total_samples'] == 960032 and value['samples_reserved_per_attempt'] == 480016 and
         value['maximum_samples_per_window'] == 30001 and value['maximum_recorded_events'] == 200000 and
         value['maximum_window_scalars'] == 16000000 and equal(value['trials'], trials) and equal(value['criteria'], criteria), 'search_design')
    paths = value['paths']
    need(len(paths) == 2 and [p['tree_relative_path'] for p in paths] == condition['axon']['editable_paths'] and
         all(p['minimum_ticks'] == 1 and p['maximum_ticks'] == 12000 and p['initial_ticks'] == 40 for p in paths), 'search_paths')
    return trials, criteria


def attempt_design(journal, ordinal, condition, search, trials, criteria):
    value = journal['design']
    need(equal(value['trials'], trials) and equal(value['criteria'], criteria) and value['require_correct_baseline'] is False and
         value['require_any_improvement'] is True and value['maximum_samples'] == 30001 and value['maximum_recorded_events'] == 200000 and
         value['maximum_window_scalars'] == 16000000 and value['maximum_total_samples'] == 480016, 'transaction_design')
    edits = value['edits']
    need(len(edits) == 2 and [e['tree_relative_path'] for e in edits] == condition['axon']['editable_paths'], 'candidate_paths')
    sign = 1 if ordinal == 1 else -1
    ticks = [40+sign, 40+(sign if condition['search_mode'] == 'uniform' else -sign)]
    for edit, tick in zip(edits, ticks):
        value = finite(edit['delay_s'])
        need(math.floor(value*20000) == tick and abs(value-tick/20000) <= 2*sys.float_info.epsilon, 'candidate_tick_proposal')
    before, candidate = journal['working_before'], journal['candidate_at_rest']
    identity(before)
    identity(candidate)
    need(equal(before, search['working_before']), 'transaction_working_identity')
    before_model, candidate_model = copy.deepcopy(before['model']), copy.deepcopy(candidate['model'])
    trees = [n['path'] for n in before_model['nodes'] if n['class'] == 'NAxoneTreeChain']
    need(len(trees) == 1, 'one_source_tree')
    paths = {trees[0]+'.'+e['tree_relative_path']: e['delay_s'] for e in edits}
    for model, proposed in ((before_model, False), (candidate_model, True)):
        seen = set()
        for node in model['nodes']:
            if node['path'] in paths:
                parameter = node['parameters'].pop('DelayTime')
                need(parameter['binding'] is False and parameter['data']['type'] == 'binary64', 'candidate_delay_parameter')
                value = struct.unpack('>d', bytes.fromhex(parameter['data']['value']))[0]
                need(value == (paths[node['path']] if proposed else .002), 'candidate_delay_readback')
                seen.add(node['path'])
        need(seen == set(paths), 'candidate_delay_inventory')
    need(equal(before_model, candidate_model), 'non_delay_physics_changed')


def audit_case(directory, condition):
    """All files of one condition. Invoke only in a bounded server worker."""
    directory = Path(directory).resolve(strict=True)
    need(condition['kind'] == 'axone_shared_m4_engineering_condition' and type(condition['schema_version']) is int and condition['schema_version'] == 1 and condition['M'] == 4 and
         condition['frequency_hz'] == 20000 and condition['end_tick'] == 30000 and
         condition['recipients'] in (2, 4, 8, 16), 'condition_scope')
    for flag in ('classification_attested', 'full_P8_accepted', 'independent_Cal_Test_performed', 'private_training_performed', 'axonal_synapses_trained'):
        need(condition[flag] is False, 'condition_attestation')
    trials = condition['trials']
    need(len(trials) == 8 and len({t['id'] for t in trials}) == 8 and all(re.fullmatch(r'[A-Za-z0-9_-]+', t['id']) and
         t['split'] == 'calibration' and len(t['isi_s']) == len(t['source_ticks']) == 4 for t in trials), 'eight_whole_packets')
    files = {}
    for path in directory.iterdir():
        need(len(files) < 128 and path.is_file() and not path.is_symlink() and not path.is_junction(), 'artifact_inventory')
        files[path.name] = path
    need(sum(p.stat().st_size for p in files.values()) <= condition['maximum_primary_bytes'], 'primary_byte_limit')
    used = set()

    def document(name):
        need(name in files and name not in used, 'missing_or_reused_artifact:'+name)
        used.add(name)
        return read_json(files[name])

    def raw_window(name, trial, native):
        need(name in files and name not in used, 'missing_or_reused_raw:'+name)
        used.add(name)
        with files[name].open('r', encoding='ascii', newline='') as stream:
            return samples(stream, receivers, end_tick=30000, frequency=20000, source_ticks=trial['source_ticks'], native=native)

    need(equal(document('shared-m4-condition.json'), condition), 'captured_condition')
    banks = document('shared-m4-banks-before.json')
    summary = document('shared-m4-summary.json')
    receivers = ['r'+str(i+1) for i in range(condition['recipients'])]
    expected_banks = [dict(receiver_id=r, banks=condition['receiving_banks']) for r in receivers]
    need(equal(banks, expected_banks) and equal(summary['receiving_banks'], banks), 'receiving_banks')
    need(summary['kind'] == 'axone_shared_m4_engineering_observation' and summary['complete'] is True and equal(summary['condition'], condition), 'summary_scope')
    for flag in ('independent_training_replicates', 'independent_Cal_Test_performed', 'classification_attested', 'full_P8_accepted'):
        need(summary[flag] is False, 'summary_attestation')
    search = summary['search']
    need(search['kind'] == 'axone_arbor_shared_training' and search['run_id'] == condition['id'] and
         search['algorithm'] == 'managed_first_improvement_native_correct_pairs' and search['physics'] == 'phenomenological_DelayTime', 'search_scope')
    for flag in ('training_attested', 'classification_attested', 'full_P8_accepted', 'independent_test_evaluated', 'working_root_calculated',
                 'working_root_reset', 'local_STDP_attested'):
        need(search[flag] is False, 'search_attestation')
    need(search['fresh_live_joint_readout_required'] is True and search['independent_Cal_Test_required'] is True, 'search_followup')
    attempts = integer(search['attempts'])
    commits = integer(search['commits'])
    need(1 <= attempts <= 2 and commits <= 1 and search['state'] in ('CandidateBudgetExhausted', 'CommitBudgetExhausted'), 'search_terminal_state')
    need(search['reserved_samples'] == search['observed_sample_callbacks'] == attempts*480016 and
         summary['calibration_windows'] == 16*attempts and summary['fresh_live_windows'] == 8, 'sample_accounting')
    targets = {r: digest(trials[i % 8]['isi_s']) for i, r in enumerate(receivers)}
    expected_trials, criteria = design(condition, search, receivers)
    identity(search['working_before'])
    identity(search['working_after'])
    need(len(search['attempts_summary']) == attempts, 'attempt_summaries')
    windows, losses, committed = 0, 0, 0
    last_physics = None
    threshold_classes = None
    for ordinal in range(1, attempts+1):
        journal = document('shared-m4-attempt'+str(ordinal)+'.json')
        need(journal['kind'] == 'axone_shared_delay_transaction' and type(journal['schema_version']) is int and journal['schema_version'] == 1 and journal['candidate_quality_evaluated'] is True and
             journal['decision_basis'] == 'native_spike_histories' and digest(journal['design']) == journal['design_sha256'], 'attempt_scope')
        attempt_design(journal, ordinal, condition, search, expected_trials, criteria)
        phase_values, phase_physics = {}, {}
        for phase in ('baseline', 'candidate'):
            classified = []
            physics = None
            for trial in trials:
                prefix = 'attempt'+str(ordinal)+'_'+phase+'_'+trial['id']
                raw = raw_window(prefix+'.tsv', trial, True)
                joint = document(prefix+'.json')
                current = check_joint(joint, raw, trial, receivers, end_tick=30000, frequency=20000)
                if physics is None:
                    physics = current
                need(current == physics, 'matrix_physics_changed')
                observations = document(prefix+'-native-observations.json')
                result, classes = check_native(observations, raw, trial, receivers, current['composites'], prefix+'.tsv', targets)
                if threshold_classes is None:
                    threshold_classes = classes
                need(classes == threshold_classes, 'threshold_class_changed')
                classified.extend(result)
                losses += sum(not complete for r in raw['receivers'].values() for complete in r['terminal_packet_counts_match'])
                windows += 1
            need(equal(journal[phase], classified), 'attempt_classification_matrix')
            phase_values[phase] = classified
            phase_physics[phase] = physics
        before, candidate = phase_values['baseline'], phase_values['candidate']
        nonregression = all(not a['correct'] or b['correct'] for a, b in zip(before, candidate))
        improved = any(not a['correct'] and b['correct'] for a, b in zip(before, candidate))
        accepted = nonregression and improved
        need(journal['baseline_all_correct'] is all(r['correct'] for r in before) and journal['no_previously_correct_trial_lost'] is nonregression and
             journal['any_trial_improved'] is improved and journal['physical_commit_performed'] is accepted, 'quality_decision')
        need(journal['state'] == ('Committed' if accepted else 'Rejected'), 'transaction_state')
        row = search['attempts_summary'][ordinal-1]
        need(row['ordinal'] == ordinal and row['state'] == journal['state'] and row['committed'] is accepted and
             row['baseline_correct'] == sum(r['correct'] for r in before) and row['candidate_correct'] == sum(r['correct'] for r in candidate) and
             row['design_sha256'] == journal['design_sha256'], 'attempt_summary')
        committed += int(accepted)
        need(not accepted or ordinal == attempts, 'search_continued_after_commit')
        last_physics = phase_physics['candidate' if accepted else 'baseline']
        if ordinal == attempts:
            need(equal(search['working_after'], journal['candidate_at_rest'] if accepted else journal['working_before']), 'chosen_live_identity')
    need(committed == commits, 'commit_count')
    for trial in trials:
        prefix = 'fresh_'+trial['id']
        raw = raw_window(prefix+'.csv', trial, False)
        joint = document(prefix+'.json')
        current = check_joint(joint, raw, trial, receivers, end_tick=30000, frequency=20000)
        need(current == last_physics, 'fresh_live_physics_changed')
        losses += sum(not complete for r in raw['receivers'].values() for complete in r['terminal_packet_counts_match'])
        windows += 1
    archive = archive_profile(document('shared-m4-final-archive.json'), condition)
    need(archive['threshold_classes'] == threshold_classes and equal(archive['identity'], search['working_after']), 'final_live_archive')
    need(set(files) == used and windows == 16*attempts+8 and windows*30001 <= condition['maximum_total_native_samples'], 'whole_case_inventory')
    return dict(kind='axone_shared_m4_data_audit', complete=True, condition_id=condition['id'], artifact_files=len(files),
                root_windows=windows, root_samples=windows*30001, receiver_window_observations=condition['recipients']*windows,
                calibration_windows=16*attempts, fresh_live_windows=8, search_attempts=attempts, accepted_delay_commits=commits,
                native_history_receiver_windows=condition['recipients']*16*attempts,
                fresh_passive_receiver_windows=condition['recipients']*8,
                receiver_terminal_path_windows_with_different_pulse_count=losses, models_executed_by_reader=False,
                private_training_attested=False, independent_Cal_Test_performed=False, classification_attested=False, full_P8_accepted=False)
