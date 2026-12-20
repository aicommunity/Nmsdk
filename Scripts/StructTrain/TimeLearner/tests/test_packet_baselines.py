"""Guards for C15. Never pass a refused or mismatched fit to a test executable."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from .. import packet_baseline_reader as br
from ..common_temporal_comparison import packet, digest
from ..common_temporal_allocation import seal, verify_seal
from ..packet_project_worker import write


class ControlTest(unittest.TestCase):
    def test_refusal_has_no_inputs(self):
        ctrl = dict(mode='D-S', result={'refused':'training gap'})
        with patch.object(br.subprocess, 'check_output') as call:
            self.assertEqual(br.predict('never',None,ctrl)['status'], 'refused')
            call.assert_not_called()

    def test_only_training_rows_in_fit(self):
        job = dict(train=True, method='D', inputs=[[20,170,380,520]], model='', calibration=[1]*16)
        with patch.object(br.subprocess, 'run') as call:
            with self.assertRaisesRegex(ValueError, 'training data'):
                br.fit('never',job,'D-S')
            call.assert_not_called()

    def test_specific_method_and_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seal_dir = root/'sealed'
            decl = dict(name='C15',reserve_controls=True,reserve_early=True)
            c = seal(seal_dir, bytes(range(32)), [packet((20,105,347,520))], decl)
            d,_ = verify_seal(seal_dir,c)
            proof = dict(protocol=c['design'])
            ctrl = dict(mode='A-S', learning=digest([q.ticks for q in d.calibration]),
                        result={'accepted':'0.01', 'settings':'0 200 100 80 40 86 86 86 86'})
            with patch.object(br.subprocess, 'check_output') as call:
                with self.assertRaises(FileNotFoundError):
                    br.predict('never',root,ctrl)
                fn = root/'A-admission.json'
                write(fn,dict(method='D',proof=proof,sha=digest(proof)))
                with self.assertRaisesRegex(ValueError,'missing release'):
                    br.predict('never',root,ctrl)
                fn.unlink()
                write(fn,dict(method='A',proof=proof,sha=digest(proof)))
                with self.assertRaisesRegex(ValueError,'panel changed'):
                    br.predict('never',root,dict(ctrl,learning=digest([])))
                call.assert_not_called()
                call.return_value = '1 0.02\n'*32
                with self.assertRaisesRegex(ValueError,'incomplete readout'):
                    br.predict('never',root,ctrl)
