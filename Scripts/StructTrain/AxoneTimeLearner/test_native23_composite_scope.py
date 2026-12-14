"""Read available composite-revision evidence without claiming missing binding."""
import copy
import unittest
from unittest.mock import patch

from Scripts.StructTrain.AxoneTimeLearner import native23_calibration_reading as cal
from Scripts.StructTrain.AxoneTimeLearner import native23_closed_composition as composition
from Scripts.StructTrain.AxoneTimeLearner.test_native23_calibration_reading import changed_case
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def composite_case():
    summary, windows = changed_case()
    edit = summary['threshold_edits'][0]
    for window, image in zip(windows, [edit['before']]*2+[edit['after']]*4):
        window['receivers']['r1']['model_sha256'] = digest(
            dict(tree='a'*64, receiver=image['sha256'], frequency_hz=2000))
    return summary, windows


class Native23CompositeScopeTests(unittest.TestCase):
    def test_composite_scope_preserves_missing_tree_binding_and_original_documents(self):
        summary, windows = composite_case(); original = copy.deepcopy((summary, windows))
        result = cal.audit_threshold_edits(summary, windows, composite_revision=True)
        self.assertTrue(result['complete'])
        self.assertFalse(result['physical_binding_complete'])
        self.assertFalse(result['independent_image_to_observation_revision_binding'])
        self.assertEqual(result['missing_binding_inputs'], ['persisted_tree_fingerprint'])
        self.assertEqual((summary, windows), original)

    def test_temporal_digest_changes_and_missing_post_edit_phase_rejected(self):
        for action in ('before', 'after', 'unchanged', 'short'):
            summary, windows = composite_case()
            if action == 'before':windows[1]['receivers']['r1']['model_sha256'] = 'b'*64
            elif action == 'after':windows[-1]['receivers']['r1']['model_sha256'] = 'b'*64
            elif action == 'unchanged':
                for window in windows[2:]:
                    window['receivers']['r1']['model_sha256'] = windows[0]['receivers']['r1']['model_sha256']
            else:windows = windows[:2]
            with self.subTest(action=action), self.assertRaises(ValueError):
                cal.audit_threshold_edits(summary, windows, composite_revision=True)

    def test_default_receiver_revision_still_requires_exact_image_binding(self):
        summary, windows = changed_case()
        self.assertTrue(cal.audit_threshold_edits(summary, windows)['physical_binding_complete'])
        summary, windows = composite_case()
        with self.assertRaises(ValueError):
            cal.audit_threshold_edits(summary, windows)

    def test_available_case_reading_cannot_raise_the_physical_gate(self):
        calls = []
        def calibration(name, files, load, **options):
            calls.append(options)
            return dict(complete=True, physical_binding_complete=False)
        def feedback(name, files, load, csv, **options):
            return dict(complete=True, all_control_expectations_met=True)
        junit = dict(rows={name:[dict(passed=True, finished=True)] for name in composition.EXPECTED},
                     parse_error=None, missing=[], unexpected=[], duplicates=[])
        with patch.object(composition, 'declaration'), patch.object(composition, 'audit_native_cal_case', calibration), \
             patch.object(composition, 'audit_case', feedback):
            result = composition.audit_cases({}, [], lambda name: None, lambda name: None, junit,
                native_runtime_profile=True, unbound_cal_tree=True)
        self.assertTrue(result['available_evidence_reading_complete'])
        self.assertFalse(result['physical_reading_complete'])
        self.assertFalse(result['all_case_expectations_met'])
        self.assertEqual(calls, [dict(soma_channels=2, bind_soma_images=True, composite_revision=True)]*8)


if __name__ == '__main__':
    unittest.main()
