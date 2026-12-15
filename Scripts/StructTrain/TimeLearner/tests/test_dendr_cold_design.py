"""Cold design must not accept learned parameters or clipped maxima."""
from unittest import TestCase

from Scripts.StructTrain.TimeLearner import dendr_cold_design as design
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class ColdDesign(TestCase):
    def test_rounding(self):
        for k, expected in [(7,2),(8,2),(9,2),(10,2),(11,3),(12,3),(13,3),(14,3)]:
            self.assertEqual(design.section_count(k,4), expected)

    def test_delay_domain(self):
        for n in (False, 0, -1, 1.5):
            with self.assertRaises(EvidenceError):
                design.section_count(n,4)

    def test_no_trained_parent(self):
        raw = dict(kind='native_training_initial_state', training_started=True)
        with self.assertRaisesRegex(EvidenceError, 'requires_initial'):
            design._initial_parameters(raw,20000)
        raw.update(training_started=False, identity={'valid':True},
                   parameters=[dict(length=1,synapses=1,resistance=86e6)]*3+
                              [dict(length=2,synapses=1,resistance=86e6)])
        with self.assertRaisesRegex(EvidenceError, 'equal_inputs'):
            design._initial_parameters(raw,20000)

    def test_closed_timing_boundary(self):
        for k in (3,7):
            x = [0.]*11
            x[k] = .25
            self.assertEqual(design._third_peak(x,5),k)

    def test_missing_and_competing_maxima(self):
        for x in ([0.]*11, list(range(11)), [0.,0.,0.,1.,0.,0.,1.,0.,0.,0.,0.]):
            with self.assertRaisesRegex(EvidenceError,'unresolved_third'):
                design._third_peak(x,5)

    def test_proximal_assignment(self):
        x = [0.] + [0.,1.,2.,1.,0.]*4
        peaks = design.references(x,[1,6,11,16])
        self.assertEqual([p['tick'] for p in peaks],[3,8,13,18])
        x[7] = x[8]
        with self.assertRaisesRegex(EvidenceError, 'unresolved_reference'):
            design.references(x,[1,6,11,16])


class OneSection(TestCase):
    def test_require_unique_neighbor(self):
        for peaks in [[], [10], [12], [13,15]]:
            signal = [float(k in peaks) for k in range(22)]
            with self.assertRaisesRegex(EvidenceError, 'correction_ambiguous'):
                design._correct_one_section([0.]*22, signal, 10, 10, 512)

    def test_no_out_of_bounds_step(self):
        for current, peak in [(2,13),(510,7)]:
            v = [float(k == peak) for k in range(22)]
            with self.assertRaisesRegex(EvidenceError, 'correction_bounds'):
                design._correct_one_section([0.]*22, v, current, 10, 512)

    def test_pure_passive_add_remove(self):
        pulses = [float(10 <= i < 30)/86e6 for i in range(220)]
        before = design.inp.isolated(pulses, 10)
        peak = before.index(max(before))
        for step in (1,-1):
            anchor = peak+step*4
            length, after, record = design._correct_one_section(pulses,before,10,anchor,512)
            self.assertEqual(length,10+step)
            self.assertEqual(after,design.inp.isolated(pulses,length))
            self.assertLessEqual(record['max_error'],4.e-10)
            self.assertLessEqual(abs(record['after_tick']-anchor),2)

    def test_refuse_nonpassive_projection(self):
        pulses = [float(10 <= i < 30)/86e6 for i in range(220)]
        before = design.inp.isolated(pulses,10)
        anchor = before.index(max(before))-4
        before[2] += 1.e-6
        with self.assertRaisesRegex(EvidenceError, 'correction_prediction'):
            design._correct_one_section(pulses,before,10,anchor,512)
