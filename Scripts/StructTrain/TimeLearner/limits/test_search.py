"""Protocol tests with synthetic inputs. Run outside the prospective cohort."""
from collections import defaultdict
import random
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_allocate import reserve
from TimeLearner.limits.search_fit import reserved_neighbours
from TimeLearner.limits.search_read import grid_needed,validate_outputs
from TimeLearner.limits.search_compare import paired_limits,streams,exact,adjust


class StudyTests(unittest.TestCase):
    def test_assignment(self):
        # The middle position is feasible individually but blocks both neighbours.
        pool=[(20,120,280,520),(20,135,280,520),(20,150,280,520)]
        # Radius 30 in T would overlap. Test separated unit neighbourhoods in E.
        edge=[(20,65,194,520)]
        plan=dict(assignments=[dict(nodes={'AE3':4})]*3)
        with self.assertRaises(ValueError):
            reserve([pool,edge],{pool[0]},set(),plan,random.Random(2))
        with self.assertRaises(ValueError):
            reserve([pool,edge],set(),{edge[0]},plan,random.Random(2))
        for seed in range(8):
            cases=reserve([pool,edge],set(),set(),plan,random.Random(seed))
            self.assertEqual({q for q,ring in cases},{pool[0],pool[2],edge[0]})
            self.assertTrue(all(not a[1]&b[1] for i,a in enumerate(cases) for b in cases[i+1:]))
            self.assertEqual(cases,reserve([pool,edge],set(),set(),plan,random.Random(seed)))

    def test_roles(self):
        t=(20,150,280,520)
        plan=dict(assignments=[dict(nodes={'DT3':17})])
        self.assertEqual(reserve([[t],[]],{(20,149,280,520)},set(),plan,random.Random(1))[0][0],t)
        with self.assertRaises(ValueError):
            reserve([[t],[]],{(20,140,280,520)},set(),plan,random.Random(1))
        pair=reserved_neighbours(dict(target=t,order_seed=55))
        self.assertEqual(len(set(pair)),2)
        self.assertEqual({i for a in pair for i in [1,2] if a[i]!=t[i]},{1,2})

    def test_maps(self):
        self.assertTrue(grid_needed('H01DT3-h_pair'))
        self.assertTrue(grid_needed('H17AE3-h_stem'))
        self.assertFalse(grid_needed('H03AT3-h_base'))
        self.assertFalse(grid_needed('H01AT3-h_fixed'))
        self.assertFalse(grid_needed('H01DT2-h_base'))

    def test_intervals(self):
        lo,hi=paired_limits(0,0,16)
        self.assertLess(lo,-.20)
        self.assertAlmostEqual(lo,-hi)
        self.assertAlmostEqual(hi,1-.0125**(1/16))
        self.assertGreater(paired_limits(16,0,16)[0],.5)
        self.assertEqual(exact(0,0),1.)
        s=[dict(p=p) for p in (1.,.04,.01,.001,.02)]
        adjust(s)
        self.assertEqual([x['holm'] for x in s],[1.,.08,.04,.005,.06])

    def test_flows(self):
        data=defaultdict(list)
        data['effects'].append(dict(primary=True,left='DT3-h_base',right='AT3-h_base'))
        groups={}
        for arm in ['AT3','DT3']:
            key=arm+'-h_base'
            groups[key]=[dict(task=f'H{i:02}',source=f'H{i:02}'+key) for i in range(1,17)]
            for i in [1,2,3]:
                for trial in ['flow','flow2'] if i<3 else ['flow']:
                    for policy in ['embedded','whole']:
                        miss=int(arm=='AT3')
                        data['streams'].append(dict(source=f'H{i:02}'+key,trial=trial,policy=policy,
                            task=f'H{i:02}',seconds=20,actual=10,miss=miss,hit=10-miss,extra=3,
                            repeat=0,retained=9,retained_hit=8,accidental=1,ambiguous=0,on_grey=0,
                            per_s=.15,max_ms=1,valid=str(i),design=str(i)+trial))
        data['assignments']=[dict(admitted=0)]*124
        validate_outputs(data)
        streams(data,groups)
        for row in data['flow_effects']:
            self.assertEqual(row['measured'],5)
            if row['limit']==.5:
                self.assertEqual(row['targets'],3)
                self.assertAlmostEqual(row['miss_rate'],-.1)
            else:
                self.assertEqual(row['excluded'],6)
                self.assertIsNone(row['miss_rate'])
        data['streams'][0]['design']='changed'
        with self.assertRaises(ValueError):
            validate_outputs(data)


if __name__=='__main__':
    unittest.main()
