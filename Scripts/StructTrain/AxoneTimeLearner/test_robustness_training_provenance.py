"""P7 lineage components; no model, Native archive or scientific admission."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
spec = importlib.util.spec_from_file_location('p7_parent_reader', Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
from Scripts.StructTrain.AxoneTimeLearner.main_retained_training_parent import CASES


def fixture(kind='direct_training_v1', case=None):
    native, analysis = 'a'*64, 'b'*64
    a = dict(case_id=case or 'metadata_fixture', source_training_complete=True,
             calibration={'confirmed': True}, parent_native_manifest_sha256=native,
             parent_analysis_manifest_sha256=analysis)
    study, lock = {}, {}
    if kind != 'legacy':
        a.update(training_parent_provenance=kind, source_training_native_execution_verified=True,
                 original_training_native_manifest_sha256=native, original_training_analysis_manifest_sha256=analysis)
        study.update(training_parent_provenance=kind, source_training_native_execution_verified=True)
        lock['training_native_execution_verified'] = True
    if kind in ('physical_reconstruction_v1', 'retained_training_payload_v1'):
        if case in CASES:
            native, analysis = CASES[case][1:]
        a.update(parent_native_manifest_sha256='c'*64, parent_analysis_manifest_sha256='d'*64,
                 original_training_native_manifest_sha256=native, original_training_analysis_manifest_sha256=analysis)
        study.update(original_training_native_manifest_sha256=native, original_training_analysis_manifest_sha256=analysis)
    if kind == 'retained_training_payload_v1':
        a.update(source_training_native_execution_verified=False, diagnostic_due_to_parent_capture=True)
        study.update(source_training_native_execution_verified=False, diagnostic_due_to_parent_capture=True)
        lock['training_native_execution_verified'] = False
    return a, study, lock


class TrainingProvenance(unittest.TestCase):
    def check(self, values, family='P4'):
        return p.training_provenance(family, *values)

    def reject(self, values, family='P4'):
        with self.assertRaises((ValueError, KeyError)):
            self.check(values, family)

    def test_legacy_direct_parent_remains_accepted(self):
        self.assertEqual(self.check(fixture('legacy')), (True, True, 'a'*64, 'b'*64))

    def test_direct_new_parent_remains_accepted(self):
        self.assertEqual(self.check(fixture()), (True, True, 'a'*64, 'b'*64))

    def test_reconstruction_keeps_original_train_manifest(self):
        self.assertEqual(self.check(fixture('physical_reconstruction_v1')), (True, True, 'a'*64, 'b'*64))

    def test_both_retained_exact_confirmed_parents_stay_diagnostic(self):
        for case in CASES:
            with self.subTest(case=case):
                self.assertEqual(self.check(fixture('retained_training_payload_v1', case)), (True, False, *CASES[case][1:]))

    def test_retained_cannot_use_another_case(self):
        self.reject(fixture('retained_training_payload_v1', 'another'))

    def test_retained_must_use_exact_original_manifests(self):
        for key in ('original_training_native_manifest_sha256', 'original_training_analysis_manifest_sha256'):
            a, s, l = fixture('retained_training_payload_v1', next(iter(CASES)))
            a[key] = s[key] = 'f'*64
            self.reject((a, s, l))

    def test_original_train_cannot_be_replaced_by_reconstruction(self):
        a, s, l = fixture('physical_reconstruction_v1')
        a['original_training_native_manifest_sha256'] = a['parent_native_manifest_sha256']
        self.reject((a, s, l))

    def test_capture_flag_must_match_native_study_and_lock(self):
        for target in (1, 2):
            values = fixture('retained_training_payload_v1', next(iter(CASES)))
            values[target]['source_training_native_execution_verified' if target == 1 else 'training_native_execution_verified'] = True
            self.reject(values)

    def test_retained_diagnostic_reason_is_required_in_both_records(self):
        for target in (0, 1):
            values = fixture('retained_training_payload_v1', next(iter(CASES)))
            values[target]['diagnostic_due_to_parent_capture'] = False
            self.reject(values)

    def test_reconstruction_cannot_hide_capture_failure(self):
        a, s, l = fixture('physical_reconstruction_v1')
        a['source_training_native_execution_verified'] = s['source_training_native_execution_verified'] = l['training_native_execution_verified'] = False
        self.reject((a, s, l))

    def test_unknown_provenance_is_refused(self):
        self.reject(fixture('unknown_v1'))

    def test_nonboolean_training_and_capture_are_refused(self):
        for key in ('source_training_complete', 'source_training_native_execution_verified'):
            values = fixture()
            values[0][key] = 1
            self.reject(values)

    def test_local_legacy_parent_and_negative_training(self):
        a, s, l = fixture('legacy')
        a['training_complete'] = a.pop('source_training_complete')
        self.assertTrue(self.check((a, s, l), 'P5')[1])
        a['training_complete'] = False
        self.assertFalse(self.check((a, s, l), 'P5')[1])

    def test_local_cannot_claim_reconstructed_main_parent(self):
        a, s, l = fixture('physical_reconstruction_v1')
        a['training_complete'] = a.pop('source_training_complete')
        self.reject((a, s, l), 'P5')


if __name__ == '__main__':
    unittest.main()
