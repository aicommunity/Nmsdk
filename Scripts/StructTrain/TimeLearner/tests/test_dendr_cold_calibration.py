"""The single-spike requirement and the source of the threshold cannot be relaxed."""
from unittest import TestCase
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_cold_calibration as cold
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class ColdCalibration(TestCase):
    def test_require_exactly_one_post_anchor_spike_and_silent_foils(self):
        for label,spikes,expected in [
                ('target',[],False),('target',[.026],True),('target',[.025],False),
                ('target',[.027,.028],False),('target',[.025,.027],False),
                ('foil',[],True),('foil',[.025],False),('foil',[.027],False)]:
            self.assertEqual(cold._response(dict(label=label,spike_count=len(spikes),
                spike_times=spikes,stimulus_times=[.001,.005,.0135,.026])),expected)

    def test_single_threshold_belongs_to_the_same_parent(self):
        high = dict(threshold=100,model_revision='h',source_recognition_data={'sha256':'a'})
        model = dict(high,threshold=2.)
        rows = [dict(sample_id='matrix_0',label='target',early_maximum=0.,post_last_maximum=3.)]
        rows.extend(dict(sample_id=f'cal_{i:03}',label='foil',whole_maximum=1.) for i in range(16))
        proposal = dict(rows=rows,screen=dict(source_model_revision='h',status='requires_Cal_foils',
                                              early_maximum=0.,post_last_maximum=3.),
                        **cold.ev.threshold_from_peaks(rows))
        cold._check_choice(model,high,proposal)
        with self.assertRaises(EvidenceError):
            cold._check_choice(dict(model,threshold=2.01),high,proposal)
        with self.assertRaises(EvidenceError):
            cold._check_choice(dict(model,source_recognition_data={'sha256':'b'}),high,proposal)
        with self.assertRaises(EvidenceError):
            cold._check_choice(model,high,dict(proposal,screen=dict(proposal['screen'],early_maximum=.25)))
        rows.pop()
        with self.assertRaises(EvidenceError):
            cold._check_choice(model,high,proposal)

    def test_never_admit_test_or_a_partial_pass(self):
        with self.assertRaises(EvidenceError):
            cold.single_jobs({}, {}, 'Test', 't')
        with patch.object(cold,'single_jobs',return_value={'matrix_0':{}}):
            with self.assertRaises(EvidenceError):
                cold.audit_pass({}, {}, 'candidate','t',{})
