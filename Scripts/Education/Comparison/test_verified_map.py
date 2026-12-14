"""Negative controls use in-memory records and never rewrite the input CSVs."""
import unittest
from unittest.mock import patch
import verified_map as atlas


class ReplayTest(unittest.TestCase):
    def test_inconsistent_records(self):
        original = atlas.rows
        for field in ('source_sha256', 'current_sha256', 'reference_sha256',
                      'disabled_sha256', 'canonical_gzip_sha256', 'cpp_ms', 'matlab_ms'):
            def altered(name):
                records = original(name)
                for r in records:
                    if field not in r or (field.endswith('_ms') and r.get('Hz') != '8000'):
                        continue
                    if r.get('project', 'IaFMidpoint') != 'IaFMidpoint':
                        continue
                    r[field] = '0'
                    break
                return records
            with self.subTest(field=field), patch.object(atlas, 'rows', altered):
                with self.assertRaises(ValueError):
                    atlas.build()


if __name__ == '__main__':
    unittest.main()
