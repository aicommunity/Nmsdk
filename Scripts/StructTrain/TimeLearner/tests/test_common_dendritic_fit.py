"""Direct fitting must be target-only and stop before any native search."""
from copy import deepcopy
from dataclasses import replace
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

    def test_region_uses_only_the_checked_input(self):
        from pathlib import Path
        m = fit.region.Layout(83, 42, 73716503, -.001, .01)
        d = fit.region.Decision(m, m, 'fixed_length', 545, 545, 0., 4.e-6, .129, 4.e-6, None)
        with patch.object(fit, 'audit_execution') as audit, patch.object(fit, 'load', return_value={}), \
                patch.object(fit.region, 'propose', return_value=d) as propose:
            plan = fit.fit_region(self.spec, self.target, 'run', 'initial')
        audit.assert_called_once_with('preflight', Path('initial'),
                                      fit.initial_job(self.spec, self.target, 'run'))
        propose.assert_called_once_with({}, self.packet_ticks(), refine=True,
                                        resolve_conflict=True, map_tasks=map)
        request = plan.request()
        self.assertEqual(request, dict(ticks=list(self.packet_ticks()), site=42, length=83,
                                       resistance=73716503, middle_scale=.999,
                                       distal_scale=1.01, threshold=.129))
        request['ticks'][1] += 1
        self.assertEqual(plan.ticks, self.packet_ticks())
        for name, row in [('run', request), ('changed', plan.request()),
                          ('run', dict(plan.request(), threshold=.13))]:
            with self.assertRaisesRegex(EvidenceError, 'region_request_changed'):
                fit.audit_region_reference(self.spec, self.target, name, plan, row, {})

    def packet_ticks(self):
        return tuple(self.target['expected_source_ticks'])

    def test_failed_region_preflight_never_proposes_a_layout(self):
        with patch.object(fit, 'audit_execution', side_effect=ValueError('preflight')), \
                patch.object(fit.region, 'propose') as propose:
            with self.assertRaisesRegex(ValueError, 'preflight'):
                fit.fit_region(self.spec, self.target, 'run', 'initial')
            propose.assert_not_called()

    def test_explicit_extension_preserves_distal_boundary(self):
        m = fit.region.Layout(83, 42, 73716503, -.001, .01)
        base = fit.region.Decision(m, m, 'fixed_length', 545, 545, 0., 4.e-6, .129, 4.e-6, None)
        d = fit.region.ExtendedDecision(base, m, 126, 545, 3.e-6, 3.e-6, .144)
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.region, 'propose_extended', return_value=d) as propose:
            plan = fit.fit_region(self.spec, self.target, 'run', 'initial', extended=True)
            with self.assertRaisesRegex(EvidenceError, 'region_extension_mode'):
                fit.fit_region(self.spec, self.target, 'run', 'initial', extended=1)
        propose.assert_called_once_with({}, self.packet_ticks(), map_tasks=map)
        self.assertEqual(plan.request(), dict(ticks=list(self.packet_ticks()), tip=126,
                                               site=42, length=83, resistance=73716503,
                                               middle_scale=.999, distal_scale=1.01, threshold=.144))
        for value in (83, 513, True, 126.):
            with self.assertRaisesRegex(EvidenceError, 'region_extension_bounds'):
                replace(plan, decision=replace(d, tip=value)).request()
        for value in (125, 127):
            with self.assertRaisesRegex(EvidenceError, 'region_request_changed'):
                fit.audit_region_reference(self.spec, self.target, 'run', plan,
                                           dict(plan.request(), tip=value), {})

    def test_extended_rejects_bad_isolated_path(self):
        m = fit.region.Layout(83, 42, 73716503)
        base = fit.region.Decision(m, m, 'fixed_length', 545, 545, .1, 4.e-6, .129, 4.e-6, None)
        d = fit.region.ExtendedDecision(base, m, 126, 545, 3.e-6, 3.e-6, .144)
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.region, 'propose_extended', return_value=d), \
                self.assertRaisesRegex(EvidenceError, 'region_design_bounds'):
            fit.fit_region(self.spec, self.target, 'run', 'initial', extended=True)

    def test_guard_request_validates_probe_and_resistance(self):
        m = fit.region.Layout(83, 42, 73716503)
        base = fit.region.Decision(m, m, 'fixed_length', 545, 545, 0., 4.e-6, .129, 4.e-6, None)
        nominal = fit.region.ExtendedDecision(base, m, 126, 545, 3.e-6, 3.e-6, .144)
        d = fit.region.TipDecision(nominal, (20, 60, 207, 520), 69280312, .146, 2.e-6, .147)
        plan = fit.RegionPlan('0' * 64, (20, 187, 353, 520), d)
        original = replace(plan, decision=nominal).request()
        self.assertEqual(plan.request(), dict(original, tip_resistance=69280312, threshold=.147))
        for value in (8599999, 86000001, 69280312., True):
            with self.assertRaisesRegex(EvidenceError, 'region_tip_resistance'):
                replace(plan, decision=replace(d, tip_resistance=value)).request()
        for bad in (replace(d, probe_peak=.147), replace(d, probe=(20, 60, 208, 520))):
            with self.assertRaisesRegex(EvidenceError, 'region_tip_probe'):
                replace(plan, decision=bad).request()

    def test_guard_requires_extended_geometry(self):
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}):
            for extended, guarded in ((False, True), (True, 1)):
                with self.assertRaisesRegex(EvidenceError, 'region_guard_mode'):
                    fit.fit_region(self.spec, self.target, 'run', 'initial',
                                   extended=extended, guarded=guarded)
