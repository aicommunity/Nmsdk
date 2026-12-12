"""Versioned transport fixtures; no scientific Native evidence is synthesized."""
import base64
from copy import deepcopy
import hashlib
import unittest
import zlib

from ..composite_primary import PRIMARY_ZLIB_ENCODING, capture_primary_blobs, decode_primary_blob
from ..native_evidence import EvidenceError


def blob(raw):
    packed=zlib.compress(raw,1)
    return dict(bytes=len(raw),encoding=PRIMARY_ZLIB_ENCODING,encoded_bytes=len(packed),
                base64=base64.b64encode(packed).decode('ascii'))


class CompositePrimaryZlibTests(unittest.TestCase):
    def test_exact_primary_hash_and_mixed_legacy_mirrors(self):
        values={'a.csv':b'time,stimulus,soma0\n0,1,0.25\n','b.csv':b'another primary\n'}
        blobs={hashlib.sha256(raw).hexdigest():blob(raw) for raw in values.values()}
        refs=[dict(relative_path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for name,raw in values.items()]
        before=deepcopy(blobs)
        self.assertEqual(capture_primary_blobs(blobs,refs,1000,external_resolver=values),values)
        self.assertEqual(blobs,before)
        for value in blobs.values():
            if value['bytes']==len(values['b.csv']):
                value.clear();value.update(bytes=len(values['b.csv']),base64=base64.b64encode(values['b.csv']).decode())
        self.assertEqual(capture_primary_blobs(blobs,refs,1000),values)

    def test_incomplete_overlong_concatenated_and_corrupted_streams_rejected(self):
        original=blob(b'original CSV\n'*100);packed=base64.b64decode(original['base64'])
        for data in (packed[:-1],packed+b'\x00',packed+packed,packed[:5]+bytes([packed[5]^1])+packed[6:]):
            changed={**original,'encoded_bytes':len(data),'base64':base64.b64encode(data).decode()}
            with self.assertRaises(EvidenceError):decode_primary_blob(changed,10000)

    def test_exact_fields_codec_counts_and_base64_required(self):
        original=blob(b'primary')
        for patch in (dict(encoding='unknown-v2'),dict(encoded_bytes=True),dict(bytes=True),
                      dict(bytes=0),dict(extra=1),dict(base64=original['base64']+'\n'),
                      dict(encoded_bytes=original['encoded_bytes']+1),dict(bytes=8)):
            with self.subTest(patch=patch),self.assertRaises(EvidenceError):
                decode_primary_blob({**original,**patch},1000)
        legacy=dict(bytes=7,base64=base64.b64encode(b'primary').decode())
        self.assertEqual(decode_primary_blob(legacy,7),b'primary')

    def test_false_small_declaration_and_materialized_budget_fail(self):
        original=blob(b'x'*1024**2)
        with self.assertRaises(EvidenceError):decode_primary_blob({**original,'bytes':16},16)
        with self.assertRaises(EvidenceError):decode_primary_blob(original,16)
        digest=hashlib.sha256(b'x'*1024**2).hexdigest()
        refs=[dict(relative_path=name,bytes=1024**2,sha256=digest) for name in ('one.csv','two.csv')]
        with self.assertRaisesRegex(EvidenceError,'materialized_budget_exhausted'):
            capture_primary_blobs({digest:original},refs,1024**2)

    def test_plaintext_hash_and_external_mirror_remain_mandatory(self):
        raw=b'primary';digest=hashlib.sha256(raw).hexdigest()
        refs=[dict(relative_path='one.csv',bytes=len(raw),sha256=digest)]
        with self.assertRaisesRegex(EvidenceError,'content_mismatch'):
            capture_primary_blobs({digest:blob(b'changed')},refs,1000)
        with self.assertRaisesRegex(EvidenceError,'external_primary_mismatch'):
            capture_primary_blobs({digest:blob(raw)},refs,1000,external_resolver={'one.csv':b'changed'})


if __name__=='__main__':unittest.main()
