import unittest
from linked_curves import generate, boundary, metrics, read, dest, np, anchors

class LinkedTest(unittest.TestCase):
    def test_both_grids(self):
        t=np.array([0.,1.])
        u=np.array([0.,.5,1.])
        # A peak at an intermediate time would be missed by checking only t.
        for a,b in [(t,u),(u,t)]:
            v=metrics(a,(a==.5).astype(float),b,(b==.5).astype(float))
            self.assertEqual(v[:3],[1.,500.,500.])

    def test_reference_tables(self):
        detail,summary=generate()
        for name,rows in [('Pairs',detail),('Comparison',summary),('Boundary',boundary())]:
            self.assertEqual([[str(v) if v is not None else '' for v in x] for x in rows],
                             [list(x.values())[:-1] for x in read(dest+name)])
        sources={(r['group'],r['case']):r for r in anchors()}
        for s,g,c,hz,field,pair,n,m,gap,*values in detail:
            r=sources[g,c]
            if hz==int(r['Hz']):
                self.assertEqual(n,m)
                self.assertEqual(n,int(r['matlab_n']))
                col={'MP':'matlab_native_ms','MA':'matlab_reference_ms','PA':'native_reference_ms'}[pair]
                self.assertAlmostEqual(gap,float(r[col]),delta=2e-6)
            folder=r['protocol'].split('/')[-1][:-5]
            if pair=='PA':
                if folder=='Multistate':continue
                old,=[x for x in read('Results/'+folder+'/BetweenCpp') if x['id']==c and int(x['Hz'])==hz]
                self.assertAlmostEqual(float(old['max_abs_au']),values[0],delta=1e-10)
            else:
                impl='PulseLib' if pair=='MP' else 'NArticleNeuron'
                old,=[x for x in read('Results/'+folder+'/Comparison')
                      if x['implementation']==impl and int(x.get('Hz',x.get('cpp_Hz')))==hz
                      and x.get('series',s)==s and x.get('mode',s.split('-')[1])==s.split('-')[1]
                      and x.get('cell',r['matlab_cell'].split('/')[1])==r['matlab_cell'].split('/')[1]]
                error=float(old.get('max_abs_au',old.get('max_error_au')))
                self.assertAlmostEqual(error,values[-1 if g=='Pairs' else -2],delta=1e-9)

    def test_boundary(self):
        rows=boundary()
        self.assertTrue(all(x[-1] is None for x in rows if x[0]==64000))
        for cell,number in [('LongA',22),('LongB',14)]:
            x=next(x for x in rows if x[:2]==[128000,cell] and x[-2])
            self.assertEqual(x[2],number)
            if cell=='LongA':
                self.assertTrue(-7<x[7]<0<x[8]<4)
                self.assertEqual(x[6],x[-1])

if __name__=='__main__':unittest.main()
