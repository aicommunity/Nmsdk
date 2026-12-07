"""Report link closure, including actual closed 88-observation HTML on a worker."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import report_cache as cache
from ..native_evidence import EvidenceError
from ..runtime import file_record


class ReportCacheTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.source = self.root/'source';self.source.mkdir()
        self.data = self.root/'data';self.data.mkdir()
        (self.data/'data.root.json').write_text(json.dumps(dict(storage_id=cache.DATA_ID)))
        (self.source/'figures').mkdir();(self.source/'prepared/primary').mkdir(parents=True)
        (self.source/'figures/index.html').write_text('<img src="plot.png"><a href="../prepared/primary/observation.json">data</a>',encoding='utf8')
        (self.source/'figures/plot.png').write_bytes(b'recorded figure bytes')
        (self.source/'prepared/primary/observation.json').write_text('{"complete":true}\n')
        self.destination = self.data/'cache/timelearner/test'

    def publish(self, **kw):
        return cache.publish(self.source,self.destination,self.data,entries=['figures/index.html','figures/plot.png'],
                             indexes=['figures/index.html'],maximum_bytes=4096,**kw)

    def test_linked_observation_is_copied_and_index_bytes_are_unchanged(self):
        self.publish();body=json.loads((self.destination/'cache.json').read_bytes())
        self.assertIn('prepared/primary/observation.json',body['files'])
        self.assertTrue(body['all_local_file_links_resolve'])
        self.assertEqual(body['full_destination_read_passes'],2)
        for name in body['files']:
            self.assertEqual((self.destination/name).read_bytes(),(self.source/name).read_bytes())

    def test_missing_observation_fails_before_destination_creation(self):
        (self.source/'prepared/primary/observation.json').unlink()
        with self.assertRaises(FileNotFoundError):self.publish()
        self.assertFalse(self.destination.exists())

    def test_byte_budget_includes_discovered_sources(self):
        (self.source/'prepared/primary/observation.json').write_bytes(b'x'*4096)
        with self.assertRaisesRegex(EvidenceError,'cache_link_closure_byte_budget'):self.publish()
        self.assertFalse(self.destination.exists())

    def test_url_encoded_names_nested_html_and_cycles_are_retained(self):
        (self.source/'prepared/primary/a b.json').write_bytes(b'actual data')
        (self.source/'figures/next.html').write_text('<a href="index.html">back</a><a href="../prepared/primary/a%20b.json">data</a>')
        (self.source/'figures/index.html').write_text('<a href="next.html">next</a>')
        self.publish();body=json.loads((self.destination/'cache.json').read_bytes())
        self.assertEqual(body['indexes'],['figures/index.html','figures/next.html'])
        self.assertIn('prepared/primary/a b.json',body['files'])

    def test_external_links_are_listed_without_fetching(self):
        (self.source/'figures/index.html').write_text('<a href="https://example.invalid/data">external</a>')
        self.publish();body=json.loads((self.destination/'cache.json').read_bytes())
        self.assertEqual(len(body['external_links_not_fetched']),1)

    def test_existing_destination_is_never_adopted(self):
        self.destination.mkdir(parents=True)
        with self.assertRaisesRegex(EvidenceError,'cache_new_disjoint_destination_required'):self.publish()

    def test_escape_and_file_url_are_rejected(self):
        (self.root/'outside.json').write_bytes(b'outside')
        for href in ['../../outside.json','file:///outside.json']:
            with self.subTest(href=href):
                (self.source/'figures/index.html').write_text('<a href="'+href+'">data</a>')
                with self.assertRaises(EvidenceError):self.publish()
                self.assertFalse(self.destination.exists())

    def test_storage_identity_is_checked(self):
        (self.data/'data.root.json').write_text('{"storage_id":"wrong"}')
        with self.assertRaisesRegex(EvidenceError,'cache_DATA_identity'):self.publish()

    def test_new_destination_metadata_can_settle_without_changing_content(self):
        source=self.source/'prepared/primary/observation.json';target=self.root/'copy.json'
        expected=file_record(source);calls=[];original=cache.file_record
        def capture(path):
            if Path(path)==target and not calls:
                calls.append(True)
                raise RuntimeError('file changed during provenance capture: '+str(target))
            return original(path)
        with patch.object(cache,'file_record',side_effect=capture):
            cache._copy_new(source,target,expected,pause_seconds=0)
        self.assertEqual(target.read_bytes(),source.read_bytes());self.assertEqual(len(calls),1)

    def test_mutated_destination_is_rejected_even_on_metadata_error(self):
        source=self.source/'prepared/primary/observation.json';target=self.root/'copy.json'
        expected=file_record(source);original=cache.file_record
        def capture(path):
            if Path(path)==target:
                target.write_bytes(b'changed')
                raise RuntimeError('file changed during provenance capture: '+str(target))
            return original(path)
        with patch.object(cache,'file_record',side_effect=capture),self.assertRaisesRegex(EvidenceError,'cache_copied_bytes_changed'):
            cache._copy_new(source,target,expected,pause_seconds=0)

    def test_immutable_source_capture_error_is_not_retried(self):
        source=self.source/'prepared/primary/observation.json';target=self.root/'copy.json'
        expected=file_record(source);original=cache.file_record;calls=[]
        def capture(path):
            if Path(path)==source:
                calls.append(True);raise RuntimeError('file changed during provenance capture: '+str(source))
            return original(path)
        with patch.object(cache,'file_record',side_effect=capture),self.assertRaises(RuntimeError):
            cache._copy_new(source,target,expected,pause_seconds=0)
        self.assertEqual(len(calls),1)

    def test_unrelated_destination_capture_error_is_not_retried(self):
        source=self.source/'prepared/primary/observation.json';target=self.root/'copy.json'
        expected=file_record(source);original=cache.file_record;calls=[]
        def capture(path):
            if Path(path)==target:
                calls.append(True);raise RuntimeError('unrelated capture failure')
            return original(path)
        with patch.object(cache,'file_record',side_effect=capture),self.assertRaisesRegex(RuntimeError,'unrelated capture failure'):
            cache._copy_new(source,target,expected,pause_seconds=0)
        self.assertEqual(len(calls),1)

    def test_source_mutation_is_rejected(self):
        source=self.source/'prepared/primary/observation.json';target=self.root/'copy.json'
        expected=file_record(source);original=cache.file_record
        def capture(path):
            if Path(path)==source:source.write_bytes(b'changed source')
            return original(path)
        with patch.object(cache,'file_record',side_effect=capture),self.assertRaisesRegex(EvidenceError,'cache_source_changed_during_copy'):
            cache._copy_new(source,target,expected,pause_seconds=0)


class Actual88ReportLinksTest(unittest.TestCase):
    def test_all_88_actual_observation_links_are_included(self):
        source=Path(os.environ['TIMELEARNER_CLOSED_88_REPORT'])
        manifest=json.loads((source/'figures/manifest.json').read_bytes())
        self.assertEqual(len(manifest['figures']),88)
        entries=[p.relative_to(source).as_posix()for p in(source/'figures').rglob('*')if p.is_file()]
        collected=cache.collect(source,entries,['figures/index.html'])
        observed={link['file']for link in collected['local_links']if link['file'].startswith('prepared/primary/')}
        self.assertEqual(len(observed),88)
        for name in observed:
            record=collected['files'][name]
            self.assertEqual(file_record(source/name),record)
            observation=json.loads((source/name).read_bytes())
            self.assertTrue(observation['complete']);self.assertFalse(observation['censored'])


if __name__ == '__main__':unittest.main()
