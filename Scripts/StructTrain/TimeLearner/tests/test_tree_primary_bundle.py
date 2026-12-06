import os
from pathlib import Path
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create, verify_stream
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES


class TreePrimaryBundleTests(unittest.TestCase):
    def test_exact_recording_bytes_and_production_restore(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve(); source=base/'source'; source.mkdir()
            original=b'time;value\r\n0;-0.0\r\n1;NaN\r\n2;+Inf\r\n3;1.2345678901234567\r\n'
            (source/'trace.csv').write_bytes(original)
            (source/'same.csv').write_bytes(original)
            (source/'model.json').write_bytes(b'{"exact":"1.0e-09"}\n')
            result=create({'worker':source},base/'packed')
            self.assertTrue(result['verification']['all_original_bytes_verified'])
            self.assertEqual(result['verification']['unique_content_files'],2)
            restore_native_bundle(base/'packed/bundle/bundle.json',base/'restored',compatibility=RETAIN_ALIASES)
            for p in source.iterdir():
                self.assertEqual((base/'restored/worker'/p.name).read_bytes(),p.read_bytes())
            archive=base/'packed/bundle/primary.tar.xz'
            raw=archive.read_bytes(); archive.write_bytes(raw[:-4])
            with self.assertRaisesRegex(ValueError,'archive_changed'):
                verify_stream(base/'packed/bundle/bundle.json')

    @unittest.skipUnless(os.name=='posix','actual filesystem symlink')
    def test_external_link_cannot_be_followed_or_omitted(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve(); source=base/'source'; source.mkdir()
            (base/'outside').write_bytes(b'preserve')
            (source/'link').symlink_to(base/'outside')
            with self.assertRaisesRegex(ValueError,'explicit_migration'):
                create({'worker':source},base/'packed')
            self.assertFalse((base/'packed').exists())
            self.assertEqual((base/'outside').read_bytes(),b'preserve')


if __name__=='__main__':
    unittest.main()
