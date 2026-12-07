"""Corpus tests over a real native full-archive evaluation, not a model mock."""
import copy
import json
import os
from pathlib import Path
import unittest

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.TimeLearner.physical_archive_evidence import audit_physical_archive_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import score_physical_archive_evaluation


class PhysicalArchiveEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('TIMELEARNER_PHYSICAL_ARCHIVE_CASE')
        if not value:
            raise unittest.SkipTest('Real native full ModelArchive evaluation corpus required')
        cls.root = Path(value)
        cls.package = json.loads((cls.root/'physical-archive-data.json').read_text('utf8'))
        cls.spec = json.loads((cls.root/'evaluation-spec.json').read_text('utf8'))
        cls.observations = [json.loads((cls.root/t['observation']).read_text('utf8')) for t in cls.spec['trials']]
        cls.result = score_physical_archive_evaluation(cls.spec, cls.observations, cls.package)
        if cls.result['validity'] != 'valid' or len(cls.result['trials']) != 8:
            raise ValueError('Real complete8 evaluation prerequisite not met')

    def test_row_permutation_preserves_actual_counts(self):
        result = score_physical_archive_evaluation(self.spec, self.observations[::-1], self.package)
        self.assertEqual(self.result['pooled_counts'], result['pooled_counts'])
        self.assertFalse(result['training_certificate_present'])
        self.assertIsNone(result['training_completed'])

    def test_missing_trial_rejected(self):
        with self.assertRaises(EvidenceError):
            score_physical_archive_evaluation(self.spec, self.observations[:-1], self.package)

    def test_duplicate_trial_rejected(self):
        with self.assertRaises(EvidenceError):
            score_physical_archive_evaluation(self.spec, self.observations+[self.observations[0]], self.package)

    def test_incomplete_observation_cannot_produce_counts(self):
        observations = copy.deepcopy(self.observations)
        observations[0].update(complete=False, censored=True, valid=False, reason='diagnostic_censoring')
        try:
            result = score_physical_archive_evaluation(self.spec, observations, self.package)
        except EvidenceError:
            return  # A malformed censored packet is also refused, without counts.
        self.assertEqual(result['validity'], 'invalid')
        self.assertIsNone(result['pooled_counts'])

    def test_nan_potential_rejected(self):
        observations = copy.deepcopy(self.observations)
        observations[0]['samples'][0]['lt_potential'] = float('nan')
        with self.assertRaises(EvidenceError):
            score_physical_archive_evaluation(self.spec, observations, self.package)

    def test_changed_event_count_rejected(self):
        observations = copy.deepcopy(self.observations); observations[0]['spike_count'] += 1
        with self.assertRaises(EvidenceError):
            score_physical_archive_evaluation(self.spec, observations, self.package)

    def test_changed_individual_resistance_rejected_even_with_new_hashes(self):
        package = copy.deepcopy(self.package); archive = package['neuron']
        node = next(n for n in archive['graph']['identity']['model']['nodes']
                    if 'ExcSynapse' in n['path'] and 'Resistance' in n['parameters'])
        node['parameters']['Resistance']['data']['value'] = '3ff0000000000000'
        identity = archive['graph']['identity']; identity['sha256'] = digest(identity['model'])
        archive['sha256'] = digest({k:v for k,v in archive.items() if k != 'sha256'})
        package['model_revision'] = identity['sha256']; package['sha256'] = digest({k:v for k,v in package.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            audit_physical_archive_data(package)

    def test_removed_source_binding_rejected_even_with_new_hashes(self):
        package = copy.deepcopy(self.package); archive = package['neuron']
        archive['graph']['identity']['model']['bindings'].pop()
        identity = archive['graph']['identity']; identity['sha256'] = digest(identity['model'])
        archive['sha256'] = digest({k:v for k,v in archive.items() if k != 'sha256'})
        package['model_revision'] = identity['sha256']; package['sha256'] = digest({k:v for k,v in package.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            audit_physical_archive_data(package)

    def test_fake_training_certificate_rejected(self):
        package = copy.deepcopy(self.package); package['certificate'] = {'exact': True}
        package['sha256'] = digest({k:v for k,v in package.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            audit_physical_archive_data(package)

    def test_unknown_observation_schema_rejected(self):
        observations = copy.deepcopy(self.observations); observations[0]['schema_version'] = 999
        with self.assertRaises(EvidenceError):
            score_physical_archive_evaluation(self.spec, observations, self.package)


if __name__ == '__main__':
    unittest.main()
