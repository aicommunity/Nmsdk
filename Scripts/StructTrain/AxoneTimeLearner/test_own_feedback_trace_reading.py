"""Handwritten sampled signals and analytic trace cases, not neuron simulations."""
import copy
import math
import tempfile
from pathlib import Path
import unittest

from own_feedback_trace_reading import audit_edit, audit_rule, audit_trace, layout, read_trace, validate_rows


def trace(n=1, actor=0, coincident=False):
    rows = [[float(tick), tick/2000., *([0.]*(layout(n)['columns']-2))] for tick in range(601)]
    for tick in (20, 180):
        rows[tick][2] = 1.
    arrival = 27 if coincident else 22
    for column in (3, 4):
        rows[arrival][column] = 1.
    for column in (8, 9+actor, layout(n)['origin']):
        rows[23][column] = 1.
    for column in layout(n)['feedback']:
        rows[27][column] = 1.
    if n == 2:
        rows[91][9+(1-actor)] = 1.
    return rows


def analytic(coincident=False):
    rules = [dict(trace_time_constant_s=.01, desired_lead_s=0.,
                  declared_feedback_latency_s=.002, learning_rate_s=.001) for _ in range(2)]
    events = []
    def state(t, a=0., aa=0., f=0., fa=0.):
        return dict(time=t, arrival=a, arrival_age=aa, feedback=f, feedback_age=fa)
    if coincident:
        for path in range(2):
            events.append(dict(tick=27, time=.0135, path=path, arrival_edge=True, feedback_edge=True,
                               before=state(.0135), after=state(.0135, a=1., f=1.), delay_increment_s=-.0002))
        expected = [-.0002, -.0002]
    else:
        for path in range(2):
            events.append(dict(tick=22, time=.011, path=path, arrival_edge=True, feedback_edge=False,
                               before=state(.011), after=state(.011, a=1.), delay_increment_s=0.))
        d = math.exp(-.25)
        expected = [d*.05*.001, d*.05*.001]
        for path in range(2):
            before = state(.0135, a=d, aa=.25*d)
            after = dict(before, feedback=1.)
            events.append(dict(tick=27, time=.0135, path=path, arrival_edge=False, feedback_edge=True,
                               before=before, after=after, delay_increment_s=expected[path]))
    return dict(local_events=events), rules, expected


def edit_fixture(delta=.0004):
    unbounded = 4.+delta*2000.
    bounded = min(max(unbounded, 1.), 1200.)
    ticks = [math.floor(bounded+.5), 4]
    changed = ticks != [4, 4]
    return dict(plasticity_enabled=True, before_ticks=[4, 4], before_latent_ticks=[4., 4.],
                increments_s=[delta, .9], proposed_latent_ticks=[bounded, 4.], latent_ticks=[bounded, 4.],
                proposed_ticks=ticks, after_ticks=ticks, clipped_paths=[0] if unbounded != bounded else [],
                changed=changed, before_epoch=2, resulting_epoch=2+int(changed),
                before_revision='old', resulting_revision='new' if changed else 'old')


class OwnFeedbackTraceReadingTests(unittest.TestCase):
    def audit(self, rows, n=1, actor=0):
        return audit_trace(rows, n, actor, [20, 180], 4, .5)

    def test_one_receiver_uses_thirteen_actual_columns(self):
        value = self.audit(trace())
        self.assertEqual(value['actual_columns'], 13)
        self.assertEqual(value['origin_onset_ticks'], [23])
        self.assertEqual(value['delivered_onset_ticks'], [[27], [27]])
        self.assertFalse(value['full_P8_accepted'])

    def test_two_receivers_select_actor_without_using_peer(self):
        value = self.audit(trace(2, 1), 2, 1)
        self.assertEqual(value['actual_columns'], 14)
        self.assertEqual(value['all_receiver_onset_ticks'], [[91], [23]])

    def test_padding_and_incomplete_extra_or_nonfinite_samples_reject(self):
        original = trace()
        variants = [original[:-1], original+[original[-1]], [row+[0.] for row in original]]
        bad = copy.deepcopy(original);bad[30][5] = float('nan');variants.append(bad)
        bad = copy.deepcopy(original);bad[30][5] = float('inf');variants.append(bad)
        for rows in variants:
            with self.subTest(length=len(rows)), self.assertRaises(ValueError):
                self.audit(rows)

    def test_duplicate_tick_or_wrong_time_is_not_a_complete_trace(self):
        for col, value in ((0, 29.), (1, .99)):
            rows = trace();rows[30][col] = value
            with self.subTest(col=col), self.assertRaises(ValueError):
                self.audit(rows)

    def test_actual_whole_source_must_match_external_packet(self):
        rows = trace();rows[180][2] = 0.;rows[160][2] = 1.
        with self.assertRaisesRegex(ValueError, 'actual_source_packet'):
            self.audit(rows)

    def test_peer_feedback_substitution_and_wrong_actor_reject(self):
        rows = trace(2, 1)
        with self.assertRaisesRegex(ValueError, 'own_receiver_feedback_source'):
            self.audit(rows, 2, 0)
        rows = trace(2, 0);origin = layout(2)['origin']
        rows[23][origin] = 0.;rows[91][origin] = 1.
        with self.assertRaisesRegex(ValueError, 'own_receiver_feedback_source'):
            self.audit(rows, 2, 0)

    def test_delivery_onsets_ends_and_censored_tail_are_checked(self):
        variants = []
        rows = trace();rows[27][11] = 0.;rows[26][11] = 1.;variants.append(rows)
        rows = trace();rows[28][11] = 1.;variants.append(rows)
        rows = trace()
        for col in (8, 9, 10):rows[600][col] = 1.
        variants.append(rows)
        for rows in variants:
            with self.subTest(), self.assertRaises(ValueError):
                self.audit(rows)

    def test_analytic_separated_edges_recompute_nonzero_increment_in_both_layouts(self):
        journal, rules, expected = analytic()
        for n in (1, 2):
            value = audit_rule(trace(n), n, journal, rules, .5)
            self.assertEqual(value['local_event_records'], 4)
            for actual, target in zip(value['increments_s'], expected):
                self.assertAlmostEqual(actual, target, places=14)

    def test_analytic_coincident_edges_include_cross_event_term(self):
        journal, rules, expected = analytic(True)
        value = audit_rule(trace(coincident=True), 1, journal, rules, .5)
        self.assertEqual(value['local_event_records'], 2)
        for actual, target in zip(value['increments_s'], expected):
            self.assertAlmostEqual(actual, target, places=14)

    def test_forged_event_identity_state_delta_and_missing_edge_reject(self):
        journal, rules, _ = analytic()
        variants = []
        for field, value in (('tick', 23), ('path', 1), ('time', .99), ('arrival_edge', False), ('delay_increment_s', .01)):
            bad = copy.deepcopy(journal);bad['local_events'][0][field] = value;variants.append(bad)
        bad = copy.deepcopy(journal);bad['local_events'][2]['before']['arrival'] += .1;variants.append(bad)
        bad = copy.deepcopy(journal);bad['local_events'].pop();variants.append(bad)
        for bad in variants:
            with self.subTest(), self.assertRaises(ValueError):
                audit_rule(trace(), 1, bad, rules, .5)

    def test_fractional_rounding_clipping_and_fixed_last_path(self):
        for delta in (.0004, .0001, -1., 1.):
            edit = edit_fixture(delta)
            with self.subTest(delta=delta):
                value = audit_edit(edit, [delta, .9], [4, 4], [4., 4.])
                self.assertEqual(value['after_ticks'][-1], 4)
                self.assertEqual(value['changed'], edit['changed'])
        self.assertEqual(audit_edit(edit_fixture(.0001), [.0001, .9], [4, 4], [4., 4.])['latent_ticks'][0], 4.2)

    def test_forged_edit_physical_readback_latent_epoch_revision_and_clipping_reject(self):
        original = edit_fixture()
        variants = []
        for field, value in (('before_ticks', [5, 4]), ('after_ticks', [4, 4]), ('changed', False),
                             ('latent_ticks', [4., 4.]), ('proposed_ticks', [5, 5]),
                             ('resulting_epoch', 2), ('resulting_revision', 'old'), ('clipped_paths', [0])):
            bad = copy.deepcopy(original);bad[field] = value;variants.append(bad)
        for bad in variants:
            with self.subTest(), self.assertRaises(ValueError):
                audit_edit(bad, [.0004, .9], [4, 4], [4., 4.])

    def test_csv_file_is_read_without_invented_column(self):
        rows = trace()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'actual.csv'
            path.write_text(''.join(','.join(map(str, row))+'\n' for row in rows), encoding='utf-8')
            self.assertEqual(read_trace(path, 1), rows)
            with self.assertRaises(ValueError):
                read_trace(path, 2)
