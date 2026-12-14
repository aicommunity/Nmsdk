"""Declared serialized evidence fixtures, not neuron simulation results."""
import copy
import unittest

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_series import audit_series
from Scripts.StructTrain.AxoneTimeLearner.test_joint_calibration_observation import fixture
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256


def series(n=2, state='NoMeasuredGap', distinct=False):
    trials = [dict(sample_id='target0',pattern_isi=[.002,.004],source_ticks=[2,6])]
    if distinct:
        trials.append(dict(sample_id='target1',pattern_isi=[.002,.005],source_ticks=[2,7]))
    trials.append(dict(sample_id='foil',pattern_isi=[.002,.006],source_ticks=[2,8]))
    recipients = [dict(receiver_id='r'+str(i+1),target_sample_id='target1' if distinct and i%2 else 'target0') for i in range(n)]
    declaration = dict(recipients=recipients,trials=trials,foil_sample_ids=['foil'],run_id='declared',
        frequency_hz=1000,end_tick=12,soma_channels=4,maximum_global_presentations=3*len(trials),
        response_anchor='last_stimulus',response_begin_offset=0.,response_end_offset=None,reject_target_outside_window=True)
    passes = 1 if state in ('NoMeasuredGap','BudgetExhausted') else 2 if state == 'CandidateRejected' else 3
    count = passes*len(trials)
    summary = dict(kind='axone_arbor_threshold_calibration',schema_version=1,run_id='declared',
        state='Finished',reason='',finished=True,requested_global_presentations=count,
        actual_global_presentations=count,completed_global_observations=count,
        maximum_global_presentations=3*len(trials),potentials_in_arbitrary_model_units=True,
        other_receivers_targets_used_for_primary_calibration=False,independent_test_performed=False,
        training_attested=False,full_P8_accepted=False,proposal_algorithm='nonspiking-native-ltz-bracket-v2',
        response_algorithm='post-anchor-target-whole-window-foil-v1',threshold_edits=[],journal=[],
        recipients=[dict(receiver_id=r['receiver_id'],target_sample_id=r['target_sample_id'],
            primary_calibration_samples=[r['target_sample_id'],'foil'],state=state,reason='',
            calibration_confirmed=state=='Confirmed',initial_threshold=1.,
            current_threshold=1. if state in ('NoMeasuredGap','BudgetExhausted') else .5) for r in recipients])
    windows = {}
    for ordinal in range(count):
        phase = ('Characterization','Candidate','Confirmation')[ordinal//len(trials)]
        trial = trials[ordinal%len(trials)]
        ref = phase+'_'+str(ordinal)
        values = []
        for r in recipients:
            value, request = fixture(r['receiver_id'],begin=2.+ordinal)
            value.update(run_id='declared/'+phase+'/'+r['receiver_id'],trial_id='window'+str(ordinal),
                sample_id=trial['sample_id'],label='target' if trial['sample_id']==r['target_sample_id'] else 'foil',
                pattern_isi=trial['pattern_isi'],pattern_hash=canonical_model_sha256(trial['pattern_isi']))
            begin = value['begin']
            times = [begin+tick/1000 for tick in trial['source_ticks']]
            value['stimulus_times'] = times
            value['stimulus_onset'] = times[0]
            value['relative_stimulus_times'] = [t-times[0] for t in times]
            hit = value['label']=='target' and phase!='Characterization'
            if state=='CandidateRejected' and phase=='Candidate' or state=='ConfirmationFailed' and phase=='Confirmation':
                hit = False
            value['spike_times'] = [begin+.009] if hit else []
            value['relative_spike_times'] = [t-times[0] for t in value['spike_times']]
            value['spike_count'] = int(hit)
            for tick, frame in enumerate(value['samples']):
                frame['stimulus'] = int(tick in trial['source_ticks'])
                frame['stimulus_history'] = [t for i,t in enumerate(times) if tick>=trial['source_ticks'][i]]
                frame['lt_output'] = int(hit and tick==9)
                frame['spike_history'] = value['spike_times'][:] if tick>=9 else []
            values.append(value)
        windows[ref] = values
        summary['journal'].append(dict(purpose=phase,ordinal=ordinal,sample_id=trial['sample_id'],
            thresholds=[1. if phase=='Characterization' or state in ('NoMeasuredGap','BudgetExhausted') else .5]*n,
            window_reference=ref,observation_sha256=[canonical_model_sha256(v) for v in values]))
    return summary,windows,declaration


class JointSeriesTests(unittest.TestCase):
    def test_reads_all_passes_one_two_sixteen_and_preserves_input(self):
        for n in (1,2,16):
            with self.subTest(n=n):
                summary,windows,decl = series(n,state='Confirmed')
                before = copy.deepcopy((summary,windows,decl))
                out = audit_series(summary,windows,decl)
                self.assertEqual((summary,windows,decl),before)
                self.assertEqual(out['windows'],6)
                self.assertEqual(out['full_frames_read'],6*n*13)
                self.assertTrue(all(r['response_checked'] for r in out['recipient_decisions'].values()))
                self.assertFalse(out['characterization_proposals_recomputed'])

    def test_preserves_negative_recipient_outcomes(self):
        for state in ('NoMeasuredGap','BudgetExhausted','CandidateRejected','ConfirmationFailed'):
            with self.subTest(state=state):
                s,w,d = series(state=state)
                out = audit_series(s,w,d)
                self.assertEqual(out['recipient_decisions']['r1']['reported_state'],state)
                self.assertFalse(out['classification_evaluated'])

    def test_rejects_missing_extra_and_aliased_windows(self):
        for mutation in ('missing','extra','aliased'):
            with self.subTest(mutation=mutation):
                s,w,d = series()
                if mutation=='missing':
                    del w[next(iter(w))]
                elif mutation=='extra':
                    w['extra'] = copy.deepcopy(next(iter(w.values())))
                else:
                    s['journal'][1]['window_reference'] = s['journal'][0]['window_reference']
                with self.assertRaisesRegex(ValueError,'series_window_roster'):
                    audit_series(s,w,d)

    def test_rejects_self_consistent_frame_mutation_with_old_journal_hash(self):
        s,w,d = series()
        w[next(iter(w))][0]['samples'][5]['soma'][0] = .123
        with self.assertRaisesRegex(ValueError,'series_observation_digest'):
            audit_series(s,w,d)

    def test_rejects_swapped_receiver_observations(self):
        s,w,d = series()
        values = w[next(iter(w))]
        values.reverse()
        with self.assertRaisesRegex(ValueError,'request_run_id'):
            audit_series(s,w,d)

    def test_other_receiver_target_is_excluded_from_primary_cal(self):
        s,w,d = series(state='Confirmed',distinct=True)
        out = audit_series(s,w,d)
        self.assertTrue(out['complete'])
        self.assertEqual(len(out['recipient_decisions']['r2']['phases']['Candidate']['observations']),2)
        s['recipients'][0]['primary_calibration_samples'].insert(1,'target1')
        with self.assertRaisesRegex(ValueError,'series_primary_projection'):
            audit_series(s,w,d)

    def test_rejects_confirmed_claim_without_observed_spikes(self):
        s,w,d = series(state='Confirmed')
        for entry in s['journal']:
            if entry['purpose']=='Confirmation':
                for value in w[entry['window_reference']]:
                    value['spike_times'],value['relative_spike_times'],value['spike_count'] = [],[],0
                    for frame in value['samples']:
                        frame['spike_history'],frame['lt_output'] = [],0
                entry['observation_sha256'] = [canonical_model_sha256(v) for v in w[entry['window_reference']]]
        with self.assertRaisesRegex(ValueError,'series_confirmation_decision'):
            audit_series(s,w,d)

    def test_rejects_incomplete_pass_and_wrong_response_contract(self):
        for mutation in ('count','phase','anchor','early_response'):
            with self.subTest(mutation=mutation):
                s,w,d = series(state='Confirmed')
                if mutation=='count':
                    s['completed_global_observations'] = 5
                elif mutation=='phase':
                    s['journal'][2]['purpose'] = 'Confirmation'
                elif mutation=='anchor':
                    d['response_anchor'] = 'first_stimulus'
                else:
                    d['response_begin_offset'] = .004
                with self.assertRaises(ValueError):
                    audit_series(s,w,d)


if __name__=='__main__':
    unittest.main()
