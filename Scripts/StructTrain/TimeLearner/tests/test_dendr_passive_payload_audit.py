import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zlib
from Scripts.StructTrain.TimeLearner.dendr_passive_payload_audit import audit_payload


class PassivePayloadAudit(unittest.TestCase):
    def fixture(self, path, channels=1):
        blobs={}
        for n in range(2):
            rows=[','.join(['time','stimulus']+['soma'+str(c) for c in range(channels)])]
            for i in range(12):
                values=[n*2.+i*.00005,1. if i==10 else 0.]+[(i+c)*.000001+n*.000000001 for c in range(channels)]
                rows.append(','.join(format(x,'.17g') for x in values))
            raw=('\n'.join(rows)+'\n').encode()
            blobs[hashlib.sha256(raw).hexdigest()]=base64.b64encode(raw).decode()
        document=dict(kind='passive_raw_payload_memory_benchmark',valid_training_archive=False,primary_blobs=blobs)
        path.write_text(json.dumps(document),encoding='ascii');return document

    def test_complete_one_and_four_channel_payloads(self):
        with tempfile.TemporaryDirectory() as d:
            for channels in (1,4):
                p=Path(d)/str(channels);self.fixture(p,channels)
                result=audit_payload(p,2,channels,frames_per_trial=12)
                self.assertEqual((result['frames'],result['potential_values']),(24,24*channels))
                self.assertFalse(result['scientific_model_export_qualified'])

    def test_corrupted_hash_and_semantic_row_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';doc=self.fixture(p);key=next(iter(doc['primary_blobs']))
            raw=base64.b64decode(doc['primary_blobs'].pop(key)).replace(b'0,0,0\n',b'0,0,7\n',1)
            doc['primary_blobs'][key]=base64.b64encode(raw).decode();p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'blob_sha256'):audit_payload(p,2,1,frames_per_trial=12)
            del doc['primary_blobs'][key];doc['primary_blobs'][hashlib.sha256(raw).hexdigest()]=base64.b64encode(raw).decode();p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'potential'):audit_payload(p,2,1,frames_per_trial=12)

    def test_missing_trial_duplicate_key_and_trailing_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';doc=self.fixture(p);doc['primary_blobs'].pop(next(iter(doc['primary_blobs'])));p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'inventory'):audit_payload(p,2,1,frames_per_trial=12)
            self.fixture(p);raw=p.read_text();p.write_text(raw[:-1]+',"kind":"duplicate"}')
            with self.assertRaisesRegex(ValueError,'duplicate'):audit_payload(p,2,1,frames_per_trial=12)
            self.fixture(p);p.write_text(p.read_text()+' garbage')
            with self.assertRaisesRegex(ValueError,'trailing'):audit_payload(p,2,1,frames_per_trial=12)

    def test_empty_truncated_and_oversized_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';p.write_bytes(b'')
            with self.assertRaisesRegex(ValueError,'empty'):audit_payload(p,2,1,frames_per_trial=12)
            self.fixture(p);raw=p.read_bytes();p.write_bytes(raw[:-10])
            with self.assertRaises(ValueError):audit_payload(p,2,1,frames_per_trial=12)
            self.fixture(p)
            with self.assertRaisesRegex(ValueError,'ceiling'):audit_payload(p,2,1,frames_per_trial=12,maximum_value_bytes=4)

    def compressed_fixture(self,path,channels=1):
        doc=self.fixture(path,channels);doc['kind']='passive_raw_payload_compressed_memory_benchmark'
        for sha,encoded in doc['primary_blobs'].items():
            raw=base64.b64decode(encoded);packed=zlib.compress(raw,1)
            doc['primary_blobs'][sha]=dict(bytes=len(raw),encoding='zlib-rfc1950-base64-v1',
                encoded_bytes=len(packed),base64=base64.b64encode(packed).decode())
        path.write_text(json.dumps(doc));return doc

    def test_compressed_all_rows_one_and_four_channels_and_explicit_mode(self):
        with tempfile.TemporaryDirectory() as d:
            for channels in (1,4):
                p=Path(d)/str(channels);self.compressed_fixture(p,channels)
                result=audit_payload(p,2,channels,frames_per_trial=12,compressed=True)
                self.assertEqual(result['potential_values'],24*channels)
                self.assertEqual(result['primary_encoding'],'zlib-rfc1950-base64-v1')
                with self.assertRaises(ValueError):audit_payload(p,2,channels,frames_per_trial=12)

    def test_compressed_rehashed_wrong_potential_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';doc=self.compressed_fixture(p);key=next(iter(doc['primary_blobs']))
            value=doc['primary_blobs'].pop(key);raw=zlib.decompress(base64.b64decode(value['base64']))
            raw=raw.replace(b'0,0,0\n',b'0,0,7\n',1);packed=zlib.compress(raw,1)
            doc['primary_blobs'][hashlib.sha256(raw).hexdigest()]={**value,'bytes':len(raw),
                'encoded_bytes':len(packed),'base64':base64.b64encode(packed).decode()}
            p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'potential'):audit_payload(p,2,1,frames_per_trial=12,compressed=True)

    def test_compressed_inner_duplicate_fields_and_stream_tail_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data';doc=self.compressed_fixture(p)
            text=p.read_text();p.write_text(text.replace('"encoded_bytes":','"bytes":1,"encoded_bytes":',1))
            with self.assertRaisesRegex(ValueError,'duplicate'):audit_payload(p,2,1,frames_per_trial=12,compressed=True)
            value=next(iter(doc['primary_blobs'].values()));packed=base64.b64decode(value['base64'])+b'garbage'
            value.update(encoded_bytes=len(packed),base64=base64.b64encode(packed).decode());p.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):audit_payload(p,2,1,frames_per_trial=12,compressed=True)


if __name__=='__main__':unittest.main()
