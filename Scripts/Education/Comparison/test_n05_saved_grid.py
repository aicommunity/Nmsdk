import unittest
from collections import Counter
import numpy as np
from n05_saved_grid import analyze, folder, rows, out, projects, grid, cells


class GridTest(unittest.TestCase):
    def test_artifacts(self):
        for name,fields,data in analyze():
            stored = rows(folder+name+'.csv')
            self.assertEqual(list(stored[0]),fields.split())
            self.assertEqual([list(r.values()) for r in stored],
                             [['' if v is None else str(v) for v in x] for x in data])
        records = rows(folder+'Repeat.csv')
        self.assertEqual(Counter((r['project'],int(r['Hz'])) for r in records),
                         Counter({(p,h):2 for p in projects for h in grid(p)}))
        for p in projects:
            with np.load(out.parent/(p+'.npz')) as file:
                source = file['PGenerator.Output'][:,0]
            for h in grid(p):
                with np.load(out/f'{p}-{h}.npz') as raw:
                    np.testing.assert_array_equal(raw['PGenerator.Output'][:,0],np.repeat(source,h//8000))

    def test_baseline(self):
        original = rows('Results/N05-Saved/Comparison.csv')
        subset = [r for r in rows(folder+'Comparison.csv') if r['Hz']=='8000']
        self.assertEqual(len(original),18)
        for x,y in zip(original,subset,strict=True):
            for key in set(x)&set(y):
                self.assertEqual(x[key],y[key],key)

    def test_return_coefficient(self):
        from n05_saved_return import location, rates
        records = rows(location+'Comparison.csv')
        for hz in rates:
            for k in ('1','2'):
                subset = [r for r in records if r['coefficient']==k and int(r['Hz'])==hz]
                self.assertEqual(len(subset),6)
                if hz>=64000:
                    self.assertEqual({r['pass_edges'] for r in subset},{str(k=='1')})
                    if k=='1':
                        for r in subset:
                            n = 7 if r['cell']=='Motor' else 42
                            self.assertEqual(int(r['starts_paired']),n)
                            self.assertEqual(int(r['ends_paired']),n)

    def test_sensitivity(self):
        records = rows(folder+'Sensitivity.csv')
        def check_pair(hz,series):
            group = [r for r in records if r['implementation']=='NArticleNeuron'
                     and r['series']==series and int(r['Hz'])==hz]
            self.assertEqual({r['cell'] for r in group},set(cells))
            return all(r['pass_edges']=='True' for r in group)
        self.assertTrue(check_pair(32000,'016-B_50-0'))
        self.assertFalse(check_pair(32000,'016-B_50_fine-0'))
        self.assertFalse(check_pair(64000,'016-B_50-0'))
        self.assertTrue(check_pair(64000,'016-B_50_fine-0'))


if __name__ == '__main__':
    unittest.main()
