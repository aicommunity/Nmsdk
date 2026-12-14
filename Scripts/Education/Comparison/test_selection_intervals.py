import unittest
import numpy as np
from selection_intervals import generate, measure, rows


class IntervalTest(unittest.TestCase):
    def test_artifacts(self):
        tables = generate()
        for name,fields,data in tables:
            actual = rows('Model-History/'+name+'.csv')
            self.assertEqual(list(actual[0]),fields.split())
            self.assertEqual([list(r.values()) for r in actual],
                             [[str(v) for v in x] for x in data])
        summary,pairs,trains = [x[-1] for x in tables]
        self.assertEqual(sum(r[7] for r in summary),4879)
        self.assertEqual(sum(r[7] for r in pairs),14679)
        self.assertEqual(len(trains),14651)
        largest = max(summary,key=lambda x:x[8])
        self.assertEqual(largest[1:3],['N03T150','Mixed'])
        self.assertEqual(largest[9],17)
        self.assertAlmostEqual(largest[8],.14184248)
        for r in pairs:
            self.assertAlmostEqual(r[7]*r[-1],r[-2]-r[-3],places=9)

    def test_compensating_intervals(self):
        a = np.array([3.,4.,5.])
        top,_,_ = measure(dict(x=a,y=a+.25,z=np.array([3.,4.125,5.])))
        self.assertEqual(top[3],.125)
        self.assertEqual(top[-1],0)

    def test_order_and_count(self):
        a = np.array([1.,2.,3.])
        for bad in (a[:-1],a[::-1],np.array([1.,2.,2.]),np.array([1.,2.,np.nan])):
            with self.assertRaises(ValueError):
                measure(dict(x=a,y=a,z=bad))


if __name__=='__main__':
    unittest.main()
