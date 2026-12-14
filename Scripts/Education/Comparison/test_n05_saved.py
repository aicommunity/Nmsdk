"""Independent checks of project-level N05 measurements."""
from collections import defaultdict
import unittest
import numpy as np
from n05_saved import cells, folder, out, projects, rows, root


class SavedTests(unittest.TestCase):
    def test_displayed_signals(self):
        for name in projects:
            with np.load(out/(name+'.npz')) as recorded, np.load(root/f'Results/GUI-Replay/{name}.npz') as gui:
                self.assertEqual(len(gui), 5)
                for k in gui:
                    np.testing.assert_array_equal(gui[k], recorded[k])

    def test_events(self):
        series = defaultdict(list)
        for row in rows(folder+'Events.csv'):
            key = row['project'], row['cell'], row['implementation']
            events = series[key]
            self.assertEqual(len(events)+1, int(row['index']))
            on = float(row['on_ms'])
            if events:
                self.assertAlmostEqual(on-events[-1][0], float(row['interval_ms']))
            if row['off_ms']:
                off = float(row['off_ms'])
                self.assertGreater(off, on)
                self.assertAlmostEqual(off-on, float(row['duration_ms']))
            else:
                self.assertEqual((*key,len(events)+1), ('N05Profile','Renshaw','NArticleNeuron',122))
                self.assertFalse(row['duration_ms'])
                off = None
            events.append((on,off))
        self.assertEqual(len(series),18)
        for name in projects:
            with np.load(out/(name+'.npz')) as data:
                for c in cells:
                    for impl, signal in [('PulseLib','N'+c+'.LTZone.Output'), ('NArticleNeuron',c+'.Signal')]:
                        values = data[signal][:,0]
                        for index, direction in enumerate((1,-1)):
                            ticks = np.flatnonzero(np.diff(values,prepend=0)*direction > .5)
                            ms = [v[index] for v in series[name,c,impl] if v[index] is not None]
                            residual = (np.array(ms)+150)*8-ticks
                            self.assertTrue(np.all((residual>=-1e-8)&(residual<=1+1e-8)))
        for r in rows(folder+'Comparison.csv'):
            for j, field in enumerate(['starts','ends']):
                a,b = [np.array([v[j] for v in series[r['project'],r['cell'],r[k]] if v[j] is not None])
                       for k in ['left','right']]
                # No two candidate edges of the same kind are within the 0.5 ms matching window.
                for train in (a,b):
                    self.assertGreater(np.diff(train).min(),.5)
                matched = (abs(a[:,None]-b[None,:])<=.25).sum()
                self.assertEqual(int(r[field+'_paired']),matched)


if __name__ == '__main__':
    unittest.main()
