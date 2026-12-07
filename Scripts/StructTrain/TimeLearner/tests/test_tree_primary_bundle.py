import os
import json
from pathlib import Path
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create, verify_stream, restore
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES


class TreePrimaryBundleTests(unittest.TestCase):
    @unittest.skipUnless(os.name=='posix','actual filesystem symlink')
    def test_known_archive_objects_and_internal_directory_links_roundtrip(self):
        from Scripts.StructTrain.TimeLearner import external_archive as archive
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve();source=base/'source';source.mkdir()
            ar=base/'archive';ar.mkdir();(ar/'archive.root.json').write_text(json.dumps({
                'kind':archive.ARCHIVE_KIND,'schema_version':1,'authoritative_root':archive.DEFAULT_ROOT}))
            original=b'opaque verified primary bytes\r\n'*5000
            data=base/'data';data.write_bytes(original);ref=archive.store(data,ar)
            (source/'model.json').write_bytes(b'{}\n');(source/'owned').mkdir()
            (source/'owned-link').symlink_to(source/'owned',target_is_directory=True)
            (source/'staged').mkdir();(source/'staged/primary.tar.xz').symlink_to(ar/ref['object'])
            result=create({'worker':source},base/'packed',allow_internal_file_aliases=True,
                          preserve_known_links=True,archive_root=ar)
            self.assertEqual(result['schema_version'],2)
            self.assertEqual(result['verification']['expanded_bytes'],3)
            self.assertEqual(len(result['structured_filesystem_links']),2)
            with self.assertRaisesRegex(ValueError,'external_restore_budget'):
                restore(base/'packed/result.json',base/'too-small',archive_root=ar,maximum_external_bytes=1)
            self.assertFalse((base/'too-small').exists())
            materialized=restore(base/'packed/result.json',base/'files',archive_root=ar)
            self.assertEqual((base/'files/worker/staged/primary.tar.xz').read_bytes(),original)
            self.assertFalse((base/'files/worker/staged/primary.tar.xz').is_symlink())
            self.assertEqual(materialized['directory_links_not_restored'],1)
            linked=restore(base/'packed/result.json',base/'links',restore_links=True,archive_root=ar)
            self.assertTrue((base/'links/worker/owned-link').is_symlink())
            self.assertTrue((base/'links/worker/owned-link').is_dir())
            self.assertTrue((base/'links/worker/staged/primary.tar.xz').is_symlink())
            self.assertEqual((base/'links/worker/staged/primary.tar.xz').read_bytes(),original)
            self.assertEqual(linked['filesystem_links_restored'],2)
            self.assertEqual(linked['directory_links_not_restored'],0)
            self.assertEqual(os.readlink(source/'staged/primary.tar.xz'),str(ar/ref['object']))
            (source/'unknown').symlink_to(base/'data')
            with self.assertRaisesRegex(ValueError,'external_or_directory_link'):
                create({'worker':source},base/'unknown',allow_internal_file_aliases=True,
                       preserve_known_links=True,archive_root=ar)
            self.assertFalse((base/'unknown').exists())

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
            from Scripts.StructTrain.TimeLearner import external_archive as external
            ar=base/'archive';ar.mkdir();(ar/'archive.root.json').write_text(json.dumps({
                'kind':external.ARCHIVE_KIND,'schema_version':1,'authoritative_root':external.DEFAULT_ROOT}))
            archive=base/'packed/bundle/primary.tar.xz'
            raw=archive.read_bytes();ref=external.store(archive,ar)
            sidecar=archive.with_name(archive.name+'.archive.json');sidecar.write_text(json.dumps(ref));archive.unlink()
            self.assertTrue(verify_stream(base/'packed/bundle/bundle.json',archive_root=ar)['all_original_bytes_verified'])
            archive.write_bytes(raw[:-4])
            with self.assertRaisesRegex(ValueError,'archive_changed'):
                verify_stream(base/'packed/bundle/bundle.json')

    @unittest.skipUnless(os.name=='posix','actual filesystem symlink')
    def test_external_link_cannot_be_followed_or_omitted(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve(); source=base/'source'; source.mkdir()
            (base/'outside').write_bytes(b'preserve')
            (source/'link').symlink_to(base/'outside')
            for allow,reason in [(False,'explicit_migration'),(True,'external_or_directory_link')]:
                with self.assertRaisesRegex(ValueError,reason):
                    create({'worker':source},base/'packed',allow_internal_file_aliases=allow)
            self.assertFalse((base/'packed').exists())
            self.assertEqual((base/'outside').read_bytes(),b'preserve')

    @unittest.skipUnless(os.name=='posix','actual filesystem symlink')
    def test_explicit_internal_file_alias_restores_bytes_and_link_graph(self):
        with tempfile.TemporaryDirectory() as temporary:
            base=Path(temporary).resolve(); source=base/'source'; source.mkdir()
            (source/'trace.csv').write_bytes(b'time;value\n0;-0.0\n')
            (source/'relative').symlink_to('./trace.csv')
            (source/'absolute').symlink_to(source/'trace.csv')
            create({'worker':source},base/'packed',allow_internal_file_aliases=True)
            result=restore(base/'packed/result.json',base/'restored',restore_links=True)
            self.assertEqual(result['filesystem_links_restored'],2)
            self.assertEqual(result['original_absolute_link_targets_translated'],1)
            self.assertEqual(os.readlink(base/'restored/worker/relative'),'./trace.csv')
            for name in ['relative','absolute']:
                p=base/'restored/worker'/name
                self.assertTrue(p.is_symlink())
                self.assertEqual(p.resolve(),base/'restored/worker/trace.csv')
                self.assertEqual(p.read_bytes(),(source/'trace.csv').read_bytes())


if __name__=='__main__':
    unittest.main()
