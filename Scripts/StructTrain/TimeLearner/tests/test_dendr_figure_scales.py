from copy import deepcopy
import unittest
from Scripts.StructTrain.TimeLearner.dendr_figure_scales import checked_scales
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class CommonScales(unittest.TestCase):
    def specification(self):
        return dict(kind='dendr_timelearner2_common_figure_scales',schema_version=1,
            channels=[dict(case_id='case',channel=0,potential=[-1,3],response=[0,3])])

    def test_different_batches_keep_identical_common_ranges(self):
        expected=({('case',0):(-1,3)},{('case',0):(0,3)})
        for pair in [(0,2),(1,3)]:
            self.assertEqual(checked_scales(self.specification(),{('case',0):pair},{('case',0):pair}),expected)

    def test_incomplete_clipping_duplicate_and_nonfinite_scales_are_rejected(self):
        local={('case',0):(0,2)}
        for fault in ('missing','clip','duplicate','nan'):
            with self.subTest(fault=fault):
                s=deepcopy(self.specification())
                if fault=='missing':s['channels'][0]['case_id']='other'
                elif fault=='clip':s['channels'][0]['potential']=[0,1]
                elif fault=='duplicate':s['channels']*=2
                else:s['channels'][0]['potential'][0]=float('nan')
                with self.assertRaises(EvidenceError):checked_scales(s,local,local)
