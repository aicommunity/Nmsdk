import base64
import copy
import hashlib
import json
import tempfile
import struct
import zlib
import unittest
from pathlib import Path
from ..model_transport import write_model_transport, resolve_model_transport
from ..native_evidence import load


class ModelTransportTest(unittest.TestCase):
    def test_existing_exact_object_can_use_another_deflate_representation(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);objects=directory/'model-objects';objects.mkdir()
            value=self.fixture();raw=json.dumps(dict(value=value['before']['identity']),ensure_ascii=False,
                                               separators=(',',':'),sort_keys=True).encode()
            encoder=zlib.compressobj(1,strategy=zlib.Z_RLE)
            stored=struct.pack('>I',len(raw))+encoder.compress(raw)+encoder.flush()
            path=objects/(hashlib.sha256(raw).hexdigest()+'.qz');path.write_bytes(stored)
            envelope=write_model_transport(value,directory)
            self.assertEqual(resolve_model_transport(envelope,directory),value)
            self.assertEqual(path.read_bytes(),stored)

    def fixture(self):
        return dict(sha256='fixture_not_native_proof', before=dict(identity=['модель 😀']*2000),
                    after=dict(identity=['модель 😀']*2000), graph=dict(parameters=[1,-0.,2**53-1]))

    def test_roundtrip_exact_objects_and_common_loader(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); value = self.fixture()
            envelope = write_model_transport(value, directory)
            self.assertEqual(value, resolve_model_transport(envelope, directory))
            self.assertEqual(len(list((directory/'model-objects').iterdir())), 2)
            # A second snapshot only adds its changed skeleton, not the identity.
            value['graph']['revision'] = 2
            write_model_transport(value, directory)
            self.assertEqual(len(list((directory/'model-objects').iterdir())), 3)
            path = directory/'model.json'; path.write_text(json.dumps(envelope), encoding='utf-8')
            restored = load(path)
            self.assertEqual(restored, self.fixture())
            restored['before']['identity'][0] = 'changed'
            self.assertNotEqual(restored['before'], restored['after'])

    def test_missing_corrupt_objects_and_envelope_refused(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); envelope = write_model_transport(self.fixture(), directory)
            bad = dict(envelope, payload_sha256='0'*64)
            with self.assertRaisesRegex(ValueError, 'metadata_changed'):
                resolve_model_transport(bad, directory)
            path = next((directory/'model-objects').iterdir()); original = path.read_bytes()
            path.write_bytes(original[:-1])
            with self.assertRaisesRegex(ValueError, 'stored_size'):
                resolve_model_transport(envelope, directory)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                resolve_model_transport(envelope, directory)

    def test_paths_overlaps_and_declared_expansion_budgets(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name); envelope = write_model_transport(self.fixture(), directory)
            metadata = json.loads(base64.b64decode(envelope['payload_base64']))
            def replace(value):
                raw = json.dumps(value).encode()
                return dict(envelope, payload_base64=base64.b64encode(raw).decode(),
                            payload_sha256=hashlib.sha256(raw).hexdigest())
            bad = copy.deepcopy(metadata); bad['root']['path'] = '../escape'
            with self.assertRaisesRegex(ValueError, 'object_name'):
                resolve_model_transport(replace(bad), directory)
            bad = copy.deepcopy(metadata); bad['references'].append(bad['references'][0])
            with self.assertRaisesRegex(ValueError, 'overlapping_path'):
                resolve_model_transport(replace(bad), directory)
            bad = copy.deepcopy(metadata); bad['root']['bytes'] = 2**40
            with self.assertRaisesRegex(ValueError, 'size'):
                resolve_model_transport(replace(bad), directory)
