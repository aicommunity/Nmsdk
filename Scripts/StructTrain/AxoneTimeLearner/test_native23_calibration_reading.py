"""Composition fixtures: serialized signals and images, never neuron simulations."""
import copy
import struct
import unittest

from Scripts.StructTrain.AxoneTimeLearner.native23_calibration_reading import (
    EMPTY_GUARDS, MUTATION, SCALES, audit_native_cal_case, audit_threshold_edits, native_design)
from Scripts.StructTrain.AxoneTimeLearner.test_joint_calibration_observation import fixture
from Scripts.StructTrain.AxoneTimeLearner.test_joint_calibration_series import series
from Scripts.StructTrain.AxoneTimeLearner.test_native_threshold_proposal_reading import golden
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def files(n=1):
    declaration = native_design(n)
    summary, _, _ = series(n=n, state='NoMeasuredGap')
    summary['run_id'] = declaration['run_id']
    out = {}
    observations = [[] for _ in range(n)]
    for ordinal, trial in enumerate(declaration['trials']):
        values = []
        begin = ordinal*.301
        times = [begin+t/2000 for t in trial['source_ticks']]
        for index in range(n):
            value, _ = fixture('r'+str(index+1), begin=begin)
            value.update(run_id=declaration['run_id']+'/Characterization/r'+str(index+1),
                trial_id='window'+str(ordinal), sample_id=trial['sample_id'], label='target' if ordinal == 0 else 'foil',
                pattern_isi=trial['pattern_isi'], pattern_hash=digest(trial['pattern_isi']),
                frequency_hz=2000, maximum_samples=601, begin=begin, end=begin+.3, closed_at=begin+.3,
                stimulus_times=times, stimulus_onset=times[0], relative_stimulus_times=[t-times[0] for t in times],
                spike_times=[], relative_spike_times=[], spike_count=0)
            value['samples'] = [dict(time=begin+tick/2000, stimulus=int(tick in trial['source_ticks']),
                lt_output=0., soma=[0.]*4, stimulus_history=[t for j,t in enumerate(times) if tick >= trial['source_ticks'][j]],
                spike_history=[], lt_potential=(.4 if tick >= 180 else .1) if ordinal == 0 else .6) for tick in range(601)]
            values.append(value)
            observations[index].append(value)
        ref = 'Characterization_'+str(ordinal)
        out['joint-cal-'+ref+'.json'] = values
        summary['journal'][ordinal].update(sample_id=trial['sample_id'], window_reference=ref,
                                           observation_sha256=[digest(v) for v in values])
    for index, row in enumerate(summary['recipients']):
        row['primary_calibration_samples'] = ['target0', 'cal_foil']
        row['proposal'] = golden(observations[index], dict(training_pattern_hash=digest([.01,.08]),
            minimum_threshold=1e-9,maximum_threshold=1.),target=.4,foil=.6,early=.1,
            threshold=None,status='no_measured_gap')
    out['joint-calibration-summary.json'] = summary
    return out


def image(threshold=1., gain=2.):
    scalar = lambda x: dict(binding=False,data=dict(type='binary64',value=struct.pack('>d',x).hex()))
    model = dict(schema_version=1,nodes=[dict(path='$',parameters={'FeedbackGain':scalar(gain)}),
                                       dict(path='$.LTZone',parameters={'Threshold':scalar(threshold)})])
    return dict(valid=True,diagnostics=[],model=model,sha256=digest(model))


def changed_case():
    before, after = image(), image(.5)
    recipient = dict(receiver_id='r1',state='Confirmed',initial_threshold=1.,current_threshold=.5,proposal={'threshold':.5})
    edit = dict(receiver_id='r1',before=before,after=after,initial_threshold=1.,proposed_threshold=.5,
                only_parameter='LTZone.Threshold')
    summary = dict(recipients=[recipient],threshold_edits=[edit])
    windows = [dict(receivers={'r1':dict(model_sha256=i['sha256'])}) for i in [before,before,after,after,after,after]]
    return summary,windows


class Native23CalCompositionTests(unittest.TestCase):
    def audit(self, name, data):
        return audit_native_cal_case(name, list(data), data.__getitem__)

    def test_static_engineering_design_is_independent_of_observations(self):
        d = native_design(16)
        self.assertEqual((d['frequency_hz'],d['end_tick'],d['soma_channels']), (2000,600,4))
        self.assertEqual(d['trials'][1]['pattern_isi'], [.01,.1])
        self.assertTrue(all(r['minimum_threshold']==1e-9 and r['maximum_threshold']==1. for r in d['recipients']))

    def test_complete_negative_series_one_two_sixteen_preserves_native_input(self):
        for n in (1,2,16):
            name = next(k for k,v in SCALES.items() if v==n)
            data = files(n);before = copy.deepcopy(data)
            result = self.audit(name,data)
            self.assertEqual(data,before)
            self.assertEqual(result['full_frames_read'],2*n*601)
            self.assertTrue(result['characterization_proposals_recomputed'])
            self.assertFalse(result['physical_ownership_attested'])
            self.assertTrue(all(d['reported_state']=='NoMeasuredGap' for d in result['recipient_decisions'].values()))

    def test_guard_only_is_not_a_calibration(self):
        for name in EMPTY_GUARDS:
            result = self.audit(name,{})
            self.assertFalse(result['calibration_series_read'])
            self.assertTrue(result['guard_outcome_requires_separate_cpp_junit'])
            with self.assertRaises(ValueError):
                self.audit(name,{'invented.json':{}})

    def test_mutated_load_case_reads_two_original_windows_without_fabricated_summary(self):
        data = files(2);del data['joint-calibration-summary.json']
        value = self.audit(MUTATION,data)
        self.assertEqual(value['full_frames_read'],2*2*601)
        self.assertFalse(value['mutated_load_copy_persisted'])
        self.assertFalse(value['calibration_series_read'])

    def test_scale_and_mutation_require_their_exact_file_rosters(self):
        name = next(iter(SCALES))
        for mode in ('missing','extra','mutation_summary'):
            data = files(1)
            if mode=='missing':del data['joint-cal-Characterization_1.json']
            elif mode=='extra':data['unexpected.json']={}
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                self.audit(MUTATION if mode=='mutation_summary' else name,data)

    def test_wrong_recipient_count_input_packet_or_foil_label_reject(self):
        name = next(iter(SCALES))
        data = files(2)
        with self.assertRaises(ValueError):
            self.audit(name,data)
        for field,value in (('pattern_isi',[.01,.09]),('label','target')):
            data = files(1);data['joint-cal-Characterization_1.json'][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.audit(name,data)

    def test_native_initial_profile_cannot_be_substituted(self):
        data = files();data['joint-calibration-summary.json']['recipients'][0]['initial_threshold']=2.
        with self.assertRaises(ValueError):
            self.audit(next(iter(SCALES)),data)

    def test_full_frame_mutation_cannot_hide_behind_old_journal_hash(self):
        data = files();data['joint-cal-Characterization_0.json'][0]['samples'][50]['soma'][0]=.123
        with self.assertRaises(ValueError):
            self.audit(next(iter(SCALES)),data)

    def test_actual_threshold_only_edit_is_bound_to_all_observation_models(self):
        summary,windows = changed_case()
        value = audit_threshold_edits(summary,windows)
        self.assertEqual(value['physical_receiver_images_checked'],2)
        self.assertTrue(value['only_declared_threshold_parameter_changed'])

    def test_extra_physical_parameter_change_or_typed_threshold_metadata_reject(self):
        for metadata in (False,True):
            summary,windows = changed_case()
            after = summary['threshold_edits'][0]['after']
            if metadata:after['model']['nodes'][1]['parameters']['Threshold']['binding']=True
            else:after['model']['nodes'][0]['parameters']['FeedbackGain']['data']['value']=struct.pack('>d',3.).hex()
            after['sha256']=digest(after['model'])
            for row in windows[2:]:row['receivers']['r1']['model_sha256']=after['sha256']
            with self.subTest(metadata=metadata),self.assertRaises(ValueError):
                audit_threshold_edits(summary,windows)

    def test_wrong_edit_or_observation_hash_rejects_even_with_valid_model_images(self):
        for mode in ('scalar','observation','recipient','missing'):
            summary,windows = changed_case()
            if mode=='scalar':summary['threshold_edits'][0]['proposed_threshold']=.4
            elif mode=='observation':windows[3]['receivers']['r1']['model_sha256']='b'*64
            elif mode=='recipient':summary['threshold_edits'][0]['receiver_id']='r2'
            else:summary['threshold_edits']=[]
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                audit_threshold_edits(summary,windows)

    def test_negative_peer_model_change_and_unknown_case_reject(self):
        summary,windows = changed_case()
        summary['recipients'][0]['state']='NoMeasuredGap';summary['threshold_edits']=[]
        with self.assertRaises(ValueError):
            audit_threshold_edits(summary,windows)
        with self.assertRaises(ValueError):
            self.audit('Unknown',{})
