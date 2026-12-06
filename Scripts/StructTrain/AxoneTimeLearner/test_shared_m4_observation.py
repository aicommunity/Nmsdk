"""Metadata/stream faults only. These fixtures instantiate no SDK components."""
import copy
import io
import json
import math
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import shared_m4_observation as m
from test_archived_axone_wiring import fixture as graph_fixture, resign

RECEIVERS = ['r1', 'r2']
TRIAL = dict(id='matrix_0', isi_s=[.001, .002, .002, .002], source_ticks=[1, 3, 5, 7])


def stream(native=True, missing_terminal=False):
    rows = [m.header(RECEIVERS, native)]
    for tick in range(10):
        source = float(tick in TRIAL['source_ticks'])
        row = [str(tick), str(tick/1000), str(source)]
        for receiver in RECEIVERS:
            terminals = [source]*4
            if missing_terminal and tick == 3:
                terminals[0] = 0.
            spike = float(receiver == 'r1' and tick == 8)
            row += [str(v) for v in terminals+[0., .1, -.1, .2, .2, spike]]
            if native:
                stimuli = [t/1000 for t in TRIAL['source_ticks'] if t <= tick][-2:]
                spikes = [.008] if receiver == 'r1' and tick >= 8 else []
                row += [str(spike), '.2', json.dumps(stimuli), json.dumps(spikes)]
        rows.append(row)
    return rows


def lines(rows, native=True):
    separator = '\t' if native else ','
    return io.StringIO(''.join(separator.join(row)+'\n' for row in rows))


def measured(rows=None, native=True):
    return m.samples(lines(stream(native) if rows is None else rows, native), RECEIVERS, end_tick=9,
                     frequency=1000, source_ticks=TRIAL['source_ticks'], native=native)


def semantic(model=None):
    model = model or dict(schema_version=1, nodes=[], bindings=[], caches=[])
    return dict(kind='semantic_model_identity', schema_version=1, valid=True, diagnostics=[],
                canonical_encoding='length-framed-utf8-binary64-v1', model=model, sha256=m.digest(model))


def joint(actual):
    return dict(kind='axone_arbor_readout_check', schema_version=1, capture_complete=True, reasons=[], samples=10,
                training_performed=False, classification_attested=False, tree_before=semantic(), tree_after=semantic(),
                stimulus=dict(frequency_hz=1000, end_tick=9, begin_s=0, end_s=.009, source_isi_s=TRIAL['isi_s'],
                              expected_source_ticks=TRIAL['source_ticks'], amplitude=1, pulse_width_s=.001, output_event_threshold=.5),
                source_events=actual['source_events'], receivers=[dict(id=r, model_before=semantic(), model_after=semantic(),
                    terminal_events=actual['receivers'][r]['terminal_events'], neuron_events=actual['receivers'][r]['neuron_events']) for r in RECEIVERS])


def native(actual, composites):
    pattern = m.digest(TRIAL['isi_s'])
    observations = []
    for r in RECEIVERS:
        observations.append(dict(receiver_id=r, complete=True, valid=True, sample_id=TRIAL['id'],
            label='target' if r == 'r1' else 'foil', pattern_sha256=pattern, samples=10,
            model_before=composites[r], model_after=composites[r], stimulus_times_s=actual['receivers'][r]['stimulus_times_s'],
            spike_times_s=actual['receivers'][r]['spike_times_s'], threshold_potential_path='$.LTZone.Potential',
            threshold_potential_class='SyntheticThreshold'))
    return dict(kind='axone_shared_m4_native_window', raw_samples='window.tsv', observations=observations)


class StreamFaults(unittest.TestCase):
    def test_native_rolling_histories_are_fully_accumulated(self):
        value = measured()
        self.assertEqual(value['samples'], 10)
        self.assertEqual(value['receivers']['r1']['stimulus_times_s'], [.001, .003, .005, .007])
        self.assertEqual(value['receivers']['r1']['spike_times_s'], [.008])

    def test_fresh_csv_uses_its_own_zero_based_header(self):
        value = measured(native=False)
        self.assertEqual(value['receivers']['r1']['neuron_events'][0]['onset_tick'], 8)
        self.assertNotIn('spike_times_s', value['receivers']['r1'])

    def test_terminal_loss_is_a_retained_physical_outcome(self):
        value = measured(stream(missing_terminal=True))
        self.assertEqual(value['receivers']['r1']['terminal_packet_counts_match'], [False, True, True, True])

    def test_missing_last_sample_is_not_zero_spikes(self):
        with self.assertRaisesRegex(ValueError, 'incomplete_window'):
            measured(stream()[:-1])

    def test_tick_gap(self):
        value = stream()
        value[4][0] = '4'
        with self.assertRaisesRegex(ValueError, 'row_shape_or_tick'):
            measured(value)

    def test_extra_sample(self):
        value = stream()
        value.append(list(value[-1]))
        value[-1][0], value[-1][1] = '10', '.01'
        with self.assertRaisesRegex(ValueError, 'extra_samples'):
            measured(value)

    def test_changed_clock(self):
        value = stream()
        value[4][1] = '.9'
        with self.assertRaisesRegex(ValueError, 'clock_or_source'):
            measured(value)

    def test_same_source_history_for_every_receiver(self):
        value = stream()
        value[2][29] = '[0.0005]'
        with self.assertRaisesRegex(ValueError, 'receiver_source_histories_disagree'):
            measured(value)

    def test_future_native_spike(self):
        value = stream()
        value[2][16] = '[0.9]'
        with self.assertRaisesRegex(ValueError, 'history_order_or_future'):
            measured(value)

    def test_repeated_history_timestamp(self):
        value = stream()
        value[2][16] = '[0.001,0.001]'
        with self.assertRaisesRegex(ValueError, 'history_order_or_future'):
            measured(value)

    def test_nonfinite_potential(self):
        value = stream()
        value[1][14] = 'nan'
        with self.assertRaisesRegex(ValueError, 'nonfinite_trace'):
            measured(value)

    def test_duplicate_header(self):
        value = stream()
        value[0][4] = value[0][3]
        with self.assertRaisesRegex(ValueError, 'header'):
            measured(value)

    def test_csv_and_tsv_ordinals_not_interchangeable(self):
        value = stream()
        value[0] = m.header(RECEIVERS, False)
        with self.assertRaisesRegex(ValueError, 'header'):
            measured(value)

    def test_actual_packet_not_replaced_by_declared_packet(self):
        value = stream()
        value[2][2] = '0'
        with self.assertRaisesRegex(ValueError, 'source_packet'):
            measured(value)


class ObservationFaults(unittest.TestCase):
    def setUp(self):
        self.actual = measured()
        self.joint = joint(self.actual)
        self.physics = self.check()
        self.native = native(self.actual, self.physics['composites'])
        self.targets = dict(r1=m.digest(TRIAL['isi_s']), r2='other_pattern')

    def check(self):
        return m.check_joint(self.joint, self.actual, TRIAL, RECEIVERS, end_tick=9, frequency=1000)

    def check_native(self):
        return m.check_native(self.native, self.actual, TRIAL, RECEIVERS, self.physics['composites'], 'window.tsv', self.targets)

    def test_complete_joint_and_native_documents(self):
        result, classes = self.check_native()
        self.assertTrue(all(r['correct'] for r in result))
        self.assertEqual(classes, ['SyntheticThreshold']*2)

    def test_reported_terminal_loss_matches_raw_negative(self):
        actual = measured(stream(missing_terminal=True))
        self.assertTrue(m.check_joint(joint(actual), actual, TRIAL, RECEIVERS, end_tick=9, frequency=1000))

    def test_forged_event_count(self):
        self.joint['receivers'][0]['terminal_events'] = [[]]*4
        with self.assertRaisesRegex(ValueError, 'joint_physical_events'):
            self.check()

    def test_changed_tree_even_with_valid_resigned_identity(self):
        self.joint['tree_after'] = semantic(dict(schema_version=1, nodes=['changed'], bindings=[], caches=[]))
        with self.assertRaisesRegex(ValueError, 'joint_tree_changed'):
            self.check()

    def test_numeric_schema_not_boolean(self):
        self.joint['schema_version'] = True
        with self.assertRaisesRegex(ValueError, 'joint_scope'):
            self.check()

    def test_changed_native_history(self):
        self.native['observations'][0]['spike_times_s'] = []
        with self.assertRaisesRegex(ValueError, 'native_raw_histories'):
            self.check_native()

    def test_label_not_allowed_to_choose_its_own_target(self):
        self.native['observations'][1]['label'] = 'target'
        with self.assertRaisesRegex(ValueError, 'native_observation'):
            self.check_native()

    def test_wrong_threshold_measurement_path(self):
        self.native['observations'][0]['threshold_potential_path'] = '$.Soma.Potential'
        with self.assertRaisesRegex(ValueError, 'native_threshold_source'):
            self.check_native()

    def test_model_hash_bound_to_tree_and_receiver(self):
        self.native['observations'][0]['model_before'] = self.native['observations'][0]['model_after'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'native_observation'):
            self.check_native()

    def test_foil_spike_outside_response_window_still_fails(self):
        self.assertFalse(m.classify([.1, .2, .3, .4], [.01], False)['correct'])

    def test_target_with_early_spike_and_hit_is_not_correct(self):
        result = m.classify([.1, .2, .3, .4], [.1, .45], True)
        self.assertTrue(result['hit'])
        self.assertFalse(result['correct'])

    def test_silent_target_is_a_negative_outcome(self):
        result = m.classify([.1, .2, .3, .4], [], True)
        self.assertFalse(result['correct'])
        self.assertFalse(result['hit'])

    def test_float_slack_does_not_become_a_sync_tolerance(self):
        self.assertTrue(m.classify([.1, .2, .3, .4], [.4-1e-16], True)['correct'])
        self.assertFalse(m.classify([.1, .2, .3, .4], [.4-1e-8], True)['correct'])


def archive_fixture():
    original = graph_fixture()
    document = ET.fromstring(original['graph']['native_xml'])
    root = document[0]
    nodes = original['graph']['identity']['model']['nodes']
    banks = [dict(synapses=n, resistance_ohm=86e6) for n in (2, 3, 4, 1)]
    roster = []

    def node(parent, parent_path, name, kind):
        path = parent_path+'.'+name
        element = ET.SubElement(parent.find('Components'), name, Class=kind)
        ET.SubElement(element, 'Parameters')
        ET.SubElement(element, 'State')
        ET.SubElement(element, 'Components')
        descriptor = dict(path=path, **{'class': kind}, child_order=[], aliases=[], parameters={})
        next(n for n in nodes if n['path'] == parent_path)['child_order'].append(name)
        nodes.append(descriptor)
        return path, element, descriptor

    def scalar(item, name, value, kind):
        path, element, descriptor = item
        text = struct.pack('>d', value).hex() if kind == 'binary64' else str(value)
        descriptor['parameters'][name] = dict(binding=False, data=dict(type=kind, value=text))
        ET.SubElement(element.find('Parameters'), name, Type='double' if kind == 'binary64' else 'int').text = str(value)

    for index, receiver_id in enumerate(RECEIVERS):
        name = 'Neuron' if index == 0 else 'Receiver2'
        receiver = node(root, '$', name, 'SyntheticReceiver')
        zone = node(receiver[1], receiver[0], 'LTZone', 'SyntheticThreshold')
        scalar(zone, 'Threshold', 1., 'binary64')
        paths = []
        for i, bank in enumerate(banks):
            membrane_name = 'Dendrite'+str(i+1)+'_1'
            membrane = node(receiver[1], receiver[0], membrane_name, 'SyntheticMembrane')
            scalar(membrane, 'NumExcitatorySynapses', bank['synapses'], 'signed_integer')
            for j in range(bank['synapses']):
                synapse = node(membrane[1], membrane[0], 'ExcSynapse'+str(j+1), 'SyntheticSynapse')
                scalar(synapse, 'Resistance', bank['resistance_ohm'], 'binary64')
            paths.append(dict(membrane=membrane_name))
        roster.append(dict(id=receiver_id, receiver=name, paths=paths))
    original.update(kind='axone_arbor_network_archive', classifier_attested=False, bindings=dict(receivers=roster))
    original['graph']['native_xml'] = ET.tostring(document, encoding='unicode')
    return resign(original), dict(recipients=2, receiving_banks=banks)


class ArchiveFaults(unittest.TestCase):
    def setUp(self):
        self.value, self.condition = archive_fixture()

    def test_receiving_Ns_Rs_and_threshold_read_from_archive(self):
        self.assertEqual(m.archive_profile(self.value, self.condition)['receivers'], 2)

    def test_declared_bank_cannot_replace_actual_Rs(self):
        self.condition['receiving_banks'][0]['resistance_ohm'] = 1.
        with self.assertRaisesRegex(ValueError, 'archive_Rs'):
            m.archive_profile(self.value, self.condition)

    def test_actual_Ns(self):
        self.condition['receiving_banks'][0]['synapses'] = 3
        with self.assertRaisesRegex(ValueError, 'archive_Ns'):
            m.archive_profile(self.value, self.condition)

    def test_missing_receiver_is_not_silently_excluded(self):
        self.value['bindings']['receivers'].pop()
        with self.assertRaisesRegex(ValueError, 'archive_receiver_roster'):
            m.archive_profile(resign(self.value), self.condition)

    def test_training_attestation_not_imported_from_passive_graph(self):
        self.value['training_attested'] = True
        with self.assertRaisesRegex(ValueError, 'final_archive_scope'):
            m.archive_profile(resign(self.value), self.condition)


def proposal_fixture(mode='relative', ordinal=1):
    def parameter(value):
        return dict(binding=False, data=dict(type='binary64', value=struct.pack('>d', value).hex()))

    model = dict(schema_version=1, nodes=[dict(path='$', **{'class': 'NModel'}, parameters={}),
                 dict(path='$.Axon', **{'class': 'NAxoneTreeChain'}, parameters={})], bindings=[], caches=[])
    for leaf in ('Leaf1', 'Leaf2'):
        model['nodes'].append(dict(path='$.Axon.'+leaf+'.Delay1', **{'class': 'NAxoneDelay'}, parameters=dict(DelayTime=parameter(.002))))
    condition = dict(search_mode=mode, axon=dict(editable_paths=['Leaf1.Delay1', 'Leaf2.Delay1']))
    before = semantic(model)
    candidate = copy.deepcopy(model)
    sign = 1 if ordinal == 1 else -1
    ticks = [40+sign, 40+(sign if mode == 'uniform' else -sign)]
    edits = []
    for i, tick in enumerate(ticks):
        value = tick/20000
        while math.floor(value*20000) < tick:
            value = math.nextafter(value, math.inf)
        candidate['nodes'][i+2]['parameters']['DelayTime'] = parameter(value)
        edits.append(dict(tree_relative_path=condition['axon']['editable_paths'][i], delay_s=value))
    design = dict(trials=[], criteria=[], require_correct_baseline=False, require_any_improvement=True,
                  maximum_samples=30001, maximum_recorded_events=200000, maximum_window_scalars=16000000,
                  maximum_total_samples=480016, edits=edits)
    return condition, dict(working_before=before), dict(design=design, working_before=before, candidate_at_rest=semantic(candidate))


class ProposalFaults(unittest.TestCase):
    def test_relative_tick_proposal(self):
        condition, search, journal = proposal_fixture()
        m.attempt_design(journal, 1, condition, search, [], [])

    def test_uniform_negative_tick_control(self):
        condition, search, journal = proposal_fixture('uniform', 2)
        m.attempt_design(journal, 2, condition, search, [], [])

    def test_uniform_does_not_replace_relative_move(self):
        condition, search, journal = proposal_fixture('uniform')
        condition['search_mode'] = 'relative'
        with self.assertRaisesRegex(ValueError, 'candidate_tick_proposal'):
            m.attempt_design(journal, 1, condition, search, [], [])

    def test_extra_non_delay_change_even_with_resigned_identity(self):
        condition, search, journal = proposal_fixture()
        model = copy.deepcopy(journal['candidate_at_rest']['model'])
        model['nodes'][0]['parameters']['Other'] = dict(binding=False, data=dict(type='signed_integer', value='1'))
        journal['candidate_at_rest'] = semantic(model)
        with self.assertRaisesRegex(ValueError, 'non_delay_physics_changed'):
            m.attempt_design(journal, 1, condition, search, [], [])

    def test_proposal_and_candidate_readback_disagree(self):
        condition, search, journal = proposal_fixture()
        journal['candidate_at_rest'] = copy.deepcopy(journal['working_before'])
        with self.assertRaisesRegex(ValueError, 'candidate_delay_readback'):
            m.attempt_design(journal, 1, condition, search, [], [])

    def test_change_to_baseline_policy(self):
        condition, search, journal = proposal_fixture()
        journal['design']['require_correct_baseline'] = True
        with self.assertRaisesRegex(ValueError, 'transaction_design'):
            m.attempt_design(journal, 1, condition, search, [], [])

    def test_changed_delay_target_path(self):
        condition, search, journal = proposal_fixture()
        journal['design']['edits'][0]['tree_relative_path'] = 'Leaf1.Delay2'
        with self.assertRaisesRegex(ValueError, 'candidate_paths'):
            m.attempt_design(journal, 1, condition, search, [], [])


if __name__ == '__main__':
    unittest.main()
