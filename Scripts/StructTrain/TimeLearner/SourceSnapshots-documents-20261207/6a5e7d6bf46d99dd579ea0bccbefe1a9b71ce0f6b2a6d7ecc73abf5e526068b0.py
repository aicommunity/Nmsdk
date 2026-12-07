"""Strict metadata serialization over retained real native physical models."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from ..generated_metadata import write_json_record
from ..native_evidence import load
from ..physical_model_data_evidence import audit_physical_model_data
from ..recognition_trial_evidence import _prepare_trial_model
from ..runtime import file_record


class PhysicalAuditGeneratedMetadataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get('TIMELEARNER_PHYSICAL_AUDIT_METADATA_DIR')
        if not root:
            raise unittest.SkipTest('requires retained native snapshot and frozen recognition DATA')
        cls.root = Path(root)
        cls.cases = load(cls.root/'cases.json')['cases']
        if len(cls.cases) < 2 or not any(c['frozen'] for c in cls.cases) or not any(not c['frozen'] for c in cls.cases):
            raise RuntimeError('requires both native physical snapshot and frozen recognition data')

    def test_actual_native_audits_are_lossless_for_the_strict_metadata_writer(self):
        for case in self.cases:
            path = self.root/case['file']
            before = file_record(path)
            self.assertEqual(before['sha256'], case['sha256'])
            model = load(path)
            audit = audit_physical_model_data(model, frozen=case['frozen'])
            self.assertEqual(model['schema_version'], case['schema_version'])
            self.assertIsInstance(audit['threshold_classes'], list)
            # This is the real composition used by the physical-first runners.
            result = dict(snapshots=[dict(file=before, audit=audit)], scientific_verdict=None)
            with tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                write_json_record(output/'physical-snapshots.json', result, output_root=output)
                self.assertEqual(load(output/'physical-snapshots.json'), result)
            self.assertEqual(file_record(path), before)

    def test_frozen_trial_projection_keeps_immutable_classes_at_the_reader_boundary(self):
        checked = 0
        for case in self.cases:
            if not case['frozen']:
                continue
            model = load(self.root/case['file'])
            facts = _prepare_trial_model(model, physical_data=True)
            audit = audit_physical_model_data(model, frozen=True)
            self.assertIsInstance(facts.threshold_classes, tuple)
            expected = facts.threshold_classes
            audit['threshold_classes'].append('another mutable audit label')
            self.assertEqual(facts.threshold_classes, expected)
            self.assertEqual(list(expected), audit['threshold_classes'][:-1])
            checked += 1
        self.assertGreater(checked, 0)
