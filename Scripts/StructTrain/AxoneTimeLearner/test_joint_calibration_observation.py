"""Declared-grid fixtures and evidence mutations; no simulated neuron results."""
import copy
import math
import unittest

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import (
    audit_observation, audit_shared_window)
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256


def fixture(receiver='r1', begin=2.):
    q = dict(receiver_id=receiver, run_id='declared/Characterization/'+receiver, trial_id='window0',
             sample_id='declared_target', label='target', pattern_isi=[.002, .004],
             source_ticks=[2, 6], frequency_hz=1000, end_tick=12, soma_channels=4)
    stimuli = [begin+.002, begin+.006]
    spikes = [begin+.009]
    frames = []
    for tick in range(13):
        frames.append(dict(time=begin+tick/1000, stimulus=1 if tick in (2, 6) else 0,
            lt_output=1 if tick == 9 else 0, soma=[0., .1, .2, .3], lt_potential=.01*tick,
            stimulus_history=[v for i, v in enumerate(stimuli) if tick >= (2, 6)[i]],
            spike_history=spikes[:] if tick >= 9 else []))
    value = dict(kind='native_recognition_trial', schema_version=3,
        **{k:q[k] for k in ('run_id','trial_id','sample_id','label','pattern_isi')},
        pattern_hash=canonical_model_sha256(q['pattern_isi']), reset_policy='reset_per_trial',
        frequency_hz=1000, begin=begin, end=begin+.012, closed_at=begin+.012,
        maximum_samples=13, model_before='a'*64, model_after='a'*64,
        armed=True, complete=True, censored=False, valid=True, reason='window_closed',
        stimulus_onset=stimuli[0], stimulus_times=stimuli, spike_times=spikes,
        relative_stimulus_times=[v-stimuli[0] for v in stimuli],
        relative_spike_times=[v-stimuli[0] for v in spikes], spike_count=1, samples=frames,
        evaluation_verdict=None, soma_layout='full_physical_receiver',
        threshold_potential_source=dict(path='$.Neuron.LTZone.Potential',
            **{'class':'NPulseLTZoneCommon'}, sample_phase='native_after_children', units='model_units_SI_unverified'))
    return value, q


class JointObservationTests(unittest.TestCase):
    def test_reads_every_frame_without_mutating_input(self):
        value, q = fixture()
        before = copy.deepcopy(value)
        out = audit_observation(value, q)
        self.assertEqual(value, before)
        self.assertEqual((out['samples'], out['source_ticks'], out['output_onset_ticks']), (13, [2,6], [9]))
        self.assertEqual(out['observation_sha256'], canonical_model_sha256(before))
        self.assertFalse(out['classification_evaluated'])
        self.assertFalse(out['threshold_selected'])

    def test_keeps_independent_receiver_responses(self):
        a, qa = fixture('r1')
        b, qb = fixture('r2')
        b['spike_times'] = b['relative_spike_times'] = []
        b['spike_count'] = 0
        for frame in b['samples']:
            frame['spike_history'], frame['lt_output'] = [], 0
        out = audit_shared_window([a,b], [qa,qb])
        self.assertEqual(len(out['receivers']['r1']['native_spike_times']), 1)
        self.assertEqual(out['receivers']['r2']['native_spike_times'], [])
        self.assertFalse(out['physical_ownership_attested'])

    def test_shared_rosters_one_two_sixteen(self):
        for n in (1,2,16):
            pairs = [fixture('r'+str(i+1)) for i in range(n)]
            out = audit_shared_window([p[0] for p in pairs], [p[1] for p in pairs])
            self.assertEqual(len(out['receivers']), n)
            self.assertEqual(out['shared_samples'], 13)

    def test_reconstructs_events_after_native_buffer_truncation(self):
        value, q = fixture()
        for frame in value['samples'][6:]:
            frame['stimulus_history'] = frame['stimulus_history'][-1:]
        self.assertEqual(audit_observation(value,q)['native_stimulus_times'], value['stimulus_times'])

    def test_rejects_complete_flag_on_incomplete_grid(self):
        value, q = fixture()
        value['samples'].pop(7)
        with self.assertRaisesRegex(ValueError, 'sample_count'):
            audit_observation(value,q)

    def test_rejects_mutation_of_one_interior_sample(self):
        for key, bad in (('time',2.0069), ('lt_potential',math.nan), ('soma',[0,0]),
                         ('stimulus',.75), ('spike_history',[2.02])):
            with self.subTest(key=key):
                value, q = fixture()
                value['samples'][7][key] = bad
                with self.assertRaises(ValueError):
                    audit_observation(value,q)

    def test_rejects_wrong_declaration_even_if_metadata_is_self_consistent(self):
        for key, bad in (('sample_id','other'), ('label','foil'), ('run_id','other'),
                         ('pattern_isi',[.002,.005]), ('source_ticks',[2,7])):
            with self.subTest(key=key):
                value, q = fixture()
                q[key] = bad
                with self.assertRaises(ValueError):
                    audit_observation(value,q)

    def test_rejects_fake_event_summary(self):
        for key, bad in (('spike_times',[]), ('spike_count',0), ('relative_spike_times',[.008]),
                         ('stimulus_onset',2.003), ('stimulus_times',[2.002,2.007])):
            with self.subTest(key=key):
                value, q = fixture()
                value[key] = bad
                with self.assertRaises(ValueError):
                    audit_observation(value,q)

    def test_rejects_nonboolean_capture_flags_and_unexpected_fields(self):
        for key, bad in (('complete',1), ('valid',1), ('censored',0), ('evaluation_verdict','pass'),
                         ('unexpected','discarded'), ('model_after','b'*64)):
            with self.subTest(key=key):
                value, q = fixture()
                value[key] = bad
                with self.assertRaises(ValueError):
                    audit_observation(value,q)

    def test_rejects_missing_or_duplicate_receiver(self):
        a, q = fixture()
        for observations, requests in (([],[]), ([a],[q,q]), ([a,a],[q,q])):
            with self.assertRaises(ValueError):
                audit_shared_window(observations,requests)

    def test_rejects_individually_valid_windows_on_different_clocks(self):
        a, qa = fixture('r1')
        b, qb = fixture('r2', begin=3.)
        self.assertTrue(audit_observation(b,qb)['complete'])
        with self.assertRaisesRegex(ValueError, 'shared_clock'):
            audit_shared_window([a,b],[qa,qb])

    def test_rejects_malformed_threshold_descriptor(self):
        for key, bad in (('sample_phase','before_children'), ('path','foreign'), ('units','volts')):
            with self.subTest(key=key):
                value, q = fixture()
                value['threshold_potential_source'][key] = bad
                with self.assertRaisesRegex(ValueError, 'threshold_source'):
                    audit_observation(value,q)


if __name__ == '__main__':
    unittest.main()
