"""Direct fitting must be target-only and stop before any native search."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from .. import common_dendritic_fit as fit
from ..common_temporal_comparison import packet
from ..common_temporal_allocation import stimulus
from ..native_evidence import EvidenceError


def stripped():
    return dict(configuration=dict(model=dict(inputs=[dict(attachment=1, synapses=1,
                resistance=86000000) for _ in range(4)], configured_minimum_resistance=8600000),
                search=dict(bounds=[dict(maximum_resistance=86000000) for _ in range(4)]),
                composite_measurement=dict(maximum_total_primary_bytes=100)))


class DirectFit(TestCase):
    def setUp(self):
        self.target = stimulus(packet((20,85,235,520)))
        self.spec = stripped()
        self.recipe = patch.object(fit, 'RECIPE', fit.digest(self.spec))
        self.recipe.start()
        self.addCleanup(self.recipe.stop)
        self.pipe = patch.object(fit, 'validate_job')
        self.validator = self.pipe.start()
        self.addCleanup(self.pipe.stop)

    def test_strip_and_rebuild(self):
        original = deepcopy(self.spec)
        c = original['configuration']
        c.update(windows=['legacy'], run_id='legacy')
        c['model']['initial_isi'] = [0.3]*4
        original['sha256'] = fit.digest(original)
        self.assertEqual(fit.recipe(original), self.spec)
        job = fit.initial_job(self.spec, self.target, 'new')
        c = job['configuration']
        self.assertEqual(c['model']['initial_isi'], self.target['isi_s'])
        self.assertAlmostEqual(c['windows'][2]['begin'], .01075)
        self.assertEqual(c['run_id'], 'new')
        self.assertEqual(self.spec, stripped())
        self.validator.assert_called_once_with('preflight', job)

    def test_template_signature(self):
        with self.assertRaisesRegex(EvidenceError, 'fit_template_digest'):
            fit.recipe(dict(self.spec, sha256='0'*64))

    def test_reject_old_intervals_or_fitted_parameters(self):
        for changed in [dict(initial_isi=[]), dict(inputs=[])]:
            spec = deepcopy(self.spec)
            spec['configuration']['model'].update(changed)
            with self.assertRaisesRegex(EvidenceError, 'fit_unverified_recipe'):
                fit.initial_job(spec, self.target, 'new')

    def test_stop_has_no_job(self):
        with self.assertRaisesRegex(EvidenceError, 'fit_no_proposal'):
            fit._snapshot_job({}, dict(status='stop'))

    def test_reject_labels(self):
        with self.assertRaisesRegex(EvidenceError, 'shared_input_format'):
            fit.initial_job(self.spec, dict(self.target, label='target'), 'new')

    def test_snapshot_is_a_separate_job(self):
        proposal = dict(status='check', proposals=1, test_used=False, calibrated=False,
                        training_certificate=False, new_trials=0, count=2,
                        placement=dict(new_length=109), middle=63, resistance=62068322,
                        parameters=[dict(length=k, synapses=c, resistance=r) for k,c,r in
                            [(109,1,86000000)]*2+[(63,2,62068322),(1,1,86000000)]])
        job = fit.initial_job(self.spec, self.target, 'base')
        fixed = fit._snapshot_job(job, proposal)
        conf = fixed['configuration']
        self.assertEqual(conf['composite_measurement']['maximum_total_primary_bytes'], 1)
        self.assertEqual(conf['model']['allocated_cable_lengths'], [109])
        self.assertEqual(job['configuration']['model']['inputs'][2]['attachment'], 1)
        self.assertEqual(fixed['sha256'], fit.digest({k:v for k,v in fixed.items() if k != 'sha256'}))
        proposal['parameters'][2]['length'] = 1
        with self.assertRaisesRegex(EvidenceError, 'fit_invalid_geometry'):
            fit._snapshot_job(job, proposal)
