import json
import os
from pathlib import Path
import sqlite3
import shutil
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.storage_inventory import inventory, summarize_completed_discovery
from Scripts.StructTrain.TimeLearner.external_archive import _native_path


class StorageInventoryTests(unittest.TestCase):
    def test_namespace_links_and_physical_count(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary).resolve(); root = base/'source'; root.mkdir()
            (root/'trial.csv').write_bytes(b'time;value\n0;1\n')
            os.link(root/'trial.csv', root/'same-content-hardlink.csv')
            (root/'excluded').mkdir(); (root/'excluded/private.json').write_text('{}')
            (root/'nested').mkdir(); (root/'nested/данные.json').write_text('{"x":1}')
            if os.name == 'posix':
                (root/'loop').symlink_to(root, target_is_directory=True)
            output = root/'private-inventory'
            result = inventory([root], output, excluded=[root/'excluded'])
            self.assertTrue(result['coverage_complete'])
            self.assertFalse(result['content_integrity_verified'])
            con = sqlite3.connect(output/'inventory.sqlite3')
            paths = {r[0] for r in con.execute('select path from entries')}
            self.assertIn('nested/данные.json', paths)
            self.assertNotIn('private-inventory', paths)
            self.assertNotIn('excluded/private.json', paths)
            self.assertEqual(con.execute("select count(distinct ino) from entries where "
                "path in ('trial.csv','same-content-hardlink.csv')").fetchone()[0], 1)
            if os.name == 'posix':
                self.assertEqual(con.execute("select kind,link_text from entries where path='loop'")
                    .fetchone(), ('link', str(root)))
                self.assertLess(result['unique_inode_allocated_bytes'],
                    con.execute('select sum(allocated) from entries').fetchone()[0])
            self.assertEqual(json.loads((output/'result.json').read_text())['entries'], result['entries'])
            con.close()
            self.assertEqual(summarize_completed_discovery(output), result)
            self.assertEqual((root/'trial.csv').read_bytes(), b'time;value\n0;1\n')

    def test_existing_output_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve(); output = root/'existing'; output.mkdir()
            (output/'keep').write_bytes(b'untouched')
            with self.assertRaisesRegex(ValueError, 'fresh_canonical'):
                inventory([root], output)
            self.assertEqual((output/'keep').read_bytes(), b'untouched')

    @unittest.skipUnless(os.name == 'nt', 'actual Windows MAX_PATH regression')
    def test_long_descendants_are_inventoried_with_logical_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary).resolve(); root = base/'source'; root.mkdir()
            deep = root/('a'*180)/('b'*80)
            native = _native_path(deep, long_descendants=True)
            native.mkdir(parents=True)
            try:
                (native/'original.csv').write_bytes(b'time;value\n0;1\n')
                result = inventory([root], base/'inventory')
                self.assertTrue(result['coverage_complete'])
                con = sqlite3.connect(base/'inventory/inventory.sqlite3')
                try:
                    row = con.execute("select path,size from entries where suffix='.csv'").fetchone()
                    self.assertEqual(row, ((deep/'original.csv').relative_to(root).as_posix(), 15))
                finally:
                    con.close()
            finally:
                shutil.rmtree(_native_path(root/('a'*180), long_descendants=True))


if __name__ == '__main__':
    unittest.main()
