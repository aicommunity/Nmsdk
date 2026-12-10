"""Criterion examples only; these tests are not Native training evidence."""
import unittest

from ..dendr_postrestore import assess_pass, reference_amplitudes
from ..native_evidence import EvidenceError


def measured(raw, arrival=1., plateau_end=1.):
    return dict(raw_potential=raw, arrival=arrival, plateau_end=plateau_end)


class FreshResidualCriterionTests(unittest.TestCase):
    def test_relative_tolerance_is_scaled_only_by_the_original_target(self):
        targets = [1., 2., 3., 4.]
        observations = [measured(v*1.04) for v in targets]
        self.assertFalse(assess_pass(targets, observations, relative=.01, sync=.001)['within_tolerance'])
        self.assertTrue(assess_pass(targets, observations, relative=.05, sync=.001)['within_tolerance'])
        result = assess_pass(targets, [measured(100.)]+observations[1:], relative=.05, sync=.001)
        self.assertAlmostEqual(result['residuals'][0]['amplitude_tolerance'], .05001)
        self.assertFalse(result['within_tolerance'])

    def test_timing_uses_the_last_measurement_of_this_fresh_pass(self):
        targets = [1.]*4; observations = [measured(1., .8, .8001) for _ in targets]
        self.assertTrue(assess_pass(targets, observations, relative=0., sync=.001)['within_tolerance'])
        observations[-1] = measured(1., .81, .8101)
        result = assess_pass(targets, observations, relative=.05, sync=.001)
        self.assertFalse(result['within_tolerance'])
        self.assertEqual([r['within_timing'] for r in result['residuals']], [False, False, False, True])

    def test_plateau_endpoints_are_checked_without_midpoint_or_dt_relaxation(self):
        observations = [measured(1., .999, 1.001) for _ in range(4)]
        result = assess_pass([1.]*4, observations, relative=.05, sync=.001)
        self.assertFalse(result['within_tolerance'])
        self.assertAlmostEqual(result['residuals'][0]['timing_residual_high'], .002)

    def test_missing_measurement_and_missing_initial_references_remain_unverified(self):
        result = assess_pass([1.]*4, [measured(1.)]*3+[None], relative=.05, sync=.001)
        self.assertEqual(result['status'], 'invalid_observation')
        self.assertFalse(result['within_tolerance'])
        source = dict(schema_version=1, neuron=dict(metadata=dict(training=dict(captured_per_input=[1., 2., 0., 4.]))))
        with self.assertRaises(EvidenceError):reference_amplitudes(source)


if __name__ == '__main__':unittest.main()
