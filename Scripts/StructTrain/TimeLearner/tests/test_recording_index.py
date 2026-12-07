import hashlib
from pathlib import Path
import struct
import unittest
from ..recording_index import VerificationIndex
from ..trace_io import TraceError


class RecordingIndexTest(unittest.TestCase):
    def test_large_verification_table_uses_visible_disk_files(self):
        index=VerificationIndex();root=Path(index.directory.name)
        try:
            for sequence in range(70000):
                index.append(sequence,hashlib.sha256(struct.pack('<Q',sequence)).digest())
            index.seal()
            self.assertEqual((root/'frames.bin').stat().st_size,70000*32)
            for sequence in (0,65535,65536,69999):
                self.assertEqual(index.get(sequence),hashlib.sha256(struct.pack('<Q',sequence)).digest())
            self.assertIsNone(index.get(70000))
        finally:
            index.close()
        self.assertFalse(root.exists())

    def test_packet_closures_can_arrive_out_of_trial_order(self):
        index=VerificationIndex()
        try:
            for trial in range(1,4):index.begin_trial(trial)
            index.packet(2,3,'ab'*32);index.packet(1,1,'cd'*32);index.seal()
            self.assertEqual(index.get_packet((2,3)),'ab'*32)
            self.assertEqual(index.get_packet((1,1)),'cd'*32)
            self.assertIsNone(index.get_packet((2,2)))
            self.assertIsNone(index.get_packet((1,3)))
        finally:index.close()

    def test_unsealed_wrong_sequence_and_truncated_indexes_refuse_reads(self):
        index=VerificationIndex()
        try:
            with self.assertRaises(TraceError):index.get(0)
            with self.assertRaises(TraceError):index.append(1,b'x'*32)
            with self.assertRaises(TraceError):index.begin_trial(1000000000000)
            index.append(0,b'x'*32);index.seal();index.frames.truncate(10)
            with self.assertRaisesRegex(TraceError,'truncated'):index.get(0)
        finally:index.close()
