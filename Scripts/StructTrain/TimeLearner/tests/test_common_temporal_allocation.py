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

    def test_prefix_is_provisional_and_causal(self):
        from types import SimpleNamespace
        from ..packet_project_allocation import prefix_observation
        cue = dict(ticks=[490,510], v1=.25, v2=.5, radius=.125)
        row = SimpleNamespace(potential=[0.]*511)
        row.potential[490], row.potential[510] = .25, .5
        a = prefix_observation(row, cue)
        self.assertTrue(a['match'])
        row.potential.extend([999.]*500)
        self.assertEqual(prefix_observation(row, cue), a)
        row.potential[490] += .125
        self.assertFalse(prefix_observation(row, cue)['match'])
        row.potential[490] -= .125
        self.assertFalse(prefix_observation(row, dict(cue, radius=0))['match'])
        with self.assertRaisesRegex(ValueError, 'prefix format'):
            prefix_observation(row, dict(cue, ticks=[490,520]))

    def test_c12_requires_original_c11(self):
        from ..packet_project_allocation import allocate as project
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            seal(root/'prior', bytes(range(32)), [packet((20,100,270,520))], dict(name='C11'))
            with self.assertRaisesRegex(ValueError, "original C11"):
                project(root/'new', root/'prior', 'a'*64, {}, name='C12')
            self.assertFalse((root/'new').exists())

    def test_live_prefix_uses_observed_front(self):
        from types import SimpleNamespace
        from ..packet_project_allocation import check_live_prefix
        cue = dict(ticks=[490,510], v1=.25, v2=.5, radius=.125)
        row = SimpleNamespace(source=[0.]*21+[1.], potential=[0.]*512)
        row.potential[491], row.potential[511] = .25, .5
        self.assertEqual(check_live_prefix([row], cue, [511]), [511])
        for invalid in ([510], [True], [], [-1], [511.]):
            with self.assertRaises(ValueError):
                check_live_prefix([row], cue, invalid)
        row.potential[491] += .125
        self.assertEqual(check_live_prefix([row], cue, [-1]), [-1])
        self.assertEqual(check_live_prefix([row], dict(cue, radius=0), []), [])
        with self.assertRaisesRegex(ValueError, 'prefix origin'):
            check_live_prefix([SimpleNamespace(source=[],potential=[])], cue, [-1])

    def test_c12_no_admission_no_test(self):
        from ..packet_project_allocation import task
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C12', robust=True, budget_seconds={'block':1},
                        binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), [packet((20,100,270,520))], decl)
            with self.assertRaises(FileNotFoundError):
                task(root, root, 'D', 'part0')
            self.assertFalse((root/'D-part0.json').exists())

    def test_c11_disallows_a_different_previous_design(self):
        from ..packet_project_allocation import allocate as project
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            seal(root/'prior', bytes(range(32)), [packet((20,100,270,520))], dict(name='C10'))
            with self.assertRaisesRegex(ValueError, "original C10"):
                project(root/'new', root/'prior', 'a'*64, {}, name='C11')
            self.assertFalse((root/'new').exists())

    def test_c10_reserves_early_probe_support(self):
        from ..common_temporal_allocation import early_probes, training_controls
        history = (packet((20, 100, 270, 520)),)
        self.assertEqual([p.ticks[2] for p in early_probes((20,112,208,520))],
                         list(range(343,362)))
        self.assertEqual(early_probes((20,112,479,520))[0].ticks[2],100)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"filtered"
            declaration = dict(name='C10', reserve_controls=True, reserve_early=True)
            commitment = seal(root, bytes(range(32)), history, declaration)
            d, _ = verify_seal(root, commitment)
            all_probes = early_probes(d.target.ticks)+training_controls(d.target.ticks)
            self.assertTrue(set(all_probes).isdisjoint(d.calibration+d.test))

    def test_c10_rejects_an_unrelated_predecessor(self):
        from ..packet_project_allocation import allocate as project
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            seal(root/'prior', bytes(range(32)), [packet((20,100,270,520))], {})
            with self.assertRaisesRegex(ValueError, "original C9"):
                project(root/'new', root/'prior', 'a'*64, {}, name='C10')
            self.assertFalse((root/'new').exists())

    def test_c10_requires_individual_admission(self):
        from ..packet_project_allocation import task
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C10', robust=True, reserve_controls=True, reserve_early=True,
                        budget_seconds={'block': 1}, binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), [packet((20,100,270,520))], decl)
            (root/'A-admission.json').write_text('{"method":"A"}')
            with self.assertRaises(FileNotFoundError):
                task(root, root, 'D', 'part0')
            self.assertFalse((root/'D-part0.json').exists())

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

    def test_c13_precommitted_contrasts(self):
        from ..common_temporal_allocation import check_contrasts, contrast_group
        history = [packet((20,100,270,520))]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"panel"
            decl = dict(name='C13', reserve_controls=True, reserve_early=True)
            commit = seal(root, bytes(range(32)), history, decl)
            d, _ = verify_seal(root, commit)
            check_contrasts(d)
            _, x, y, _ = d.target.ticks
            for i, j in [(-2,0), (2,0), (0,-2), (0,2), (1,-1), (-1,1)]:
                self.assertIn(packet((20,x+i,y+j,520)), d.test)
            self.assertEqual(len(set(d.test+d.calibration)), 49)
            self.assertEqual(sum(r.ticks[1] == x for r in d.test), 5)
            self.assertEqual(sum(r.ticks[2] == y for r in d.test), 5)
            self.assertEqual(sum(contrast_group(d.target,r)=='both' for r in d.test), 8)
            # If a required contrast was seen with a different time origin,
            # the target must not be used, even with no previous centre.
            h = history+[packet((21,x+3,y+1,521))]
            after = allocate(bytes(range(32)), h, reserve_controls=True,
                             reserve_early=True, contrasts=True)[0]
            self.assertNotEqual(d.target, after.target)

    def test_c13_rejects_missing_contrast(self):
        from dataclasses import replace
        from ..common_temporal_allocation import check_contrasts
        d = allocate(bytes(32), [packet((20,100,270,520))], contrasts=True,
                     reserve_controls=True, reserve_early=True)[0]
        _, x, y, _ = d.target.ticks
        test = tuple(packet((20,x+1,y+1,520)) if p.ticks[1:3]==(x+1,y-1) else p
                     for p in d.test)
        with self.assertRaisesRegex(ValueError, 'missing close contrasts'):
            check_contrasts(replace(d, test=test))

    def test_c13_requires_previous_and_individual_admission(self):
        from ..packet_project_allocation import allocate as project, task
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C13', reserve_controls=True, reserve_early=True,
                        robust=True, budget_seconds={'block':1}, binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), [packet((20,100,270,520))], decl)
            with self.assertRaisesRegex(ValueError, 'original C12'):
                project(root/'new', root/'sealed', 'a'*64, {}, name='C13')
            for m in 'DA':
                with self.assertRaises(FileNotFoundError):
                    task(root, root, m, 'part0')
                self.assertFalse((root/(m+'-part0.json')).exists())

    def test_c14_same_contrasts_and_no_test_before_admission(self):
        from ..packet_project_allocation import allocate as project, task
        from ..common_temporal_allocation import check_contrasts
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C14', reserve_controls=True, reserve_early=True,
                        robust=True, budget_seconds={'block':1}, binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            history = [packet((20,100,270,520))]
            commit = seal(root/'sealed', bytes(range(32)), history, decl)
            design, _ = verify_seal(root/'sealed', commit)
            check_contrasts(design)
            baseline = allocate(bytes(range(32)), history, reserve_controls=True,
                                reserve_early=True, contrasts=True)[0]
            self.assertEqual(design, baseline)
            with self.assertRaisesRegex(ValueError, 'original C13'):
                project(root/'new', root/'sealed', 'a'*64, {}, name='C14')
            for m in 'DA':
                with self.assertRaises(FileNotFoundError):
                    task(root, root, m, 'part0')
                self.assertFalse((root/(m+'-part0.json')).exists())

    def test_c14r_guard_excludes_history_and_panel(self):
        from types import SimpleNamespace
        from ..packet_recheck import verify_middle_control
        target = packet((20,62,394,520))
        plan = SimpleNamespace(target=target, calibration=(target,), test=(target,))
        self.assertEqual(verify_middle_control(plan, ()), [20,374,414,520])
        with self.assertRaisesRegex(ValueError, 'overlap'):
            verify_middle_control(plan, (packet((21,375,415,521)),))
        plan.test += (packet((20,374,414,520)),)
        with self.assertRaisesRegex(ValueError, 'overlap'):
            verify_middle_control(plan, ())

    def test_c14r_only_original_problem(self):
        from ..packet_recheck import prepare_c14_repeat
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C14', reserve_controls=True, reserve_early=True)
            (root/'declaration.json').write_text(json.dumps(decl))
            seal(root/'sealed', bytes(range(32)), [packet((20,100,270,520))], decl)
            with self.assertRaisesRegex(ValueError, 'wrong C14'):
                prepare_c14_repeat(root/'repeat', root, 'b'*64, {})
            self.assertFalse((root/'repeat').exists())

    def test_c15_middle_control_and_original_split(self):
        from ..common_temporal_allocation import middle_controls, check_contrasts
        from ..packet_project_allocation import allocate as project, task
        self.assertEqual(middle_controls((20,62,394,520)), [packet((20,374,414,520))])
        self.assertEqual(middle_controls((20,138,425,520)), [packet((20,405,445,520))])
        self.assertEqual(middle_controls((20,162,258,520)), [])
        self.assertEqual(middle_controls((20,93,461,520)), [])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            decl = dict(name='C15', reserve_controls=True, reserve_early=True,
                        robust=True, budget_seconds={'block':1}, binary='a'*64, test_hosts=[17,11,4])
            (root/'declaration.json').write_text(json.dumps(decl))
            history = [packet((20,100,270,520))]
            commit = seal(root/'sealed', bytes(range(32)), history, decl)
            design, _ = verify_seal(root/'sealed', commit)
            check_contrasts(design)
            self.assertTrue(set(middle_controls(design.target.ticks)).isdisjoint(
                design.calibration + design.test))
            with self.assertRaisesRegex(ValueError, 'original C14'):
                project(root/'new', root/'sealed', 'a'*64, {}, name='C15')
            for m in 'DA':
                with self.assertRaises(FileNotFoundError):
                    task(root, root, m, 'part0')
                self.assertFalse((root/(m+'-part0.json')).exists())
