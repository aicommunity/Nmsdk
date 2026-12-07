"""Actual package8 plots retain the terminal boundary and original trial bytes."""
import hashlib
import os
from pathlib import Path
import unittest

from ..composite_primary import filesystem_primary_resolver
from ..composite_training_temporal import _audited_history, render
from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError, load


class TerminalTrainingTemporalRecordedTest(unittest.TestCase):
    def test_actual_terminal_history_and_corrupted_boundary(self):
        native = Path(os.environ['TIMELEARNER_TERMINAL_TEMPORAL_NATIVE']).resolve(strict=True)
        output = Path(os.environ['TIMELEARNER_TERMINAL_TEMPORAL_OUTPUT']).absolute()
        package_path = native/'train_stopped_state.json'
        summary_path = native/'train_stopped_summary.json'
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in (package_path, summary_path)}
        package, summary = load(package_path), load(summary_path)
        self.assertEqual(package['schema_version'], 8)
        self.assertEqual(package['training_outcome'], 'invalid_observation')
        self.assertEqual(package['configuration']['model']['frequency_hz'], 2000)
        self.assertFalse(package['configuration']['model']['branch'])
        history = package['historical_state']
        self.assertEqual(len(history['measurement_archive']['records']), 32)
        # A correctly signed history must not let a corrupted actual boundary
        # pass. Re-sign both changed top-level documents so checksum failure is
        # not the only negative control.
        bad = dict(package, model_revision='f'*64)
        bad['sha256'] = digest({k: v for k, v in bad.items() if k != 'sha256'})
        bad_summary = dict(summary, actual_model_revision='f'*64)
        bad_summary['sha256'] = digest({k: v for k, v in bad_summary.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            _audited_history(bad, bad_summary, filesystem_primary_resolver(native))
        del bad, bad_summary, package, summary, history
        report = render(native, output, [2, 30, 32], native_window_zooms=True,
                        native_response_zooms=True, allow_incomplete_groups=True)
        self.assertEqual(report['schema_version'], 5)
        boundary = report['terminal_source']
        self.assertTrue(boundary['actual_terminal_boundary_audited'])
        self.assertFalse(boundary['historical_measurements_rebound_to_actual_epoch'])
        self.assertFalse(boundary['native_execution_verified'])
        self.assertEqual(report['package_audit']['training_outcome'], 'invalid_observation')
        self.assertEqual([g['ordinal'] for g in report['groups']], [2, 30, 32])
        self.assertEqual(report['groups'][-1]['selection']['geometry']['validity'], 'ambiguous')
        self.assertTrue(report['groups'][-1]['rejection_reason'])
        self.assertEqual(len(report['figures']), 60)
        self.assertFalse(report['downsampling'])
        self.assertFalse(report['training_certificate_eligible'])
        self.assertFalse(report['visual_acceptance_complete'])
        for group in report['groups']:
            self.assertEqual(len(group['primary_references']), 6)
        for figure in report['figures']:
            if figure['view'].endswith('-native'):
                self.assertGreaterEqual(figure['minimum_native_tick_pixels'], 8.)
            for filename in figure['files']:
                self.assertGreater((output/filename).stat().st_size, 100)
        self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in (package_path, summary_path)})
