import json
import os
from pathlib import Path
import stat
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner.immutable_data_dedup import make_plan, apply_plan, share_closed_group
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, ReservationError


@unittest.skipUnless(os.name == 'posix', 'POSIX immutable storage operation')
class ImmutableDataDedupTests(unittest.TestCase):
    def test_owned_scope_read_does_not_change_lease_and_rejects_released(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            reg = Reservations(root/'ledger.sqlite3', capacity=dict(slots=1, memory_bytes=1024**3, disk_bytes=1024**3))
            lease = reg.reserve('owned-read', [dict(path=str(root), access='write')],
                                demands=dict(slots=1, memory_bytes=1024, disk_bytes=1024), ttl_seconds=60)
            result = reg.owned_lease(lease['token'])
            self.assertEqual(result['resources'][0]['canonical_path'], str(root))
            result['resources'].clear()
            self.assertEqual(len(reg.owned_lease(lease['token'])['resources']), 1)
            reg.release(lease['token'], note='owned scope fixture closed')
            with self.assertRaisesRegex(ReservationError, 'reservation_not_held'):
                reg.owned_lease(lease['token'])

    def test_group_full_bytes_single_inode_and_frozen_mismatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            names = ['a', 'b', 'c', 'd']
            for name in names:(root/name).write_bytes(b'exact historical bytes\r\n'*5000)
            reg = Reservations(root/'ledger.sqlite3', capacity=dict(slots=1, memory_bytes=1024**3, disk_bytes=1024**3))
            lease = reg.reserve('group', [dict(path=str(root), access='write')],
                                demands=dict(slots=1, memory_bytes=1024, disk_bytes=1024), ttl_seconds=60)
            try:
                result = share_closed_group(root, names, reg, lease['token'], root/'journal.jsonl',
                                            closure_evidence={'fixture': 'closed'})
                self.assertEqual(result['redundant_copies_removed'], 3)
                self.assertEqual(len({(root/n).stat().st_ino for n in names}), 1)
                self.assertEqual((root/'a').stat().st_nlink, 4)
                self.assertEqual((root/'d').read_bytes(), b'exact historical bytes\r\n'*5000)
                self.assertFalse((root/'a').stat().st_mode & 0o222)
                with self.assertRaisesRegex(ValueError, 'independent_equal_size'):
                    share_closed_group(root, names, reg, lease['token'], root/'repeat.jsonl',
                                       closure_evidence={'fixture': 'closed'})
                for name, value in [('x', b'abc'), ('y', b'abd')]:
                    (root/name).write_bytes(value)
                with self.assertRaisesRegex(ValueError, 'bytes_differ'):
                    share_closed_group(root, ['x','y'], reg, lease['token'], root/'mismatch.jsonl',
                                       closure_evidence={'fixture': 'closed'})
                self.assertFalse((root/'x').samefile(root/'y'))
                self.assertEqual((root/'y').read_bytes(), b'abd')
            finally:reg.release(lease['token'], note='group fixture closed')

    def test_real_paths_leases_bytes_and_readonly_links(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve(); original = b'unchanged evidence\n'*1000
            for name in ('model.json', 'model-after.json'):
                (root/name).write_bytes(original)
            plan = make_plan(root, [['model.json', 'model-after.json']],
                             closure_evidence={'fixture': 'closed'})
            reg = Reservations(root/'ledger.sqlite3', capacity=dict(slots=1, memory_bytes=1024**3, disk_bytes=1024**3))
            lease = reg.reserve('fixture', [dict(path=str(root), access='write')],
                                demands=dict(slots=1, memory_bytes=1024, disk_bytes=1024), ttl_seconds=60)
            try:
                result = apply_plan(plan, reg, lease['token'], root/'journal.jsonl')
                self.assertEqual(result['files_shared'], 1)
                a, b = root/'model.json', root/'model-after.json'
                self.assertTrue(a.samefile(b)); self.assertEqual(b.read_bytes(), original)
                self.assertFalse(stat.S_IMODE(a.stat().st_mode) & 0o222)
                self.assertEqual(json.loads((root/'journal.jsonl').read_text().splitlines()[-1])['event'], 'complete')
            finally:
                reg.release(lease['token'], note='fixture closed')

    def test_changed_preimage_and_alias_never_replace_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for name in ('a', 'b'):
                (root/name).write_bytes(b'original')
            plan = make_plan(root, [['a', 'b']], closure_evidence={'fixture': 'closed'})
            (root/'b').write_bytes(b'modified')
            reg = Reservations(root/'ledger.sqlite3', capacity=dict(slots=1, memory_bytes=1024**3, disk_bytes=1024**3))
            lease = reg.reserve('fixture', [dict(path=str(root), access='write')],
                                demands=dict(slots=1, memory_bytes=1024, disk_bytes=1024), ttl_seconds=60)
            try:
                with self.assertRaisesRegex(ValueError, 'preimage_changed'):
                    apply_plan(plan, reg, lease['token'], root/'journal.jsonl')
                self.assertEqual((root/'b').read_bytes(), b'modified')
                self.assertFalse((root/'journal.jsonl').exists())
                (root/'alias').symlink_to(root/'a')
                with self.assertRaisesRegex(ValueError, 'file_alias'):
                    make_plan(root, [['a', 'alias']], closure_evidence={'fixture': 'closed'})
            finally:
                reg.release(lease['token'], note='fixture closed')


if __name__ == '__main__':
    unittest.main()
