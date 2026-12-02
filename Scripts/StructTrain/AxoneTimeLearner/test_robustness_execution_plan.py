"""Independent inventory and event-attribution tests; execute on server .15."""
from __future__ import annotations
from collections import Counter
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import struct
import unittest

SOURCE = Path(os.environ.get('AXONE_ROBUSTNESS_SOURCE_ROOT', Path(__file__).resolve().parents[3]))
SCRIPT = SOURCE/'Scripts/StructTrain/AxoneTimeLearner/robustness_execution_plan.py'
spec = importlib.util.spec_from_file_location('robustness_plan_under_test', SCRIPT)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def pointer(document, name):
    result = document
    for token in name.lstrip('/').split('/'):
        result = result[int(token)] if isinstance(result, list) else result[token]
    return result


def coverage(group):
    return {w['id']: w['maximum_samples'] for w in group['windows']}


def event(window_id, tick):
    return {'window_id': window_id, 'local_onset_tick': tick}


def example(reset=False):
    a = p.window('a', '/example', 0, 199 if reset else 1000, [10, 100])
    owners = [a]
    blocks = [p.block('target', 'target', [10, 100], 500, a)]
    if reset:
        b = p.window('b', '/example', 200, 700, [210, 230])
        owners.append(b)
        blocks.append(p.block('foil', 'foil', [210, 230], 600, b))
    else:
        blocks.append(p.block('foil', 'foil', [110, 200], 600, a))
    return {'id': 'example', 'windows': owners, 'blocks': blocks}


class RobustnessExecutionPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpora, cls.plans = {}, {}
        for span in p.SPANS:
            name = p.INPUT+f'/span{span}_f20000.json'
            raw = (SOURCE/name).read_bytes()
            c = json.loads(raw)
            cls.corpora[span] = c
            cls.plans[span] = p.make_plan(c, p.record(name, raw))

    def test_all_five_spans_retain_every_presentation(self):
        self.assertEqual(list(self.plans), [25, 50, 100, 200, 480])
        for span, plan in self.plans.items():
            interventions = len(self.corpora[span]['causal_interventions'])
            self.assertEqual(plan['group_count'], 1+400+interventions+48)
            self.assertEqual(plan['root_windows'], 1+400+interventions+216)
            self.assertEqual(Counter(g['phase'] for g in plan['groups']),
                             {'nominal': 1, 'jitter': 400, 'causal_intervention': interventions, 'stream': 48})

    def test_finite_support_repetitions_are_not_deduplicated(self):
        groups = [g for g in self.plans[25]['groups']
                  if g['phase'] == 'jitter' and g['jitter_basis_points'] == 50]
        counts = Counter(g['variant_index'] for g in groups)
        self.assertEqual(len(groups), 100)
        self.assertEqual(len(counts), 24)
        self.assertEqual(set(counts.values()), {4, 5})
        self.assertTrue(all(g['repeated_presentations_are_independent_samples'] is False for g in groups))

    def test_source_pointers_preserve_published_double_values(self):
        for span, plan in self.plans.items():
            corpus = self.corpora[span]
            for group in plan['groups']:
                for owner in group['windows']:
                    values = pointer(corpus, owner['source_isi_pointer'])
                    self.assertEqual(len(values), len(owner['expected_local_source_ticks']))
                    if group['phase'] != 'stream':
                        row = pointer(corpus, owner['source_isi_pointer'].rsplit('/', 1)[0])
                        self.assertEqual(owner['expected_local_source_ticks'], row['expected_source_ticks'])
                        self.assertEqual(b''.join(struct.pack('>d', x) for x in values),
                                         b''.join(struct.pack('>d', x) for x in row['isi_s']))

    def test_reset_and_continuous_source_events_are_identical(self):
        for plan in self.plans.values():
            streams = [g for g in plan['groups'] if g['phase'] == 'stream']
            for group in streams:
                events = [t for w in group['windows'] for t in w['expected_absolute_source_ticks']]
                mate = next(g for g in streams if g['cyclic_rotation'] == group['cyclic_rotation']
                            and g['last_to_first_gap_ticks'] == group['last_to_first_gap_ticks']
                            and g['reset_before_each_pattern'] != group['reset_before_each_pattern'])
                self.assertEqual(events, [t for w in mate['windows'] for t in w['expected_absolute_source_ticks']])
                self.assertEqual(len(events), 32)
                self.assertEqual(sum(w['maximum_samples'] for w in group['windows']), group['windows'][-1]['end_tick']+1)

    def test_reset_censoring_is_explicit_in_all_spans(self):
        for plan in self.plans.values():
            self.assertEqual(plan['response_blocks_censored_by_reset'], 56)
            for group in plan['groups']:
                for item in group['blocks']:
                    if item['response_right_censored']:
                        self.assertTrue(group['reset_before_each_pattern'])
                        self.assertEqual(group['last_to_first_gap_ticks'], 1000)
                        self.assertLess(item['observed_response_end_tick'], item['requested_response_end_tick'])

    def test_planning_does_not_mutate_source_or_bind_models(self):
        for span, corpus in self.corpora.items():
            before = p.encoded(corpus)
            again = p.make_plan(corpus, self.plans[span]['corpus_record'])
            self.assertEqual(p.encoded(again), p.encoded(self.plans[span]))
            self.assertEqual(p.encoded(corpus), before)
            self.assertFalse(again['runtime_execution_allowed'])
            self.assertFalse(again['parent_models_bound'])
            self.assertEqual(again['required_training_parent_families'], ['P4', 'P5'])

    def test_observed_event_is_assigned_only_once(self):
        group = example()
        result = p.attribute_events(group, [event('a', 150), event('a', 550)], coverage(group))
        self.assertEqual([x['assigned_block'] for x in result['events']], ['target', 'foil'])
        self.assertEqual([x['assigned_event_count'] for x in result['blocks']], [1, 1])

    def test_overlapping_windows_remain_ambiguous(self):
        group = example()
        result = p.attribute_events(group, [event('a', 250)], coverage(group))
        self.assertEqual(result['ambiguous_events'], 1)
        self.assertIsNone(result['events'][0]['assigned_block'])
        self.assertEqual(result['events'][0]['eligible_blocks'], ['target', 'foil'])
        self.assertEqual([x['assigned_event_count'] for x in result['blocks']], [0, 0])

    def test_response_boundaries_are_inclusive(self):
        group = example()
        group['blocks'] = group['blocks'][:1]
        result = p.attribute_events(group, [event('a', 100), event('a', 500), event('a', 501)], coverage(group))
        self.assertEqual([x['category'] for x in result['events']], ['assigned', 'assigned', 'outside'])

    def test_late_response_does_not_hide_early_output(self):
        group = example()
        group['blocks'] = group['blocks'][:1]
        result = p.attribute_events(group, [event('a', 50), event('a', 150)], coverage(group))
        self.assertEqual(result['blocks'][0]['early_event_count'], 1)
        self.assertEqual(result['blocks'][0]['assigned_event_count'], 1)
        self.assertEqual(result['outside_events'], 1)

    def test_no_assignment_across_root_reset(self):
        group = example(True)
        result = p.attribute_events(group, [event('b', 50)], coverage(group))
        self.assertEqual(result['events'][0]['absolute_onset_tick'], 250)
        self.assertEqual(result['events'][0]['assigned_block'], 'foil')
        self.assertEqual(result['blocks'][0]['response_presence'], 'right_censored_without_response')

    def test_empty_complete_capture_is_distinct_from_missing_capture(self):
        group = example()
        result = p.attribute_events(group, [], coverage(group))
        self.assertEqual(result['blocks'][0]['response_presence'], 'no_response')
        for samples in ({}, {'a': 1000}, {'a': True}, {'a': 1001, 'unknown': 1}):
            with self.assertRaises(ValueError):
                p.attribute_events(group, [], samples)

    def test_causal_interventions_are_not_given_binary_class_labels(self):
        group = next(g for g in self.plans[25]['groups'] if g['phase'] == 'causal_intervention')
        item = group['blocks'][0]
        result = p.attribute_events(group, [event(group['windows'][0]['id'], item['last_source_tick'])], coverage(group))
        self.assertIn('no_class_label', result['blocks'][0]['role'])
        self.assertFalse(result['classification_accuracy_calculated'])
        self.assertIn('original_target_end_tick', item)

    def test_duplicate_invalid_and_unowned_events_are_rejected(self):
        group = example()
        for events in ([event('a', 20), event('a', 20)], [event('a', 1001)],
                       [event('unknown', 10)], [event('a', True)], [event('a', -1)]):
            with self.assertRaises(ValueError):
                p.attribute_events(group, events, coverage(group))

    def test_resource_counts_include_every_sample(self):
        for plan in self.plans.values():
            samples = [w['maximum_samples'] for g in plan['groups'] for w in g['windows']]
            self.assertEqual(sum(samples), plan['samples_per_frozen_model'])
            self.assertEqual(max(samples), plan['maximum_window_samples'])
            self.assertLessEqual(max(samples), 1000001)
            self.assertLessEqual(len(p.encoded(plan)), 1024**2)

    def test_promoted_source_and_changed_presentation_count_are_rejected(self):
        corpus = deepcopy(self.corpora[25])
        corpus['runtime_execution_allowed'] = True
        with self.assertRaises(ValueError):
            p.make_plan(corpus, self.plans[25]['corpus_record'])
        corpus = deepcopy(self.corpora[25])
        corpus['jitter'][0]['presentation_variant_indices'].pop()
        with self.assertRaises(ValueError):
            p.make_plan(corpus, self.plans[25]['corpus_record'])


if __name__ == '__main__':
    unittest.main()
