"""Response thresholds apply separately to every pair of models."""
import unittest
from matrix_pairs import assess


class Criteria(unittest.TestCase):
    def test_subthreshold_without_relay_port(self):
        from unittest.mock import patch
        import matlab2022 as mat
        import numpy as np
        class PotentialsOnly:
            ports=[]
            key='dense'
            mode='B_matrix'
            def read(self,name,port=1):
                t=np.array([0.,.09,.1,.101,.102,.2])
                return t,np.array([0,0,1,0,0,0] if port==1 else [0,-.07,-.07,0,.01,-.07])
        cases=[q for q in mat.mapping(True) if q[0].startswith(('Fig6','Fig7')) and q[-1]=='paper']
        self.assertEqual(len(cases),26)
        measures=[]
        trace=np.zeros((3,10))
        trace[:,1]=[0,1,100]
        trace[:,8:]=-1
        with patch.object(mat,'mapping',return_value=cases), patch.object(mat.np,'loadtxt',return_value=trace):
            mat.process(PotentialsOnly(),measures,[],[],'Midpoint/S4',8000)
        self.assertEqual(len(measures),26)
        for r in measures:
            self.assertEqual(r[12:15],['disabled',0,0])

    def test_silent(self):
        no=(0,0,0,None,None)
        self.assertTrue(assess(no,(0,0,.0005,None,None))[-1])
        for other in [(1,0,0,None,None),(0,0,.000501,None,None),(0,1,0,2,None)]:
            self.assertFalse(assess(no,other)[-1])
            self.assertFalse(assess(other,no)[-1])

    def test_pulses(self):
        one=(0,1,0,2,None)
        self.assertTrue(assess(one,(0,1,0,2.25,None))[-1])
        self.assertFalse(assess(one,(0,1,0,2.251,None))[-1])
        self.assertFalse(assess(one,(0,2,0,2,100))[-1])
        self.assertTrue(assess((0,2,0,2,100),(0,2,0,2,101))[-1])
        self.assertFalse(assess((0,2,0,2,100),(0,2,0,2,101.01))[-1])

    def test_two_matches_do_not_imply_three(self):
        m,p,a=[(0,1,0,t,None) for t in (2,1.8,2.2)]
        self.assertTrue(assess(m,p)[-1] and assess(m,a)[-1])
        self.assertFalse(assess(p,a)[-1])


if __name__=='__main__':
    unittest.main()
