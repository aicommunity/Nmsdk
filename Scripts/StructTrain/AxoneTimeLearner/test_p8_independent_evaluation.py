import copy
import json
import os
from pathlib import Path
import unittest

import p8_common_input_panels as p
import p8_independent_evaluation as e


class IndependentEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_READER_SOURCE_ROOT'])/'Bin'
        cls.raws = {s: (cls.root/p.corpus_path(s)).read_bytes() for s in p.SPANS}

    def pair(self, span=25, n=16, policy=p.POLICIES[1], offset=0):
        path = p.PANEL_BASE+p.identifier(span, n, policy, offset)+'.json'
        return (self.root/path).read_bytes(), self.raws[span]

    def test_all_400_exact_panels_and_budget(self):
        ids = set()
        for s in p.SPANS:
            for n in p.RECIPIENTS:
                for policy in p.POLICIES:
                    for offset in range(8):
                        raw, corpus = self.pair(s, n, policy, offset)
                        v = e.build(raw, corpus); u = v['unique_target_classes']; ids.add(v['id'])
                        self.assertEqual([len(x['trials']) for x in v['phases']], [u+256, 8, u])
                        self.assertEqual(v['global_evaluation_windows'], 264+2*u)
                        self.assertEqual(v['maximum_root_samples'], (264+2*u)*30001)
                        self.assertEqual(v['maximum_receiver_sample_vectors'], (264+2*u)*30001*n)
                        self.assertTrue(all(len(r['primary_test_trial_indices']) == 257 for r in v['recipients']))
                        self.assertLessEqual(len(e.canonical(v)), 1024**2)
        self.assertEqual(len(ids), 400)

    def test_other_receiver_positive_excluded_from_primary(self):
        v = e.build(*self.pair()); r = v['recipients'][0]
        self.assertEqual(r['primary_test_trial_indices'], [0]+list(range(8, 264)))
        self.assertNotIn(1, r['primary_test_trial_indices'])
        self.assertEqual(v['phases'][0]['trials'][1]['receiver_labels']['R01'], 'foil')
        self.assertEqual(v['phases'][0]['trials'][1]['receiver_labels']['R02'], 'target')

    def test_sixteen_cyclic_are_eight_classes(self):
        v = e.build(*self.pair())
        self.assertEqual(v['unique_target_classes'], 8)
        self.assertEqual(v['recipients'][0]['primary_test_trial_indices'], v['recipients'][8]['primary_test_trial_indices'])
        self.assertEqual(v['recipients'][0]['cold_target_trial_index'], v['recipients'][8]['cold_target_trial_index'])

    def test_same_target_deduplicates_global_windows(self):
        v = e.build(*self.pair(policy=p.POLICIES[0]))
        self.assertEqual([len(x['trials']) for x in v['phases']], [257, 8, 1])
        self.assertTrue(all(r['primary_test_trial_indices'] == list(range(257)) for r in v['recipients']))

    def test_original_rows_decimal_double_and_ticks_preserved(self):
        raw, corpus = self.pair(50); v = e.build(raw, corpus); original = json.loads(corpus)
        for phase, rows in zip(v['phases'], (original['historical_matrix']+original['independent_test_foils'], original['historical_matrix'], original['historical_matrix'])):
            self.assertEqual([t['original_row'] for t in phase['trials']], rows)
            self.assertEqual([t['isi_s'] for t in phase['trials']], [r['isi_s'] for r in rows])
            self.assertEqual([t['source_ticks'] for t in phase['trials']], [r['expected_source_ticks'] for r in rows])

    def test_Cal_foils_never_enter_evaluation(self):
        raw, corpus = self.pair(); v = e.build(raw, corpus)
        cal = {row['id'] for row in json.loads(corpus)['calibration_foils']}
        self.assertTrue(cal.isdisjoint(t['sample_id'] for phase in v['phases'] for t in phase['trials']))

    def test_every_receiver_has_one_positive_in_primary(self):
        v = e.build(*self.pair(offset=3)); trials = v['phases'][0]['trials']
        for r in v['recipients']:
            labels = [trials[i]['receiver_labels'][r['receiver_id']] for i in r['primary_test_trial_indices']]
            self.assertEqual(labels, ['target']+['foil']*256)

    def test_historical_and_cold_never_counted_as_independent_Test(self):
        v = e.build(*self.pair())
        self.assertEqual([x['independent_test'] for x in v['phases']], [True, False, False])
        self.assertEqual([x['cold_import_before_phase'] for x in v['phases']], [False, False, True])
        self.assertTrue(v['interpretation']['cold_replay_is_reproducibility_not_an_independent_training_replica'])

    def test_freeze_and_durable_requests_required(self):
        v = e.build(*self.pair())
        self.assertTrue(all(v['freeze'].values()))
        for k in ('independent_requests_declared_before_Queue', 'full_joint_window_persisted_before_advance', 'physical_terminal_dense_trace_sink_required'):
            self.assertTrue(v['acquisition'][k])
        self.assertFalse(v['runtime_execution_allowed']); self.assertFalse(v['full_scientific_case'])

    def test_foreign_positive_projection_refused(self):
        raw, corpus = self.pair(); v = e.build(raw, corpus)
        v['recipients'][0]['primary_test_trial_indices'].insert(1, 1)
        with self.assertRaises(ValueError): e.validate(v, raw, corpus)

    def test_changed_threshold_freeze_or_runtime_refused(self):
        raw, corpus = self.pair(); initial = e.build(raw, corpus)
        for key in ('before_first_Test', 'cold_import_same_physical_export_and_thresholds'):
            v = copy.deepcopy(initial); v['freeze'][key] = False
            with self.assertRaises(ValueError): e.validate(v, raw, corpus)
        v = copy.deepcopy(initial); v['runtime_execution_allowed'] = True
        with self.assertRaises(ValueError): e.validate(v, raw, corpus)

    def test_changed_corpus_and_router_refused(self):
        raw, corpus = self.pair(); original = json.loads(corpus)
        original['independent_test_foils'][0]['isi_s'][1] += .00005
        with self.assertRaises(ValueError): e.build(raw, p.canonical(original))
        panel = json.loads(raw); panel['source']['pulse_ordinal_routing'] = True
        with self.assertRaises(ValueError): e.build(p.canonical(panel), corpus)

    def test_partial_or_duplicate_index_refused(self):
        index_raw = (self.root/(p.PANEL_BASE+'index.json')).read_bytes()
        for duplicate in (False, True):
            v = json.loads(index_raw)
            if duplicate: v['panels'][-1] = v['panels'][0]
            else: v['panels'].pop()
            def loader(path):
                return e.canonical(v) if path == p.PANEL_BASE+'index.json' else (self.root/path).read_bytes()
            with self.assertRaises(ValueError): e.configuration_set(loader)

    def test_changed_unselected_panel_digest_refused(self):
        idx = json.loads((self.root/(p.PANEL_BASE+'index.json')).read_bytes())
        altered = idx['panels'][-1]['workspace_path']
        def loader(path):
            raw = (self.root/path).read_bytes()
            return raw+b' ' if path == altered else raw
        with self.assertRaises(ValueError): e.configuration_set(loader)


if __name__ == '__main__': unittest.main()
