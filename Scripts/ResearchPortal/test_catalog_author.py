"""The experiment catalogue may use the reviewed Iris archive only if the raw directory is absent."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'Scripts/StructuralTraining'))
try:
    import catalog_author as records
finally:
    sys.path.pop(0)


class CatalogAuthor(unittest.TestCase):
    def archived(self, changes=None):
        # Exercise the actual stored files, with no access to the target catalog.json.
        original = Mock(side_effect=AssertionError('unexpected raw reader'))
        inputs = {ROOT/p: (ROOT/p).read_bytes() for p in (records.ARCHIVE, records.PRIOR, records.MANIFEST)}
        inputs.update(changes or {})
        with patch.object(Path, 'lstat', side_effect=FileNotFoundError), \
                patch.object(Path, 'read_bytes', lambda path: inputs[path]):
            return records.author_records(ROOT, original)

    def test_confirmed_archive(self):
        rows, source = self.archived()
        self.assertIn('authorRecords', source)
        self.assertEqual(len(rows), 14)
        control = ROOT/'Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json'
        stages = json.loads(control.read_bytes())['stages']
        self.assertEqual(rows, [{k: row[k] for k in ('D', 'S', 'bits')} for row in stages])
        first = records.original_bytes(rows[0])
        self.assertEqual(len(first), 479)
        self.assertEqual(sha256(first).hexdigest(),
                         '5c3d32b28efa866e893d9c9b9fc162fb98d86e2f8291af2668dd603eaf4933db')

    def test_existing_directory_never_uses_archive(self):
        rows, _ = self.archived()
        damaged = deepcopy(rows)
        damaged[0]['D'][0] += 1
        with patch.object(Path, 'lstat'):
            reader = Mock(return_value=rows)
            actual, source = records.author_records(ROOT, reader)
            reader.assert_called_once_with()
            self.assertEqual(actual, rows)
            self.assertIn('output_data1.txt', source)
            with self.assertRaises(FileNotFoundError):
                records.author_records(ROOT, Mock(side_effect=FileNotFoundError('output_data3.txt')))
            with self.assertRaisesRegex(ValueError, '14 complete'):
                records.author_records(ROOT, lambda: rows[:-1])
            with self.assertRaisesRegex(ValueError, 'output_data1.txt'):
                records.author_records(ROOT, lambda: damaged)

    def test_unreadable_directory_and_changed_archive(self):
        with patch.object(Path, 'lstat', side_effect=PermissionError), self.assertRaises(PermissionError):
            records.author_records(ROOT, Mock())
        path = ROOT/records.ARCHIVE
        with self.assertRaisesRegex(ValueError, 'Unexpected archived'):
            self.archived({path: path.read_bytes() + b' '})

    def test_each_manifest_is_required_and_unambiguous(self):
        for path in (ROOT/records.PRIOR, ROOT/records.MANIFEST):
            for change in ('bytes', 'sha256', 'duplicate', 'missing'):
                with self.subTest(path=path, change=change):
                    data = json.loads(path.read_bytes())
                    items = data['sources']
                    name = (records.EXPERIMENT/'output_data14.txt').as_posix().replace('/', '\\')
                    row, = [e for e in items if e['path'] == name]
                    if change == 'duplicate':
                        items.append(row)
                    elif change == 'missing':
                        items.remove(row)
                    elif change == 'bytes':
                        row['bytes'] += 1
                    else:
                        row['sha256'] = '0'*64
                    with self.assertRaisesRegex(ValueError, 'output_data14.txt'):
                        self.archived({path: json.dumps(data).encode()})


if __name__ == '__main__':
    unittest.main()
