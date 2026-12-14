"""Interop with the real C++ writer plus corrupt/bounded-input checks on .15."""
from copy import deepcopy
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import unittest
import zlib

spec = importlib.util.spec_from_file_location('framed_reader_under_test', Path(__file__).with_name('framed_artifacts.py'))
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)


def encoded_fixture(raw):
    blocks = [raw[i:i+65536] for i in range(0, len(raw), 65536)]
    frames = [struct.pack('>I', len(b))+zlib.compress(b, 6) for b in blocks]
    return b'AXQCF001'+b''.join(struct.pack('>I', len(b))+b for b in frames)


def record(name, raw, stored):
    return {'path': name, 'encoding': 'qt-qcompress-frames-v1', 'frame_raw_limit': 65536,
            'frame_count': (len(raw)+65535)//65536, 'raw_bytes': len(raw),
            'raw_sha256': hashlib.sha256(raw).hexdigest(), 'stored_bytes': len(stored),
            'stored_sha256': hashlib.sha256(stored).hexdigest()}


class FramedArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_FRAMED_TEST_ROOT']).resolve(strict=True)
        cls.cpp = Path(os.environ['AXONE_FRAMED_CPP_OUTPUT']).resolve(strict=True)/'AxoneFramedProbe/valid'
        study = json.loads((cls.cpp/'study.json').read_bytes())
        cls.cpp_record = next(r for r in study['artifacts'] if r['encoding'] == 'qt-qcompress-frames-v1')
        cls.expected = b'tick,value\n'+b''.join(f'{i},{(i*37)%997}\n'.encode() for i in range(12000))

    def setUp(self):
        self.directory = self.root/self._testMethodName
        self.directory.mkdir(exist_ok=False)
        self.raw = bytes(range(256))*513
        self.stored = encoded_fixture(self.raw)
        self.path = self.directory/'fixture.csv.qcf'
        self.path.write_bytes(self.stored)
        self.record = record(self.path.name, self.raw, self.stored)

    def consume(self, value=None):
        reader = f.FramedArtifactReader(self.path, value or self.record)
        raw = b''.join(reader.chunks())
        self.assertTrue(reader.verification()['verified'])
        return raw

    def replace_stored(self, stored):
        self.path.write_bytes(stored)
        self.record['stored_bytes'] = len(stored)
        self.record['stored_sha256'] = hashlib.sha256(stored).hexdigest()

    def test_actual_cpp_writer_matches_every_raw_byte(self):
        reader = f.FramedArtifactReader(self.cpp/self.cpp_record['path'], self.cpp_record)
        self.assertEqual(b''.join(reader.chunks()), self.expected)
        self.assertTrue(reader.verification()['verified'])

    def test_actual_cpp_csv_can_be_consumed_incrementally(self):
        reader = f.FramedArtifactReader(self.cpp/self.cpp_record['path'], self.cpp_record)
        rows = csv.DictReader(reader.lines())
        count = 0
        for count, row in enumerate(rows, 1):
            self.assertEqual(row, {'tick': str(count-1), 'value': str(((count-1)*37)%997)})
        self.assertEqual(count, 12000)
        self.assertTrue(reader.verified)

    def test_legacy_qcompress_bytes_remain_unchanged(self):
        study = json.loads((self.cpp/'study.json').read_bytes())
        legacy = next(r for r in study['artifacts'] if r['path'] == 'legacy.json.zlib')
        stored = (self.cpp/legacy['path']).read_bytes()
        self.assertEqual(hashlib.sha256(stored).hexdigest(), legacy['stored_sha256'])
        raw = zlib.decompress(stored[4:])
        self.assertEqual(len(raw), struct.unpack('>I', stored[:4])[0])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), legacy['raw_sha256'])
        self.assertEqual(json.loads(raw), {'scope': 'legacy_format_unchanged', 'value': 17})

    def test_multiple_frames_are_lossless_and_bounded(self):
        reader = f.FramedArtifactReader(self.path, self.record)
        chunks = list(reader.chunks())
        self.assertEqual([len(x) for x in chunks], [65536, 65536, 256])
        self.assertEqual(b''.join(chunks), self.raw)
        self.assertTrue(reader.verified)

    def test_early_stop_never_verifies_the_file(self):
        reader = f.FramedArtifactReader(self.path, self.record)
        chunks = reader.chunks()
        next(chunks)
        chunks.close()
        self.assertFalse(reader.verified)
        with self.assertRaises(ValueError):
            reader.verification()

    def test_reusing_reader_is_rejected(self):
        reader = f.FramedArtifactReader(self.path, self.record)
        list(reader.chunks())
        with self.assertRaises(ValueError):
            list(reader.chunks())

    def test_wrong_magic_is_rejected_even_with_new_stored_hash(self):
        self.replace_stored(b'WRONG001'+self.stored[8:])
        with self.assertRaises(ValueError):
            self.consume()

    def test_truncation_is_rejected(self):
        self.replace_stored(self.stored[:-1])
        with self.assertRaises(ValueError):
            self.consume()

    def test_trailing_bytes_are_rejected(self):
        self.replace_stored(self.stored+b'EXTRA')
        with self.assertRaises(ValueError):
            self.consume()

    def test_huge_frame_is_rejected_before_decompression(self):
        self.replace_stored(self.stored[:8]+struct.pack('>I', 0xffffffff)+self.stored[12:])
        with self.assertRaises(ValueError):
            self.consume()

    def test_false_raw_frame_size_is_rejected(self):
        self.replace_stored(self.stored[:12]+struct.pack('>I', 65537)+self.stored[16:])
        with self.assertRaises(ValueError):
            self.consume()

    def test_decompression_overrun_and_trailing_zlib_are_rejected(self):
        for raw, suffix in ((b'x'*65537, b''), (b'x'*65536, b'trailing')):
            payload = struct.pack('>I', 65536)+zlib.compress(raw)+suffix
            changed = b'AXQCF001'+struct.pack('>I', len(payload))+payload+self.stored[12+struct.unpack('>I', self.stored[8:12])[0]:]
            self.replace_stored(changed)
            with self.assertRaises(ValueError):
                self.consume()

    def test_raw_and_stored_digests_are_both_required(self):
        for key in ('raw_sha256', 'stored_sha256'):
            changed = deepcopy(self.record)
            changed[key] = '0'*64
            with self.assertRaises(ValueError):
                self.consume(changed)

    def test_schema_path_and_boolean_counts_are_rejected(self):
        for key, value in (('path', '../fixture.csv.qcf'), ('frame_count', True),
                           ('raw_bytes', 512*1024**2+1), ('encoding', 'identity'), ('unexpected', 1)):
            changed = deepcopy(self.record)
            changed[key] = value
            with self.assertRaises(ValueError):
                self.consume(changed)

    def test_changed_file_during_iteration_is_rejected(self):
        reader = f.FramedArtifactReader(self.path, self.record)
        chunks = reader.chunks()
        next(chunks)
        stamp = self.path.stat().st_mtime_ns
        os.utime(self.path, ns=(stamp+10000000, stamp+10000000))
        with self.assertRaises(ValueError):
            list(chunks)
        self.assertFalse(reader.verified)

    def test_frame_inventory_must_match_raw_length(self):
        for count in (1, 4):
            changed = deepcopy(self.record)
            changed['frame_count'] = count
            with self.assertRaises(ValueError):
                self.consume(changed)

    def test_csv_line_limit_and_missing_final_newline_are_rejected(self):
        for raw in (b'x'*4097+b'\n', b'tick,value\n0,1'):
            stored = encoded_fixture(raw)
            self.path.write_bytes(stored)
            value = record(self.path.name, raw, stored)
            reader = f.FramedArtifactReader(self.path, value)
            with self.assertRaises(ValueError):
                list(reader.lines())
            self.assertFalse(reader.verified)


if __name__ == '__main__':
    unittest.main()
