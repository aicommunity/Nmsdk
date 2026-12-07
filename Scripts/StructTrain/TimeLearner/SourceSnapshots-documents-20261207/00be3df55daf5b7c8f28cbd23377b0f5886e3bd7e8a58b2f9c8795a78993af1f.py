"""Reject lost phases or mixed calibration states before costly restoration."""
import copy
import importlib.util
import os
from pathlib import Path
import unittest

path = Path(os.environ.get('TIMELEARNER_CORE_RECOGNITION_READER',
    str(Path(__file__).resolve().parents[1]/'windows_core_recognition_reader.py')))
spec = importlib.util.spec_from_file_location('closed_recognition_corpus', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def phase(name, calibrated=True):
    return dict(phase=name, threshold=.02 if calibrated else 100.,
                model_revision=('b' if calibrated else 'a')*64)


def corpus():
    request = dict(kind='timelearner_windows_core_recognition_reader', schema_version=2,
                   corpus='retained-fast3-two-frequency2000-v1', expected_primary_members=393)
    source = dict(kind='timelearner_closed_windows_recognition_full_primary', schema_version=1,
                  source_cases=[dict(ID=topology+'-Rs-2000Hz', phases=[phase('baseline', False),
                      phase('confirmation'), phase('Test')]) for topology in ('Classic', 'Branch')])
    return request, source


class ClosedRecognitionCorpus(unittest.TestCase):
    def test_baseline_does_not_share_recognition_scale_or_certificate(self):
        q, source = corpus(); original = copy.deepcopy(source)
        result = module.corpus_contract(q, source)
        self.assertEqual(source, original)
        self.assertEqual((result['phase_count'], result['observations']), (6, 48))
        groups = {r['ID']:r for r in result['groups']}
        self.assertEqual(len(groups), 4)
        self.assertEqual(len(groups['Classic-Rs-2000Hz-baseline']['phases']), 1)
        self.assertEqual({p['phase'] for p in groups['Classic-Rs-2000Hz-recognition']['phases']},
                         {'confirmation', 'Test'})
        self.assertNotEqual(result['group_by_phase'][('Classic-Rs-2000Hz', 'baseline')],
                            result['group_by_phase'][('Classic-Rs-2000Hz', 'Test')])

    def test_missing_duplicate_or_unexpected_model_is_rejected(self):
        for change in ('missing', 'duplicate', 'unexpected'):
            q, source = corpus()
            if change == 'missing': source['source_cases'].pop()
            elif change == 'duplicate': source['source_cases'][1] = source['source_cases'][0]
            else: source['source_cases'][0]['ID'] = 'Classic-Rs-20000Hz'
            with self.subTest(change=change), self.assertRaises(ValueError):
                module.corpus_contract(q, source)

    def test_missing_or_duplicate_Test_cannot_be_substituted_by_confirmation(self):
        for duplicate in (False, True):
            q, source = corpus(); phases = source['source_cases'][0]['phases']
            if duplicate: phases[2] = copy.deepcopy(phases[1])
            else: phases.pop()
            with self.subTest(duplicate=duplicate), self.assertRaises(ValueError):
                module.corpus_contract(q, source)

    def test_confirmation_Test_threshold_or_model_change_is_rejected(self):
        for field, value in (('threshold', .03), ('model_revision', 'c'*64)):
            q, source = corpus(); source['source_cases'][0]['phases'][2][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                module.corpus_contract(q, source)

    def test_unknown_schema_corpus_or_member_bound_is_rejected(self):
        for field, value in (('schema_version', True), ('schema_version', 3),
                             ('corpus', 'unbounded'), ('expected_primary_members', True),
                             ('expected_primary_members', 0), ('expected_primary_members', 24001)):
            q, source = corpus(); q[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                module.corpus_contract(q, source)

    def test_nonfinite_or_boolean_threshold_and_conflicting_profile_are_rejected(self):
        for field, value in (('threshold', float('nan')), ('threshold', True),
                             ('frequency_hz', 20000), ('topology', 'Wrong'), ('normalization', 'Ns')):
            q, source = corpus(); source['source_cases'][0]['phases'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                module.corpus_contract(q, source)

    def test_original_core12_contract_is_preserved(self):
        q = dict(kind='timelearner_windows_core_recognition_reader', schema_version=1)
        source = dict(kind='timelearner_closed_windows_recognition_full_primary', schema_version=1,
            source_cases=[dict(ID=t+'-'+n+'-'+p, phases=[phase('confirmation'), phase('frozen-test')])
                for t in ('Classic', 'Branch') for n in ('Ns', 'Rs') for p in ('Gen', 'PSI25', 'PSI10')])
        result = module.corpus_contract(q, source)
        self.assertEqual((result['primary_members'], result['phase_count'], result['observations']),
                         (3380, 24, 192))
        self.assertEqual(len(result['groups']), 12)
        with self.assertRaises(ValueError):
            module.corpus_contract(dict(q, expected_primary_members=1), source)


if __name__ == '__main__':
    unittest.main()
