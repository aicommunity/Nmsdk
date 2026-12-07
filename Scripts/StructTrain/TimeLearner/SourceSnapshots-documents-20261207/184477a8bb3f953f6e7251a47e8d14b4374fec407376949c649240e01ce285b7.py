"""Matched declarations over an actual archived cold job, not a copied learner."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError
from ..ns_length_comparison import declare_pair


class ActualNsLengthPairDeclarations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = os.environ.get('TIMELEARNER_NS_COLD_JOB')
        if not source:
            raise unittest.SkipTest('requires the real bound Classic/Ns cold job')
        cls.path = Path(source)
        cls.raw = cls.path.read_bytes()
        cls.source = json.loads(cls.raw)

    def test_only_declared_limits_and_policy_change_in_real_profile(self):
        source = deepcopy(self.source)
        result = declare_pair(source, 'actual-Ns-comparison')
        self.assertEqual(source, self.source)
        self.assertEqual(self.path.read_bytes(), self.raw)
        self.assertFalse(result['native_initial_graph_verified'])
        for case in result['cases']:
            job = case['job']
            self.assertEqual(job['configuration']['model'], self.source['configuration']['model'])
            self.assertEqual(job['profile_archives'], self.source['profile_archives'])
            self.assertEqual(job['optional_modes'], self.source['optional_modes'])
            self.assertEqual(job['configuration']['search']['tolerances'],
                             self.source['configuration']['search']['tolerances'])
            self.assertEqual(job['configuration']['search']['n0_candidate_repeats'], 2)

    def test_pair_is_matched_after_removing_explicit_intervention_and_run_ids(self):
        result = declare_pair(self.source, 'actual-Ns-comparison')
        self.assertEqual([x['maximum_n0_length_proposals'] for x in result['cases']], [0,8])
        values = []
        for case in result['cases']:
            job = deepcopy(case['job']); job.pop('sha256')
            job['configuration'].pop('run_id')
            job['configuration']['search'].pop('maximum_n0_length_proposals', None)
            values.append(job)
        self.assertEqual(values[0], values[1])
        self.assertEqual(result['candidate_limit'], 32)
        self.assertEqual(result['probe_limit'], 480)

    def test_rejects_bad_signatures_and_insufficient_finite_work_allowance(self):
        changed = deepcopy(self.source); changed['sha256'] = '0'*64
        with self.assertRaises(EvidenceError):
            declare_pair(changed, 'actual-Ns-comparison')
        for options in (dict(candidate_limit=True), dict(length_proposals=0),
                        dict(length_proposals=33), dict(probe_limit=399),
                        dict(probe_limit=512)):
            with self.subTest(options=options), self.assertRaises(EvidenceError):
                declare_pair(self.source, 'actual-Ns-comparison', **options)

    def test_rejects_already_enabled_geometry_as_a_new_baseline(self):
        changed = deepcopy(self.source)
        changed['configuration']['search']['maximum_n0_length_proposals'] = 2
        changed['sha256'] = digest({k:v for k,v in changed.items() if k != 'sha256'})
        with self.assertRaises(EvidenceError):
            declare_pair(changed, 'actual-Ns-comparison')


if __name__ == '__main__':
    unittest.main()
