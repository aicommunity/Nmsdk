import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ..common_temporal_comparison import packet
from ..common_temporal_allocation import allocate, seal, verify_seal


class AllocationTest(unittest.TestCase):
    def test_synthetic_round_trip_and_tamper(self):
        history = (packet((20, 100, 270, 520)), packet((11, 428, 469, 511)))
        seed = bytes(range(32))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"synthetic"
            commitment = seal(root, seed, history, {"purpose": "unit test"})
            with self.assertRaises(FileExistsError):
                seal(root, seed, history, {})
            design, old = verify_seal(root, commitment)
            self.assertEqual(old, history)
            self.assertEqual(design, allocate(seed, old)[0])
            self.assertEqual(len(set(design.calibration+design.test)), 49)
            self.assertEqual(design.calibration[0], design.target)
            first, second = root/"axon.closed", root/"dendrite.closed"
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertTrue(all(set(z) == {"expected_source_ticks", "isi_s"}
                                for z in json.loads(first.read_bytes())))
            second.chmod(0o600)
            second.write_bytes(first.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError, "sealed packet"):
                verify_seal(root, commitment)

    def test_sealed_target_neighbourhood(self):
        history = (packet((20, 100, 270, 520)),)
        seed = bytes(range(32))
        a = allocate(seed, history)[0].target
        _, x, y, _ = a.ticks
        # A position exactly 20 ticks away still belongs to the old neighbourhood.
        edge = [20, x + (20 if y-x >= 60 else -20), y, 520]
        declaration = {"distant_from": [list(history[0].ticks), edge]}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"filtered"
            commitment = seal(root, seed, history, declaration)
            d, _ = verify_seal(root, commitment)
            self.assertNotEqual(d.target, a)
            for ref in declaration["distant_from"]:
                self.assertGreater(max(abs(i-j) for i, j in zip(d.target.ticks, ref)), 20)

    def test_history_blocks_shifted_duplicates(self):
        prior = (packet((20, 100, 270, 520)),)
        seed = bytes(range(32))
        a = allocate(seed, prior)[0]
        shifted = tuple(packet(tuple(t+1 for t in x.ticks))
                        for x in set(a.calibration+a.test))
        b = allocate(seed, prior+shifted)[0]
        self.assertFalse(set(a.calibration+a.test) & set(b.calibration+b.test))
        with self.assertRaisesRegex(ValueError, "allocation seed"):
            allocate(b"bad", prior)
