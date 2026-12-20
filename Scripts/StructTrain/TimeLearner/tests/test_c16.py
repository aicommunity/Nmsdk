"""Tests of frozen C16 comparison, using synthetic data only."""
import unittest
from unittest.mock import patch
from .. import allocate_c16 as a
from .. import compare_c16 as c


class ComparisonTest(unittest.TestCase):
    def test_strata(self):
        rows=[dict(kind=k,spikes=([630] if i==0 else []))
              for k,n in [('second',4),('third',4),('both',8),('other',16)]
              for i in range(n)]
        self.assertEqual(c.groups(rows),dict(second=1,third=1,both=1,other=1))
        rows[0]['kind']='third'
        with self.assertRaisesRegex(ValueError,'group'):
            c.groups(rows)

    def test_spike_time_and_subthreshold_peak(self):
        a0=[dict(spikes=[],peak=.12)]*32+[dict(spikes=[660],peak=.15)]
        line='-1 0.12\n'
        ok='660 0.18\n'
        c.check_replay(a0,line*32+ok)
        for out in (line*31+ok,line*32+'661 .18\n',line*32+line,
                    '-1 .12000001\n'+line*31+ok):
            with self.assertRaises(ValueError):
                c.check_replay(a0,out)

    def test_predecessor(self):
        with patch.object(a,'sealed',return_value=(
                dict(design=a.PARENT,sealed='wrong'),None,None)):
            with self.assertRaisesRegex(ValueError,'S25-N'):
                a.history(None)

    def test_projection_match(self):
        row=' 11 544 1 540 544 -1 0.01 0.01\n'
        with patch.object(c.subprocess,'check_output',
                          return_value=('0'+row)*14+('1'+row)*14) as run:
            self.assertEqual(len(c.projection(c.Path('.'),[20,70,200,520])),14)
            run.return_value=run.return_value.replace('1 11 544','1 11 543',1)
            with self.assertRaisesRegex(ValueError,'histories'):
                c.projection(c.Path('.'),[20,70,200,520])
