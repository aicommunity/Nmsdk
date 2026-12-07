import copy
import json
import os
import unittest
from pathlib import Path
import native_sequence_guard as guard


class NativeSequenceGuard(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path(os.environ['AXONE_SEQUENCE_CONFIG']).read_bytes())
        self.old = dict(kind='axone_full216_reserved_node_native_owner', root_commit=guard.SHARED_ROOT,
            finished=False, complete=False, native216_started=False, poller_restarted=False, models_executed=False, phase=guard.OLD_PHASE)
        self.ready = dict(kind='axone_native_sequence_ready', producer_root='a' * 40, source_admission_verified=True,
            models_executed=False, awaiting_metadata_handoff=True, pid=123)
        self.native = dict(pid=10588, running=True, creation_unix_ms=1796592816864, owner_finished=False)

    def check(self, **kw):
        return guard.handoff(self.config, self.old, self.ready, self.native, producer_root='a' * 40,
            no_native_outputs=kw.get('no_native_outputs', True), same_waiter_identity=kw.get('same_waiter_identity', True))

    def test_idle_only_handoff(self): self.assertTrue(self.check()['original216_not_started'])
    def test_already_started216_is_rejected(self):
        self.old['native216_started'] = True
        with self.assertRaises(ValueError): self.check()
    def test_changed_wait_phase_is_rejected(self):
        self.old['phase'] = 'first_real_unsplit216_native'
        with self.assertRaises(ValueError): self.check()
    def test_closed_old_owner_is_rejected(self):
        self.old['finished'] = True
        with self.assertRaises(ValueError): self.check()
    def test_closed_native195_is_rejected(self):
        self.native['running'] = False
        with self.assertRaises(ValueError): self.check()
    def test_reused_native_pid_is_rejected(self):
        self.native['creation_unix_ms'] += 1
        with self.assertRaises(ValueError): self.check()
    def test_unqualified_replacement_is_rejected(self):
        self.ready['source_admission_verified'] = False
        with self.assertRaises(ValueError): self.check()
    def test_foreign_replacement_is_rejected(self):
        self.ready['producer_root'] = 'b' * 40
        with self.assertRaises(ValueError): self.check()
    def test_existing_native_outputs_are_rejected(self):
        with self.assertRaises(ValueError): self.check(no_native_outputs=False)
    def test_reused_waiter_pid_is_rejected(self):
        with self.assertRaises(ValueError): self.check(same_waiter_identity=False)
    def test_order_and_original_limits_cannot_change(self):
        self.config['stages'].reverse()
        with self.assertRaises(ValueError): guard.launch(self.config)
    def test_no_resume_before_closed_sealed_accounted_stage(self):
        value = dict(all_owned_processes_closed=True, sealed=True, quantity_settled=True)
        self.assertTrue(guard.closed_stage(value))
        for key in value:
            broken = copy.deepcopy(value);broken[key] = False
            self.assertFalse(guard.closed_stage(broken))


if __name__ == '__main__': unittest.main()
