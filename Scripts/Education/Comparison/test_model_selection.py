import unittest
from model_selection import events, generate, read, times

class SelectionTest(unittest.TestCase):
    def test_published_rows(self):
        rows=generate()
        actual=read('Model-History/Selection')
        self.assertEqual([[str(x) if x is not None else '' for x in r] for r in rows],
                         [list(r.values())[:-1] for r in actual])
        self.assertEqual(sum(r[11] is not None for r in rows),82)
        self.assertEqual(sum(r[12] is not None for r in rows),120)
        self.assertEqual(sum(r[-1] is True for r in rows),109)
        self.assertEqual(sum(r[11] is not None and r[-1] for r in rows),71)
        pace=[r for r in rows if r[1].startswith('Pace')]
        self.assertEqual(len(pace),9)
        self.assertTrue(all(r[7]==32000 and r[8]=='013-A_tol-0' and r[-1] for r in pace))
        pair=[r for r in rows if r[1]=='Y2021T200K2']
        self.assertEqual({r[2]:r[10] for r in pair},{'Motor':734,'Renshaw':2208})
        self.assertTrue(all(r[7]==32000 and r[8]=='016-B_50_long-0-tol9' and r[-1] for r in pair))
        failed=[r for r in rows if r[-1] is False]
        self.assertEqual(len(failed),11)
        self.assertTrue(all(r[12]>.0005 and r[11]<=.25 for r in failed))
        self.assertEqual(sum(r[0]=='N01' for r in failed),11)
        for group,hz in [('Electric',64000),('Pairs',128000)]:
            linked=[r for r in rows if r[1]==group]
            self.assertEqual(len(linked),4)
            self.assertTrue(all(r[7]==hz and r[-1] and r[11]<=.25 for r in linked))
            self.assertTrue(all(('Article2022' in r[6])==(group=='Pairs') for r in linked))
        size=[r for r in rows if r[1].startswith('SizeD')]
        self.assertEqual(len(size),20)
        self.assertEqual(sum(r[10] for r in size),93)
        self.assertTrue(all(r[7]==32000 and r[8].endswith('_tol-0') and r[-1] for r in size))
        n03=[r for r in rows if r[0]=='N03']
        self.assertEqual(len(n03),6)
        self.assertTrue(all(r[11] is not None and 0<=r[12]<=.0005 for r in n03))
        ff=[r for r in rows if r[1].startswith('FF')]
        self.assertEqual(len(ff),16)
        self.assertTrue(all(0<=r[12]<=.0005 for r in ff))
        self.assertEqual(sum(r[10] for r in ff if r[1]=='FF50'),495)
        for group in {r[1] for r in rows}:
            self.assertEqual(len({(r[7],r[8]) for r in rows if r[1]==group}),1)

    def test_disagreeing_cpp_pair(self):
        row=dict(zip(times,['0.15','0.15','0.30']),a='1',b='1',c='1')
        with self.assertRaises(ValueError):
            events(row,'abc')
        row[times[2]]='0.25'
        self.assertEqual(events(row,'abc'),(1,.25))
        row['b']='2'
        with self.assertRaises(ValueError):
            events(row,'abc')

    def test_no_spike_is_not_zero_delay(self):
        row=dict(zip(times,['']*3),a='0',b='0',c='0')
        self.assertEqual(events(row,'abc'),(0,None))
        row[times[0]]='0'
        with self.assertRaises(ValueError):
            events(row,'abc')

if __name__=='__main__':
    unittest.main()
