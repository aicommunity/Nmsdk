"""Figure titles must expose the actual measured corpus clock."""
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import physical_trial_title, _index, _detail_heading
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

    def test_html_explains_declared_and_recorded_intervals_for_both_channels(self):
        # An opaque byte fixture tests HTML path/hash binding without reading
        # scientific observations or importing the plotting backend.
        with tempfile.TemporaryDirectory(prefix='dtl2-html-intervals-') as name:
            root=Path(name);output=root/'html';output.mkdir()
            raw=b'opaque HTML source fixture';(root/'source.bin').write_bytes(raw)
            observation=self.observation(2000)
            row=dict(id='fixture',title=physical_trial_title(observation),
                positive_full_view=dict(files=[dict(name='positive.png'),dict(name='positive.svg')]),
                files=[dict(name='complete.png')],relative_stimulus_times=[0,.004,.0125,.025],
                relative_spike_times=[],response='FN',sample_id='fixture',soma_count=1,
                declared_pattern_isi_s=observation['pattern_isi'],
                recorded_interstimulus_intervals_s=[.004,.0085,.0125],
                relative_begin=-.0005,relative_end=1.5,
                recorded_channel_maximum_times=[.02],recorded_soma_maximum_times=[.02],
                decision_threshold=100,source_observation=dict(path='source.bin',bytes=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest()),
                case_id='fixture',trial_id='fixture',frequency_hz=2000,
                source_primary=dict(object='fixture',sha256='0'*64))
            for channel in ('soma','lt_potential'):
                with self.subTest(channel=channel):
                    row['channel_source']=channel
                    record=_index(output,[row],observation_root=root)
                    text=(output/'index.html').read_text(encoding='utf8')
                    self.assertIn('Заданные интервалы: 4.16667; 8.33333; 12.5 мс',text)
                    self.assertIn('зарегистрированные интервалы: 4; 8.5; 12.5 мс',text)
                    self.assertEqual(record['sha256'],hashlib.sha256((output/'index.html').read_bytes()).hexdigest())

    def test_native_detail_keeps_wrapped_title_response_and_single_threshold(self):
        heading=['physical title line one','actual intervals line two','FN','threshold note']
        self.assertEqual(_detail_heading(heading,'threshold note'),[
            *heading[:3],'Увеличение по зарегистрированным отсчётам','threshold note'])
        self.assertEqual(_detail_heading(heading[:3],None),[
            *heading[:3],'Увеличение по зарегистрированным отсчётам'])
