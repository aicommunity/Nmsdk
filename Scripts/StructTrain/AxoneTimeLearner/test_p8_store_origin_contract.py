"""Regression for642's late Path/str mistake: fail before opening data."""
from pathlib import Path
import unittest
import p8_scientific_parent_reading as sequential
import p8_interleaved_parent_reading as interleaved


class StoreOriginContractTests(unittest.TestCase):
    def test_parent_readers_refuse_Path_before_opening_any_primary(self):
        for reader in (sequential,interleaved):
            with self.subTest(reader=reader.__name__):
                with self.assertRaisesRegex(ValueError,'explicit_original_store_root_string'):
                    reader.read_parent('nonexistent',{},'.',original_store_root=Path('C:/origin'))

    def test_shared_tail_refuses_Path_before_reading_any_Cal(self):
        with self.assertRaisesRegex(ValueError,'explicit_original_store_root_string'):
            sequential.read_calibrated_export(None,None,None,None,None,None,None,None,
                training_windows=0,original_store_root=Path('C:/origin'))


if __name__=='__main__':unittest.main()