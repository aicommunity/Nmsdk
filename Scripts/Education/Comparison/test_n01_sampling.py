"""Verify the decomposition analytically and against recorded complete traces."""
import json,unittest
from n01_sampling import analysis,components,directory,rows,np,profiles
from n01_sampling_run import design

class SamplingTest(unittest.TestCase):
    def test_corner(self):
        # A triangular peak vanishes on the 2-point grid, together with a known offset.
        total,loss,rest=components(np.array([0,.5,1]),np.array([0,2,0]),np.array([0,1]),np.array([1,1]))
        np.testing.assert_array_equal(total,[-1,1,-1])
        np.testing.assert_array_equal(loss,[0,2,0])
        np.testing.assert_array_equal(rest,[-1,-1,-1])

    def test_repeats(self):
        path=directory/'Profile'
        self.assertEqual(json.loads((path/'Grid.json').read_text()),design())
        checks=rows(path/'Repeat.csv')
        self.assertEqual(len(checks),6)
        for batch in design()['batches']:
            group=[r for r in checks if r['group']==batch['group']]
            self.assertEqual([r['trial'] for r in group],['1','2'])
            self.assertEqual(len({r['numeric_sha256'] for r in group}),1)

    def test_traces(self):
        for name,data,n in zip(['Decimation','Onsets','Solver'],analysis(),[21,567,108],strict=True):
            stored=rows(directory/(name+'.csv'))
            self.assertEqual(len(data),n)
            for record,r in zip(data,stored,strict=True):
                for v,s in zip(record,r.values(),strict=True):
                    if isinstance(v,str):self.assertEqual(v,s)
                    else:np.testing.assert_allclose(float(s),v,rtol=1e-12,atol=1e-13)

    def test_match_original(self):
        original=rows(profiles/'Curves.csv')
        checks=0
        for r in rows(directory/'Solver.csv'):
            if r['Hz']!='32000' or r['model']=='Article':continue
            match,=[x for x in original if x['zone']==r['model'] and x['signal']=='body_au'
                    and all(x[k]==r[k] for k in ['group','cell','e'])]
            self.assertAlmostEqual(abs(float(r['total_au'])),float(match['maximum_au']),places=12)
            checks+=1
        self.assertEqual(checks,44)

if __name__=='__main__':unittest.main()
