"""Figure titles must expose the actual measured corpus clock."""
import json
from pathlib import Path
import unittest
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import physical_trial_title
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class RecordedFigureIntervals(unittest.TestCase):
    def observation(self,frequency):
        root=Path(__file__).resolve().parents[4]
        corpus=json.loads((root/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/measured-corpus-v1'/
            ('span25-f'+str(frequency)+'.json')).read_bytes())
        pattern=corpus['patterns'][0]
        return dict(label='target',reset_policy='reset_per_trial',pattern_isi=pattern['isi_s'],
            stimulus_times=[tick/frequency for tick in pattern['expected_source_ticks']])

    def test_title_uses_measured_2000Hz_intervals_instead_of_ideal_fraction(self):
        title=physical_trial_title(self.observation(2000))
        self.assertIn('фактические интервалы 4; 8.5; 12.5 мс',title)
        self.assertNotIn('4.166',title)

    def test_frequency_control_keeps_the_same_measured_program_visible(self):
        coarse=self.observation(2000);fine=self.observation(20000)
        # The 20k control deliberately preserves the measured 2k program.
        # Its declaration already contains those quantized intervals.
        self.assertNotEqual(coarse['pattern_isi'][1:],fine['pattern_isi'][1:])
        self.assertEqual(physical_trial_title(coarse),physical_trial_title(fine))

    def test_absolute_time_origin_does_not_change_intervals(self):
        o=self.observation(2000);title=physical_trial_title(o)
        o['stimulus_times']=[t+192 for t in o['stimulus_times']]
        self.assertEqual(title,physical_trial_title(o))

    def test_missing_incomplete_or_reversed_events_are_not_replaced_by_ideal_times(self):
        for events in (None,[],[0.01],[0.04,0.03,0.02,0.01]):
            o=self.observation(2000);o['stimulus_times']=events
            with self.subTest(events=events),self.assertRaises(EvidenceError):physical_trial_title(o)
