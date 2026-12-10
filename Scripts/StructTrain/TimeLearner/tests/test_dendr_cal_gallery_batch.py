"""Legacy gallery reuse requires exact archived controls, never name similarity."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner.dendr_cal_gallery_batch import retained_gallery_key
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class ExistingGalleryBinding(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='dtl2-gallery-binding-')
        self.root=Path(self.temporary.name).resolve(strict=True)
        self.source='first-cal-gallery-20261210-a1'
        self.request=self.root/'incoming'/self.source/'request.json';self.request.parent.mkdir(parents=True)
        self.request.write_bytes(json.dumps(dict(Cal_terminal=dict(sha256='a'*64))).encode())
        raw=self.request.read_bytes();self.index=self.root/'index.json'
        self.index.write_bytes(json.dumps(dict(members={'controls/request.json':dict(bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest())})).encode())
        self.result=dict(execution='completed',validity='valid',native_model_calls=0,
            packing=dict(verification=dict(all_original_bytes_verified=True,files=312)),
            restoration=dict(archive_members_verified=312),references={'bundle/bundle.json':{}})

    def tearDown(self):
        self.assertEqual(self.root.parent,Path(tempfile.gettempdir()).resolve(strict=True))
        self.assertTrue(self.root.name.startswith('dtl2-gallery-binding-'))
        self.temporary.cleanup()

    def key(self,publication='first-cal-gallery-publication-20261210-a1'):
        with patch('Scripts.StructTrain.TimeLearner.dendr_cal_gallery_batch.resolve',return_value=self.index):
            return retained_gallery_key(publication,self.result,self.root,object())

    def test_exact_early_terminal_binding_is_reused_without_condition_name_guess(self):
        self.assertEqual(self.key(),('a'*64,'characterisation'))

    def test_similar_untyped_publication_is_not_admitted(self):
        self.assertIsNone(self.key('first-cal-gallery-publication-20261210-a2'))

    def test_replaced_request_bytes_cannot_claim_the_old_gallery(self):
        self.request.write_bytes(self.request.read_bytes()+b' ')
        with self.assertRaisesRegex(EvidenceError,'existing_controls_not_archived'):self.key()

    def test_incomplete_original_restoration_cannot_skip_a_gallery(self):
        self.result['restoration']['archive_members_verified']=311
        with self.assertRaisesRegex(EvidenceError,'invalid_existing_publication'):self.key()
