import unittest
from ..exchange_sites import paths, same


class TestExchange(unittest.TestCase):
    def test_isolate(self):
        a,b=[22,30,0,1,86e6,86e6,1,1],[23,31,0,1,70e6,84e6,.99,1.02]
        x=paths(a,b)
        self.assertEqual(x['sites'],[23,31,0,1,86e6,86e6,1,1])
        self.assertEqual(x['parameters'],[22,30,0,1,70e6,84e6,.99,1.02])
        with self.assertRaises(ValueError):paths(a,[23,31,0,2,*b[4:]])

    def test_limiter(self):
        q=dict(high=.12,low=.11,limiter=2)
        same(q,dict(training='.11 .12 2'))
        with self.assertRaises(ValueError):same(q,dict(training='.11 .12 4'))
