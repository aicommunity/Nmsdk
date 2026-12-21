import unittest
from pathlib import Path
from unittest.mock import patch
from .. import packet_family_study as family


class DirectBranch(unittest.TestCase):
    def test_reserved_number(self):
        self.assertEqual(family.FAMILIES['direct'],12)
        self.assertEqual(family.FAMILIES['scale'],11)

    def test_reject_axon(self):
        conf=dict(methods=['A-direct'],design='a',sealed='b')
        with patch.object(family,'sealed',return_value=(conf,None,None)), patch.object(family,'read',return_value=conf):
            with self.assertRaisesRegex(ValueError,'wrong direct method'):
                family.job(Path('.'),'A-direct','train')

    def test_reject_fallback(self):
        proposal=dict(stability=dict(high=2,low=1,limiter=3),request={},baseline=12,
                      paired_contacts=True,fallback_step=2)
        with self.assertRaisesRegex(ValueError,'direct geometry'):
            family.settings('D-direct',proposal,dict(training='1 2 3'))
