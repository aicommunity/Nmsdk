"""Regression checks for the measured N01 controls and the 11 matched conditions."""
import unittest
from n01_factors import dest
from n01_factor_results import rows, series, design, np
from n01_profiles import folder

class FactorTest(unittest.TestCase):
    def test_isolation(self):
        for batch in design()['batches']:
            runs=dict(series(batch))
            self.assertEqual(len(runs),6)
            x=runs['Base']
            for name in ['GridEnd','FourSteps','Euler']:
                self.assertFalse(np.array_equal(x['ref_body_au'],runs[name]['ref_body_au']))
            self.assertFalse(np.array_equal(x['filter_au'],runs['Profile']['filter_au']))
            self.assertTrue(np.all(runs['GridEnd']['ref_offset_s'][runs['GridEnd']['ref_event']>0]==1/32000))

    def test_feedback(self):
        records=rows(dest/'Feedback.csv')
        self.assertEqual(len(records),12)
        for r in records:
            delta=float(r['first_change_s'])-float(r['first_spike_s'])
            self.assertTrue(0<=delta<=1/32000)
        control=[r for r in rows(dest/'Timing.csv') if r['variant']=='OpenLoop']
        self.assertEqual(len(control),3)
        for r in control:
            self.assertEqual((r['native'],r['article']),('1','1'))
            self.assertEqual((r['native_final'],r['article_final']),('1.0','1.0'))

    def test_both_zones(self):
        timing=rows(folder/'Timing.csv')
        curves=rows(folder/'Curves.csv')
        for e in ('7','9'):
            def index(data,zone):
                return {(r['group'],r['cell']):r for r in data if r['zone']==zone and r['e']==e}
            for data,metric in [(timing,'native_article_ms'),(curves,'native_article_au')]:
                a,b=[index([r for r in data if r.get('signal','body_au')=='body_au'],z)
                     for z in ('Midpoint','Profile')]
                self.assertEqual(len(a),11)
                self.assertEqual(set(a),set(b))
                for k in a:
                    self.assertLess(float(b[k][metric]),float(a[k][metric]))
                for group in (a,b):
                    if data is timing:
                        self.assertEqual(sum(int(r['count']) for r in group.values()),204)
                        self.assertTrue(all(r['pass_events']=='True' for r in group.values()))
                    else:
                        self.assertTrue(all(r['pass_curve']=='False' for r in group.values()))

if __name__=='__main__':
    unittest.main()
