"""Close inner pair is a geometric condition only. Never pool with unrestricted C32."""
import unittest
from .. import allocate_c33 as p
from ..common_temporal_allocation import allocate,allocation_options


class CloseDrawTests(unittest.TestCase):
    def test_support(self):
        opts=dict(reserve_early=True,reserve_controls=True,contrasts=True,
                  reserve_middle=True,require_middle=False)
        prior=[p.packet((20,110,220,520))]
        for name in ('C32','C33'):
            opts['name']=name
            opts['close_pair']=name=='C33'
            a=allocation_options(opts)
            self.assertEqual(a['close_pair'],name=='C33')
            d,_,_=allocate(bytes(range(32)),prior,**a)
            if name=='C33':
                gap=d.target.ticks[2]-d.target.ticks[1]
                self.assertTrue(42<=gap<=60)
                p.check_contrasts(d)

    def test_rejection(self):
        q=p.capacity('geometry 540 310 51 75\nrefused unresolved paired peaks\n')
        self.assertEqual(q,dict(refused='unresolved paired peaks'))

    def test_calibration(self):
        log=('geometry 540 310 51 75\nnominal -0.003\niteration 0 1 1 1 -0.003\n'
             'iteration 1 1.01 .99 1 .001\ntraining 0.1 0.101 1\n')
        self.assertEqual(p.capacity(log)['refused'],'training gap')
        q=p.capacity(log+'calibration .1 .101 1\naccepted .1005\n')
        self.assertEqual(q['steps'],1)
        self.assertEqual(q['settings'],'1 51 75 0 1 86000000 86000000 1.01 .99')
        self.assertEqual(q['accepted'],'.1005')
