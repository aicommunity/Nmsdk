"""Direct fitting must be target-only and stop before any native search."""
from copy import deepcopy
from dataclasses import replace
from struct import pack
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

    def test_shared_fit_binds_both_labels_to_one_site(self):
        m = fit.region.Layout(107, 68, 60257177, 0., .031)
        base = fit.region.Decision(m, m, 'distal', 544, 544, 0., 4.e-6, .129, 4.e-6, None)
        probe = fit.region._prefix_probe(self.packet_ticks())
        d = fit.region.SharedDecision(base, replace(m, distal=.026), 46357963, probe,
                                     .151, 4.8e-6, 4.7e-6, .152)
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.region, 'propose_shared', return_value=d) as propose:
            plan = fit.fit_region(self.spec, self.target, 'run', 'initial', shared=True)
            propose.assert_called_once_with({}, self.packet_ticks(), map_tasks=map)
            propose.return_value = replace(d, base=replace(base, amplitude_error=.001))
            with self.assertRaisesRegex(EvidenceError, 'region_design_bounds'):
                fit.fit_region(self.spec, self.target, 'run', 'initial', shared=True)
        self.assertEqual(plan.first_site, 107)
        self.assertEqual(plan.request(), dict(ticks=list(self.packet_ticks()), site=68,
                         length=107, resistance=60257177, shared_resistance=46357963,
                         middle_scale=1., distal_scale=1.026, threshold=.152))
        for value in (8599999, 86000001, 46357963., True):
            with self.assertRaisesRegex(EvidenceError, 'region_shared_resistance'):
                replace(plan, decision=replace(d, shared_resistance=value)).request()
        for bad in (replace(d, probe_peak=.152), replace(d, probe=(20, 60, 207, 520))):
            with self.assertRaisesRegex(EvidenceError, 'region_shared_probe'):
                replace(plan, decision=bad).request()
        for changed in (replace(m, site=67), replace(m, resistance=60257176),
                        replace(m, distal=.041), replace(m, middle=.001), replace(m, length=108)):
            with self.assertRaisesRegex(EvidenceError, 'region_shared_layout'):
                replace(plan, decision=replace(d, selected=changed)).request()

    def test_shared_is_explicit_and_never_extends(self):
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.region, 'propose_shared') as propose:
            for opts in (dict(shared=1), dict(shared=True, extended=True),
                         dict(shared=True, guarded=True),
                         dict(shared=True, extended=True, guarded=True)):
                with self.assertRaisesRegex(EvidenceError, 'region_(guard|shared)_mode'):
                    fit.fit_region(self.spec, self.target, 'run', 'initial', **opts)
            propose.assert_not_called()

    def shared_fixture(self):
        def node(path, field, value):
            data = dict(type="binary64", value=pack(">d", value).hex())
            return dict(path=path, frequency_hz="20000",
                        parameters={field: dict(binding=False, data=data)})

        layout = fit.region.Layout(4, 2, 62000000, -.01, .02)
        base = fit.region.Decision(layout, layout, 'distal', 544, 544, 0.,
                                   4.e-6, .129, 4.e-6, None)
        probe = fit.region._prefix_probe(self.packet_ticks())
        shared = fit.region.SharedDecision(base, layout, 46000000, probe,
                                           .151, 4.8e-6, 4.7e-6, .152)
        job = fit.initial_job(self.spec, self.target, 'fresh')
        plan = fit.RegionPlan(job['sha256'], self.packet_ticks(), shared)
        branches = ['$.Dendrite1_' + str(j) for j in range(1, 5)]
        nodes = [node('$.LTZone', 'Threshold', 1.)]
        for branch in branches + ['$.Soma1']:
            for side in ['Exc', 'Inh']:
                nodes.append(node(branch+'.'+side+'Channel', 'Capacity', 25.e-12))
        nodes.append(node('$.Dendrite1_3.ExcSynapse1', 'Resistance', 86000000))
        ports = []
        for i, j, res in [(1, 1, 86000000), (2, 1, 62000000),
                          (2, 2, 62000000), (4, 1, 46000000)]:
            path = f'$.Dendrite1_{i}.ExcSynapse{j}'
            nodes.append(node(path, 'Resistance', res))
            ports.append(dict(kind='stimulus_port', slot='0', source='burst',
                              target=path+':Input'))
        graph = dict(nodes=nodes, bindings=ports,
                     stimulus_ports=[dict(id='burst', type='matrix_binary64')])
        identity = dict(model=graph, kind='semantic_model_identity', valid=True,
                        diagnostics=[], sha256=fit.digest(graph))
        ready = dict(revision=identity['sha256'], controller_observations=0, limit=.04,
                     middle=.99, scale=1.02, threshold=.152)
        return plan, job, plan.request(), identity, ready

    def test_shared_preflight_uses_the_selected_contacts(self):
        args = self.shared_fixture()
        self.assertEqual(fit.audit_shared_preflight(*args), args[-1]['revision'])
        for key in ['threshold', 'scale', 'middle', 'controller_observations', 'limit']:
            ready = dict(args[-1])
            ready[key] += 1
            with self.assertRaisesRegex(EvidenceError, 'shared_preflight_settings'):
                fit.audit_shared_preflight(*args[:-1], ready)

    def test_shared_preflight_rejects_resigned_edits(self):
        for kind in ['threshold', 'resistance', 'capacity', 'duplicate', 'moved', 'extra']:
            with self.subTest(kind=kind):
                plan, job, req, identity, ready = self.shared_fixture()
                g = identity['model']
                if kind in ('threshold', 'capacity', 'resistance'):
                    pos = dict(threshold=0, capacity=1, resistance=-1)[kind]
                    param = g['nodes'][pos]['parameters'][kind.title()]
                    param['data']['value'] = pack('>d', .152).hex()
                elif kind == 'moved':
                    g['bindings'][-1]['target'] = '$.Dendrite1_3.ExcSynapse1:Input'
                elif kind == 'extra':
                    g['nodes'].append(dict(g['nodes'][-1], path='$.Dendrite1_4.ExcSynapse2'))
                else:
                    g['bindings'].append(g['bindings'][-1].copy())
                ready['revision'] = identity['sha256'] = fit.digest(g)
                with self.assertRaisesRegex(EvidenceError, 'shared_preflight_'):
                    fit.audit_shared_preflight(plan, job, req, identity, ready)

    def test_shared_preflight_requires_the_same_job_and_request(self):
        args = self.shared_fixture()
        for index, key in [(1, 'sha256'), (2, 'shared_resistance'), (3, 'sha256')]:
            invalid = list(args)
            invalid[index] = dict(args[index], **{key: 0})
            with self.assertRaisesRegex(EvidenceError, 'shared_preflight_'):
                fit.audit_shared_preflight(*invalid)

    def single_fixture(self):
        plan, job, _, identity, ready = self.shared_fixture()
        layout = plan.layout.selected
        decision = fit.single_contact.SingleContact(
            layout, layout, 544, 544, 0., 4.e-6, .152, 4.e-6, False)
        plan = replace(plan, decision=decision)
        graph = identity['model']
        unwanted = '$.Dendrite1_2.ExcSynapse2'
        graph['nodes'] = [n for n in graph['nodes'] if n['path'] != unwanted]
        graph['bindings'] = [b for b in graph['bindings'] if b['target'] != unwanted + ':Input']
        tip = graph['nodes'][-1]
        tip['parameters']['Resistance']['data']['value'] = pack('>d', 86000000).hex()
        ready['revision'] = identity['sha256'] = fit.digest(graph)
        return plan, job, plan.request(), identity, ready

    def test_automatic_selects_exactly_one_bank_from_one_cold_call(self):
        for count, fixture in [(1, self.single_fixture), (2, self.shared_fixture)]:
            plan, _, request, _, _ = fixture()
            seed = dict(status='check', count=count)
            with (patch.object(fit, 'audit_execution') as audit,
                  patch.object(fit, 'load', return_value={}),
                  patch.object(fit.region.cold, 'propose', return_value=(seed, [])) as cold,
                  patch.object(fit.single_contact, '_fit_single', return_value=plan.decision) as single,
                  patch.object(fit.region, '_fit_pair', return_value=getattr(plan.decision, 'base', None)) as pair,
                  patch.object(fit.region, '_fit_shared', return_value=plan.decision) as shared):
                actual = fit.fit_region(self.spec, self.target, 'fresh', 'initial', automatic=True)
            audit.assert_called_once()
            cold.assert_called_once()
            self.assertEqual((single.call_count, pair.call_count, shared.call_count),
                             (1, 0, 0) if count == 1 else (0, 1, 1))
            called = single if count == 1 else pair
            self.assertIs(called.call_args.args[2][1], seed)
            if count == 2:
                self.assertIs(shared.call_args.args[3], plan.decision.base)
                self.assertTrue(pair.call_args.kwargs['resolve_conflict'])
                self.assertTrue(pair.call_args.kwargs['refine'])
            self.assertEqual(actual, plan)
            self.assertEqual(actual.request(), request)

    def test_automatic_rejects_mixed_modes_before_prediction(self):
        with (patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}),
              patch.object(fit.region, '_prepare') as prepare):
            for opts in (dict(automatic=1), dict(automatic=True, single=True),
                         dict(automatic=True, shared=True), dict(automatic=True, extended=True),
                         dict(automatic=True, extended=True, guarded=True)):
                with self.assertRaisesRegex(EvidenceError, 'region_automatic_mode'):
                    fit.fit_region(self.spec, self.target, 'fresh', 'initial', **opts)
            prepare.assert_not_called()

    def test_automatic_stops_on_cold_refusal_or_unsupported_count(self):
        for design in [dict(status='stop', reason='design_amplitude', count=1),
                       *(dict(status='check', count=c) for c in (0, 3, 1., True, None))]:
            with (patch.object(fit.region, '_prepare', return_value=((), design, None)),
                  patch.object(fit.single_contact, '_fit_single') as single,
                  patch.object(fit.region, '_fit_pair') as pair):
                with self.assertRaisesRegex(ValueError, design.get('reason', 'unsupported middle')):
                    fit._automatic_region({}, self.packet_ticks(), map)
                single.assert_not_called()
                pair.assert_not_called()

    def test_automatic_has_no_second_attempt_when_the_selected_fit_fails(self):
        for count in (1, 2):
            seed = ((), dict(status='check', count=count), [])
            with (patch.object(fit.region, '_prepare', return_value=seed) as prepare,
                  patch.object(fit.single_contact, '_fit_single', side_effect=ValueError('single')) as single,
                  patch.object(fit.region, '_fit_pair', side_effect=ValueError('pair')) as pair,
                  patch.object(fit.region, '_fit_shared') as shared):
                with self.assertRaisesRegex(ValueError, 'single' if count == 1 else 'pair'):
                    fit._automatic_region({}, self.packet_ticks(), map)
                prepare.assert_called_once()
                self.assertEqual((single.call_count, pair.call_count), (1, 0) if count == 1 else (0, 1))
                shared.assert_not_called()

    def test_single_mode_uses_the_cold_trace_only(self):
        plan, _, request, identity, ready = self.single_fixture()
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.single_contact, 'propose', return_value=plan.decision) as propose:
            actual = fit.fit_region(self.spec, self.target, 'fresh', 'initial', single=True)
        propose.assert_called_once_with({}, self.packet_ticks(), map_tasks=map)
        self.assertEqual(actual, plan)
        self.assertEqual(request['middle_contacts'], 1)
        self.assertNotIn('shared_resistance', request)
        args = plan, fit.initial_job(self.spec, self.target, 'fresh'), request, identity, ready
        self.assertEqual(fit.audit_single_preflight(*args), ready['revision'])
        with self.assertRaises(EvidenceError):
            fit.audit_shared_preflight(*args)

    def test_single_mode_is_exclusive(self):
        with patch.object(fit, 'audit_execution'), patch.object(fit, 'load', return_value={}), \
                patch.object(fit.single_contact, 'propose') as propose:
            for opts in (dict(single=1), dict(single=True, shared=True),
                         dict(single=True, extended=True)):
                with self.assertRaisesRegex(EvidenceError, 'region_single_mode'):
                    fit.fit_region(self.spec, self.target, 'fresh', 'initial', **opts)
            propose.assert_not_called()

    def test_single_mode_rejects_mismatched_bank_and_label(self):
        single = self.single_fixture()
        for value in (True, 1., 0, 2):
            request = dict(single[2], middle_contacts=value)
            with self.assertRaises(EvidenceError):
                fit.audit_single_preflight(*single[:2], request, *single[3:])
        pair = self.shared_fixture()
        with self.assertRaises(EvidenceError):
            fit.audit_single_preflight(*single[:3], *pair[3:])
        identity, ready = single[3:]
        graph = identity['model']
        graph['nodes'].append(dict(graph['nodes'][-1], path='$.Dendrite1_2.ExcSynapse2'))
        ready['revision'] = identity['sha256'] = fit.digest(graph)
        with self.assertRaisesRegex(EvidenceError, 'shared_preflight_sites'):
            fit.audit_single_preflight(*single)

    def test_single_mode_rejects_a_moved_tip(self):
        plan = self.single_fixture()[0]
        changed = replace(plan.decision, selected=replace(plan.layout.selected, length=3))
        with self.assertRaisesRegex(EvidenceError, 'region_single_length'):
            replace(plan, decision=changed).request()
