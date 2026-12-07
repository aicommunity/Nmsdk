"""Finite per-volume admission; no source archive or scientific verdict changes."""
import os
from pathlib import Path
import runpy
import unittest

source=Path(os.environ.get('TIMELEARNER_GALLERY_WORKER',
    str(Path(__file__).resolve().parents[1]/'linux_data2_cadence_gallery.py')))
validate=runpy.run_path(str(source),run_name='gallery_budget_checks')['validate_gallery_budget']
GIB=1024**3
MIB=1024**2


def declaration(version=4):
    return dict(schema_version=version,memory_bytes=4*GIB,maximum_local_bytes=32*MIB,
        maximum_cache_bytes=16*GIB,maximum_gallery_bytes=4*GIB)


class GallerySplitVolumeLimits(unittest.TestCase):
    def test_existing_schemas_keep_their_limits(self):
        for version in (1,2,3,4):
            validate(declaration(version))

    def test_smaller_explicit_local_output_ceilings(self):
        validate(dict(declaration(),maximum_local_bytes=8*MIB,maximum_cache_bytes=12*GIB))

    def test_legacy_cannot_change_ceilings(self):
        for version in (1,2,3):
            with self.subTest(version=version),self.assertRaises(ValueError):
                validate(dict(declaration(version),maximum_local_bytes=8*MIB))

    def test_no_large_metadata_allowance(self):
        for amount in (0,8*MIB-1,32*MIB+1):
            with self.subTest(amount=amount),self.assertRaises(ValueError):
                validate(dict(declaration(),maximum_local_bytes=amount))

    def test_restore_allowance_cannot_be_zero_or_unbounded(self):
        for amount in (4*GIB,16*GIB+1):
            with self.subTest(amount=amount),self.assertRaises(ValueError):
                validate(dict(declaration(),maximum_cache_bytes=amount))

    def test_memory_and_gallery_ceiling_stay_fixed(self):
        for field in ('memory_bytes','maximum_gallery_bytes'):
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate(dict(declaration(),**{field:8*GIB}))

    def test_noninteger_values_rejected(self):
        for value in (True,4.*GIB,'4294967296'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                validate(dict(declaration(),memory_bytes=value))


if __name__=='__main__':
    unittest.main()
