import unittest
from ..fit_order import difference, summary, signature


class OrderTests(unittest.TestCase):
    def test_paired(self):
        t=dict(record='measured',onsets=[540],fp=0,synapses=3,rc=4,stem=0,graph='T')
        x=dict(synapses=12,rc=0,stem=0)
        data={'a':dict(left=t,right=x),'b':dict(left=None,right=x),
              'c':dict(left=t,right=dict(t,fp=1,onsets=[545]))}
        r=difference(data,'left','right')
        self.assertEqual(r['rc'],[8,4])
        self.assertEqual(r['synapses'],[6,15])
        self.assertEqual(r['right_only'],['b'])
        self.assertEqual(r['observed'],['c'])
        self.assertEqual(r['fp'],[0,1])
        self.assertEqual(r['shifts'],{'c':[[540],[545]]})
        self.assertEqual(summary(data)['right']['missing'],['a','b'])
        self.assertEqual(summary(data)['left']['absent'],['b'])

    def test_declared_nominals(self):
        q=dict(unit_links=[540,450,228,40],synapse_ohms=[86000000]*4,
               gain=2.1598832842500046,turn_on=.019279869369902336)
        self.assertEqual(signature(q)['rc'],0)
        self.assertEqual(signature(dict(q,gain=2.2,turn_on=.019))['stem'],2)
        r=dict(length=45,site=24,resistance=344000000,moved=2,direction=-1)
        self.assertEqual(signature(r),dict(units=45,synapses=12,rc=0,stem=0))
        c=dict(length=42,middle_contacts=1,resistance=86000000,shared_resistance=45000000,
               middle_scale=.995,distal_scale=1.)
        self.assertEqual(signature(c),dict(units=42,synapses=3,rc=2,stem=0))
