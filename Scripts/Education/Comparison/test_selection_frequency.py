"""Check the reported frequency spread independently from the event lists."""
import math
import unittest
from collections import Counter
from unittest.mock import patch
import numpy as np
import selection_frequency as freq


class RateTests(unittest.TestCase):
    def test_selected(self):
        summary, detail = freq.generate()
        self.assertEqual(Counter(x[7] for x in summary), {'pass': 78, 'silent': 30, 'single': 4, 'unmeasured': 8})
        for name, records in [('Frequency', summary), ('Frequency-Detail', detail)]:
            stored = freq.rows(f'Model-History/{name}.csv')
            self.assertEqual([list(r.values()) for r in stored],
                             [['' if v is None else str(v) for v in x] for x in records])
        for r in freq.rows('Model-History/Selection.csv'):
            if int(r['count'] or 0) < 2:
                continue
            series = freq.trains(r)
            rates = [1000 / np.mean(np.diff(x)) for x in series.values()]
            spread = max(abs(a - b) * 100 / min(a, b) for a in rates for b in rates)
            row, = [x for x in summary if x[1:3] == [r['group'], r['case']]]
            self.assertAlmostEqual(row[6], spread, places=9)
            for x in detail:
                if x[1:3] == row[1:3]:
                    self.assertTrue(math.isclose(x[-1], 1000 / np.mean(np.diff(series[x[6]])), rel_tol=1e-12))

    def test_frequency_can_fail_despite_small_delay(self):
        sample = dict(count='2', group='probe', case='unit', max_event_ms='0.2')
        trains = dict(MATLAB=np.array([0., 10.]), PulseLib=np.array([0., 10.2]), Article=np.array([0., 10.]))
        with patch.object(freq, 'trains', return_value=trains):
            status, spread, _ = freq.compare(sample)
            self.assertEqual(status, 'outside')
            self.assertAlmostEqual(spread, 2)
            trains['Article'] = np.array([0., 0.])
            with self.assertRaises(ValueError):
                freq.compare(sample)


if __name__ == '__main__':
    unittest.main()
