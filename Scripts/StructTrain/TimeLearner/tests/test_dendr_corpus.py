"""Finite unbiased corpus sampling and independent actual-waveform parsing."""
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import dendr_corpus as corpus

SNAPSHOT = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/source-snapshot-v1'


class DendrCorpusTests(unittest.TestCase):
    def test_pinned_source_requests_do_not_relabel_old_ticks_as_measurements(self):
        for span in corpus.SPANS:
            a, b = [corpus.historical_request(SNAPSHOT, span, c) for c in corpus.CLOCKS]
            self.assertEqual(a['patterns'], b['patterns'])
            self.assertEqual(len(a['patterns']), 8)
            self.assertEqual(a['frequency_hz'], 2000)
            for pattern in a['patterns']:
                self.assertNotIn('expected_source_ticks', pattern)
                self.assertNotIn('expected_relative_ticks', pattern)
                self.assertEqual(pattern['isi_s'], [float(s) for s in pattern['historical_isi_decimal_s']])

    def test_sampler_known_stream_and_rejection_of_modulo_bias(self):
        rng = corpus.SplitMix64(0)
        self.assertEqual(rng.next(), 0xE220A8397B1DCDAF)
        self.assertEqual(rng.next(), 0x6E789E6AA1B965F4)
        with patch.object(rng, 'next', side_effect=[2**64-1, 5]) as draw:
            self.assertEqual(rng.below(10), 5)
            self.assertEqual(draw.call_count, 2)

    def test_negative_sets_are_finite_disjoint_and_keep_endpoints_and_minimum_isi(self):
        # A synthetic sampling domain, deliberately not a Native measurement.
        target = (2, 10, 27, 52); historical = {target, (2, 14, 33, 52)}
        excluded = set(historical)
        cal, ca = corpus._negative_group(25, 'Cal', 16, target, excluded)
        test, te = corpus._negative_group(25, 'Test', 256, target, excluded)
        self.assertEqual(len(set(cal+test)), 272)
        self.assertTrue(set(cal+test).isdisjoint(historical))
        for ticks in cal+test:
            self.assertEqual((ticks[0], ticks[-1]), (target[0], target[-1]))
            self.assertTrue(all(b-a >= 4 for a,b in zip(ticks,ticks[1:])))
        repeat = set(historical)
        self.assertEqual(corpus._negative_group(25,'Cal',16,target,repeat), (cal,ca))
        self.assertEqual(corpus._negative_group(25,'Test',256,target,repeat), (test,te))
        self.assertLessEqual(ca['candidate_attempts'], 1000000)
        self.assertLessEqual(te['candidate_attempts'], 1000000)

    def test_trace_reader_derives_events_and_detects_changed_width_or_missing_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve()/'trace.csv'
            def write(width=2, count=3001):
                with path.open('w', newline='', encoding='ascii') as stream:
                    writer = csv.writer(stream);writer.writerow(['tick','relative_time_s','stimulus'])
                    for tick in range(count):
                        writer.writerow([tick,tick/2000,int(any(a<=tick<a+width for a in (2,11,28,53)))])
            write()
            value = corpus._trace_observation(path, 2000)
            self.assertEqual(value['actual_onset_ticks'], [2,11,28,53])
            self.assertEqual(value['sample_count'], 3001)
            write(width=3)
            with self.assertRaisesRegex(ValueError,'incomplete_packet'):
                corpus._trace_observation(path, 2000)
            write(count=3000)
            with self.assertRaisesRegex(ValueError,'incomplete_packet'):
                corpus._trace_observation(path, 2000)

    def test_adjacent_physical_pulses_keep_four_real_firings_and_three_edges(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory).resolve()/'adjacent.csv';starts=(2,4,27,52)
            with path.open('w',newline='',encoding='ascii') as stream:
                writer=csv.writer(stream)
                writer.writerow(['tick','relative_time_s','stimulus','one_shot_end_time_s','next_spike_index'])
                for tick in range(3001):
                    active=next((i for i,t in enumerate(starts) if t<=tick<t+2),None)
                    index=sum(t+2<=tick for t in starts)
                    end=0 if active is None else (starts[active]+2)/2000
                    writer.writerow([tick,tick/2000,int(active is not None),end,index])
            value=corpus._trace_observation(path,2000)
            self.assertEqual(value['actual_pulse_start_ticks'],list(starts))
            self.assertEqual(value['actual_onset_ticks'],[2,27,52])
            self.assertEqual(value['pulse_high_sample_counts'],[4,2,2])
            self.assertEqual(value['total_high_sample_count'],8)
            self.assertTrue(value['adjacent_pulses_form_continuous_high_segment'])


if __name__ == '__main__':
    unittest.main()
