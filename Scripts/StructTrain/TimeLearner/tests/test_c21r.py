"""C21R gate. Use only synthetic rows and no test packet for forecasts."""
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
from .. import packet_family_study as s
from .. import predict_c21r as r


class C21R(unittest.TestCase):
    def test_isolated_mode(self):
        q=s.packet((20,70,260,520))
        d=SimpleNamespace(target=q,calibration=[q]*17)
        cfg=dict(methods=['A-early','D-early','D-pair','A-restore','D-restore'],design='a',sealed='z',binary='x')
        with patch.object(s,'sealed',return_value=(dict(design='a',sealed='z'),d,None)), \
                patch.object(s,'read',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'wrong D333'):
                s.job(Path('.'),'A-early','train')
            job=s.job(Path('.'),'D-early','train')
            self.assertEqual(job['baseline'],7)
            with self.assertRaisesRegex(ValueError,'wrong D336'):
                s.job(Path('.'),'A-restore','train')
            self.assertEqual(s.job(Path('.'),'D-restore','train')['baseline'],8)
            with self.assertRaises(ValueError):
                s.job(Path('.'),'D-restore','cold',dict(variant='D-early'))
            self.assertEqual(s.job(Path('.'),'D-pair','train')['baseline'],6)
            self.assertFalse(job['inputs'] or job['model'])
            with self.assertRaises(ValueError):
                s.job(Path('.'),'D-early','part0',dict(variant='D-pair'))

    def test_forecast(self):
        j=dict(train=True,target=[20,70,260,520],inputs=[],model='',calibration=[[20,75,260,520]]*16)
        with patch.object(r,'read',return_value=j), \
                patch.object(r.subprocess,'check_output',return_value='accepted 0.1') as exe:
            self.assertEqual(r.forecast(Path('.'),'test'),{'D-early':{'accepted':'0.1'}})
            self.assertEqual(exe.call_args[0][0],['test','D-early'])
            self.assertEqual(len(exe.call_args[1]['input'].splitlines()),17)
            for k,v in [('train',False),('inputs',[[1]]),('model','stored'),('calibration',[])]:
                with patch.dict(j,{k:v}),self.assertRaises(ValueError):
                    r.forecast(Path('.'),'test')
            self.assertEqual(exe.call_count,1)

    def test_reject_substitution(self):
        with patch.object(r,'sealed',return_value=(dict(design=r.DESIGN,sealed='new'),None,None)), \
                self.assertRaisesRegex(ValueError,'requires original'):
            r.prepare(Path('.'),'x',{},'test')
