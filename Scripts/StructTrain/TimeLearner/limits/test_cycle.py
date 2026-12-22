"""Protocol invariants independent of the G observations. Run on a Linux worker."""
from collections import defaultdict
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits import cycle_compare as stats
from TimeLearner.limits.cycle_read import complete_records,read,sha,write,variants
from TimeLearner.limits.cycle_allocate import groups
from TimeLearner.limits.cycle_test import source_key


class ProtocolTests(unittest.TestCase):
    def test_paired(self):
        self.assertEqual(stats.exact(0,0),1.)
        self.assertEqual(stats.exact(8,0),1/128)
        self.assertEqual(stats.exact(0,8),stats.exact(8,0))
        self.assertEqual(stats.exact(3,3),1.)
        self.assertAlmostEqual(stats.wilson(0,16)[1],.19360768053,places=8)
        self.assertEqual(stats.bounds([({'k':.5},{}),({},{'k':.5})],'k',2),(-.5,.5))
        s=[dict(task=i,stratum='short' if i<4 else 'long',x=int(i<4)) for i in range(8)]
        self.assertEqual(stats.paired(s,['x']),dict(x=.5,x_lo=.5,x_hi=.5))
        self.assertEqual(set(stats.paired(s[:7],['x'])),{'x'})
        with self.assertRaises(ValueError):
            stats.paired(s+[s[0]],['x'])

    def test_shared_graph(self):
        r=dict(identity='panel',graph='network')
        d=dict(binary='current')
        key=source_key('G02DT3-base',r,d)
        self.assertEqual(key,source_key('G02DT3-fixed',r,d))
        self.assertNotEqual(key,source_key('G02DT3-previous',r,dict(binary='previous')))
        self.assertNotEqual(key,source_key('G02DT3-base',dict(r,identity='other'),d))
        self.assertNotEqual(key,source_key('G02DT2-base',r,d))
        self.assertNotEqual(key,source_key('G02DT3-fixed',dict(r,graph='other'),d))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            rows={}
            original='G02DT3-base'
            for k in (original,'G02DT3-fixed'):
                f=root/(k+'.frozen')
                write(f,dict(d,arm=k))
                rows[k]=dict(r,seal=sha(f))
            for mode in ('panel','grid'):
                write(root/(original+'.'+mode+'.done'),dict(rows[original],source=original,wall=1,start=1))
            with self.assertRaises(ValueError):
                complete_records(root,rows)
            write(root/(original+'.flow.done'),dict(rows[original],source=original,wall=1,start=1))
            complete_records(root,rows)
            self.assertEqual(read(root/'G02DT3-fixed.flow.done')['source'],original)
            rows[original]['seal']='invalid'
            with self.assertRaises(ValueError):
                complete_records(root,rows)

    def test_allocation_and_incomplete_pairs(self):
        data=defaultdict(list)
        for i in range(16):
            task='G%02d'%(i+1)
            for a in groups(i):
                for v in variants(a):
                    ok=(a=='DT3' and (v in ('base','fixed') or i>=8)) or (a=='AT3' and v!='joint')
                    row=dict(source=task+a+'-'+v,arm=a,task=task,variant=v,admitted=int(ok),
                             state='model' if ok else 'gap',controlled=int(ok),solved=int(ok and not (a=='DT3' and v=='base' and i<8)),
                             rule=a[1],stratum='long' if i%2==0 else 'short')
                    if ok:
                        row.update(n_negative=32,n_positive=9,miss=0,fp=1-row['solved'],false_near=1-row['solved'],false_remote=0,
                            pos_error=0,early_trials=0,repeated_trials=0,grid_solved=1,grid_miss=0,
                            false=0,positive=441,negative=69290,margin_ppm=1.,train_margin_ppm=2.,
                            total_physical=2,total_cpu=3.,signal='y',graph='g')
                    data['attempts'].append(row)
        with patch.object(stats,'B',100),patch.object(stats,'adaptation'):
            stats.compare(data)
        family={r['arm']+r['left']:r for r in data['effects'] if r['primary']}
        self.assertEqual(len(family),4)
        self.assertEqual(family['DT3fixed']['both'],16)
        self.assertEqual(family['DT3fixed']['win'],8)
        self.assertAlmostEqual(family['DT3fixed']['holm'],3/128)
        self.assertEqual(family['AT3joint']['loss'],16)
        self.assertNotIn('fn_rate',family['AT3joint'])
        self.assertEqual(family['AT3joint']['fn_rate_worst_hi'],1.)
        self.assertEqual(family['AT3joint']['fn_rate_worst_lo'],0.)


if __name__=='__main__':
    unittest.main()
