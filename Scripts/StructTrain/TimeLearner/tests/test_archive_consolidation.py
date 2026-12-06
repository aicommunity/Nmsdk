import json
from pathlib import Path
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.archive_consolidation import mirror_data2, activate_mirror


class ArchiveConsolidationTests(unittest.TestCase):
    def roots(self, base):
        primary=base/'primary';secondary=base/'secondary';primary.mkdir();secondary.mkdir()
        (primary/'archive.root.json').write_text(json.dumps(dict(kind=archive.ARCHIVE_KIND,
            schema_version=1,authoritative_root=archive.DEFAULT_ROOT)))
        (secondary/'data.root.json').write_text(json.dumps(dict(kind=archive.DATA_KIND,
            schema_version=1,storage_id=archive.DATA_STORAGE_ID)))
        return primary,secondary

    def test_registered_relocation_works_without_data2_and_old_bytes_stay(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve();primary,secondary=self.roots(base)
            source=base/'observation.csv';raw=b'time;value\n0;1\n0.00005;NaN\n';source.write_bytes(raw)
            reference=archive.store_data2(source,secondary)
            result=mirror_data2(primary,secondary,base/'mirror')
            with self.assertRaises((ValueError,FileNotFoundError)):
                archive.resolve(reference,primary,data_root=base/'unavailable')
            activate_mirror(result['inventory_reference'],primary)
            self.assertEqual(archive.resolve(reference,primary,data_root=base/'unavailable').read_bytes(),raw)
            self.assertEqual((secondary/reference['object']).read_bytes(),raw)
            archive.materialize(reference,base/'materialized.csv',primary,data_root=base/'unavailable')
            self.assertEqual((base/'materialized.csv').read_bytes(),raw)
            activate_mirror(result['inventory_reference'],primary)  # Idempotent registration.

    def test_corrupt_primary_after_activation_does_not_fall_back_to_data2(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve();primary,secondary=self.roots(base)
            source=base/'model.json';source.write_bytes(b'{"model":1}')
            reference=archive.store_data2(source,secondary)
            result=mirror_data2(primary,secondary,base/'mirror')
            activate_mirror(result['inventory_reference'],primary)
            target=json.loads((base/'mirror/mirror-inventory.json').read_bytes())['objects'][0]['target']
            (primary/target['object']).write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'archive_object_missing_or_size'):
                archive.resolve(reference,primary,data_root=secondary)

    def test_corrupt_source_fails_before_success_or_activation(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve();primary,secondary=self.roots(base)
            source=base/'data';source.write_bytes(b'original')
            reference=archive.store_data2(source,secondary)
            (secondary/reference['object']).write_bytes(b'corrupt!')
            with self.assertRaisesRegex(ValueError,'archive_object_digest'):
                mirror_data2(primary,secondary,base/'mirror')
            self.assertFalse((base/'mirror/mirror-result.json').exists())
            self.assertFalse((primary/'relocations').exists())


if __name__ == '__main__':
    unittest.main()
