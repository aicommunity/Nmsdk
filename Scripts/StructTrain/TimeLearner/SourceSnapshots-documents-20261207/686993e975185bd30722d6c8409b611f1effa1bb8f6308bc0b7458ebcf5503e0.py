"""A trial-level TP must not conceal the early event visible in recorded data."""
import json
import os
from pathlib import Path
import unittest

from ..publications.plot_algorithm_trials import response_label


class ResponseFigureLabelTest(unittest.TestCase):
    def test_recorded_early_and_late_target_events_are_explicit(self):
        value=response_label('TP',[0.,.08,.24,.48],[.2425,.483])
        self.assertIn('преждевременный',value)
        self.assertNotIn('Правильное обнаружение',value)

    def test_early_only_target_is_also_qualified(self):
        self.assertIn('преждевременный',response_label('TP',[0.,.08,.24,.48],[.2425]))

    def test_post_last_event_is_described_as_windowed_response(self):
        self.assertEqual(response_label('TP',[0.,.08,.24,.48],[.483]),'Целевой ответ в заданном окне')

    def test_rounding_at_last_input_does_not_invent_an_early_event(self):
        self.assertNotIn('преждевременный',response_label('TP',[0.,.08,.24,.48],[.48-1e-16]))

    def test_foil_classifications_are_preserved(self):
        self.assertEqual(response_label('FP',[0.,.04],[.02]),'Ложное срабатывание')
        self.assertEqual(response_label('TN',[0.,.04],[]),'Правильное отклонение')

    def test_all_actual_88_target_labels_reflect_pre_completion_events(self):
        root=Path(os.environ['TIMELEARNER_CLOSED_88_REPORT']);manifest=json.loads((root/'figures/manifest.json').read_bytes())
        targets=[r for r in manifest['figures']if r['response']=='TP']
        self.assertEqual(len(targets),11)
        qualified=0
        for row in targets:
            label=response_label(row['response'],row['relative_stimulus_times'],row['relative_spike_times'])
            if row['id'].startswith('continuous-'):
                self.assertIn('преждевременный',label);qualified+=1
            else:self.assertNotIn('преждевременный',label)
        self.assertEqual(qualified,4)


if __name__ == '__main__':unittest.main()
