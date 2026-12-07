import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest

from Scripts.StructTrain.TimeLearner.archive_batch_publication import publish
from Scripts.StructTrain.TimeLearner.external_archive import ARCHIVE_KIND,DEFAULT_ROOT,resolve


class ArchiveBatchPublicationTests(unittest.TestCase):
    def fixture(self,root):
        primary=root/'archive';primary.mkdir()
        (primary/'archive.root.json').write_text(json.dumps(dict(kind=ARCHIVE_KIND,schema_version=1,authoritative_root=DEFAULT_ROOT)))
        (primary/'objects/sha256').mkdir(parents=True)
        folder=primary/'operations/grant';folder.mkdir(parents=True)
        source=root/'closed';source.mkdir();raw=b'exact closed package\r\n';(source/'file').write_bytes(raw)
        grant=dict(kind='nmsdk_Data4_publication_grant',schema_version=1,archive_root=DEFAULT_ROOT,
            source_host='fixture',source_root=str(source),grant_id='fixture',expires_unix=time.time()+60,
            requires_foreign_writer_closure=True,maximum_source_bytes=1024,
            items=[dict(relative_path='file',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())])
        path=folder/'grant.json';path.write_text(json.dumps(grant))
        return primary,source,path,grant,raw

    def test_exact_primary_object_and_acknowledgement_without_closure_claim(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary).resolve();primary,source,path,grant,raw=self.fixture(root)
            result=publish(path,primary,source,root/'output',source_host='fixture')
            self.assertEqual(resolve(result['objects'][0]['reference'],primary).read_bytes(),raw)
            self.assertFalse(result['source_worker_closure_attested'])
            self.assertEqual((path.parent/'acknowledgement.json').read_bytes(),(root/'output/result.json').read_bytes())
            self.assertEqual((source/'file').read_bytes(),raw)

    def test_expired_grant_or_changed_source_never_publishes(self):
        for case in ('expiry','source'):
            with self.subTest(case=case),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary).resolve();primary,source,path,grant,raw=self.fixture(root)
                if case=='expiry':grant['expires_unix']=0;path.write_text(json.dumps(grant))
                else:(source/'file').write_bytes(b'changed source')
                with self.assertRaises(ValueError):publish(path,primary,source,root/'output',source_host='fixture')
                self.assertFalse(list((primary/'objects/sha256').glob('*/*')))
                self.assertFalse((root/'output').exists())

    def test_large_grant_requires_explicit_version_and_keeps_exact_bytes(self):
        for version,maximum,accepted in ((1,2*1024**3+1,False),
                (2,2*1024**3+1,True),(2,8*1024**3,True),
                (2,8*1024**3+1,False),(3,1024,False),(True,1024,False)):
            with self.subTest(version=version,maximum=maximum),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary).resolve();primary,source,path,grant,raw=self.fixture(root)
                grant.update(schema_version=version,maximum_source_bytes=maximum)
                path.write_text(json.dumps(grant))
                if accepted:
                    result=publish(path,primary,source,root/'output',source_host='fixture')
                    self.assertEqual(result['grant_schema_version'],2)
                    self.assertEqual(resolve(result['objects'][0]['reference'],primary).read_bytes(),raw)
                    self.assertFalse(result['source_worker_closure_attested'])
                else:
                    with self.assertRaises(ValueError):
                        publish(path,primary,source,root/'output',source_host='fixture')
                    self.assertFalse((root/'output').exists())
                    self.assertFalse(list((primary/'objects/sha256').glob('*/*')))
                self.assertEqual((source/'file').read_bytes(),raw)
