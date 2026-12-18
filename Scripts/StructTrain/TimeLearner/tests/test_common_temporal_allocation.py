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

    def test_reserved_training_controls(self):
        from ..common_temporal_allocation import training_controls
        history = (packet((20, 100, 270, 520)),)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"filtered"
            commitment = seal(root, bytes(range(32)), history, {"reserve_controls": True})
            d, _ = verify_seal(root, commitment)
            controls = set(training_controls(d.target.ticks))
            self.assertEqual(len(controls), 7)
            for p in controls:
                p.identities()
            self.assertTrue(controls.isdisjoint(d.calibration+d.test))

    def test_release_requires_matching_protocol(self):
        from ..packet_project_allocation import task
        from ..common_temporal_comparison import digest
        history = (packet((20, 100, 270, 520)),)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C9', time=1, reserve_controls=True, robust=True,
                        budget_seconds={'block': 1}, binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), history, decl)
            proof = dict(protocol='b'*64)
            admission = dict(method='D', proof=proof, sha=digest(proof), model='x', released=2)
            (root/'D-admission.json').write_text(json.dumps(admission))
            with self.assertRaisesRegex(ValueError, 'wrong admission'):
                task(root, root, 'D', 'part0')
            self.assertFalse((root/'D-part0.json').exists())

    def test_recheck_cannot_substitute_a_different_c9(self):
        from ..packet_recheck import prepare
        history = (packet((20, 100, 270, 520)),)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"prior"
            root.mkdir()
            decl = dict(name='C9', time=1, reserve_controls=True, robust=True,
                        binary='a'*64, commits={'root': 'original'})
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), history, decl)
            with self.assertRaisesRegex(ValueError, 'wrong C9 predecessor'):
                prepare(Path(tmp)/'repeat', root, 'b'*64, {'root':'different'})
