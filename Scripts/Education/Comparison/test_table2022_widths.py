import unittest
from table2022_widths import decode, paired, analyze, np, rows, folder, dest


class WidthTest(unittest.TestCase):
    def test_pulse_within_one_tick(self):
        on,off=decode(np.array([[-1.,-1.],[.0002,.0007]]),np.zeros(2),1000)
        np.testing.assert_allclose(paired(on,off),[[.0012,.0017,.0005]],rtol=0,atol=1.e-15)

    def test_cross_tick(self):
        on,off=decode(np.array([[.0002,-1.],[-1.,.0004]]),np.array([1.,0.]),1000)
        np.testing.assert_allclose(paired(on,off),[[.0002,.0014,.0012]],rtol=0,atol=1.e-15)

    def test_missing_and_invalid(self):
        with self.assertRaises(AssertionError):
            paired(np.array([1.]),np.array([]))
        with self.assertRaises(AssertionError):
            decode(np.array([[.0002,-1.]]),np.zeros(1),1000)
        with self.assertRaises(AssertionError):
            paired(np.array([.5,.75]),np.array([1.,2.]))

    def test_recorded(self):
        for name,fields,data in analyze():
            stored=rows(folder/(name+'.csv'))
            self.assertEqual(list(stored[0]),fields.split())
            self.assertEqual([list(r.values()) for r in stored],
                             [['' if v is None else str(v) for v in x] for x in data])
        signals=rows(folder/'Signals.csv')
        summaries=rows(folder/'Summary.csv')
        for hz in ('32000','64000'):
            actual=[x for x in summaries if x['Hz']==hz]
            self.assertEqual(len([x for x in actual if x['window']=='reset']),2)
            self.assertEqual(len([x for x in actual if x['window']=='response']),72)
            self.assertEqual(len([x for x in actual if x['window']=='pre']),72)
            old=rows(dest/('Common64/Measurements.csv' if hz=='64000' else 'Measurements.csv'))
            for r in old:
                if r['Hz']!=hz or r['case']=='IaF' or r['implementation'] not in (
                        'MATLAB','BioMidpoint','Bio2Midpoint','Article'):
                    continue
                group=[s for s in signals if s['Hz']==hz and s['model']==r['implementation']
                       and all(s[k]==r[k] for k in ('profile','group','case'))]
                self.assertEqual(sum(s['window']=='pre' for s in group),int(r['pre_events']))
                out=[s for s in group if s['window']=='response']
                self.assertEqual(len(out),int(r['count']))
                np.testing.assert_allclose([float(s['on_ms']) for s in out],
                    [float(t) for t in r['events_ms'].split(';') if t],rtol=0,atol=1.e-7)
                for s in group:
                    self.assertGreater(float(s['width_ms']),0)
                    self.assertAlmostEqual(float(s['off_ms'])-float(s['on_ms']),float(s['width_ms']))


if __name__=='__main__':
    unittest.main()
