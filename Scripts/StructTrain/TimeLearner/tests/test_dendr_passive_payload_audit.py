import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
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


if __name__=='__main__':unittest.main()
