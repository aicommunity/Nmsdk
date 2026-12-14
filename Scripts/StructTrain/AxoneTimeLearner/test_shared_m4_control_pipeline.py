"""Twelve boundary refusals; no model, dispatch, or process stop."""
import copy
import unittest
import shared_m4_control_pipeline as p


class SharedM4ControlBoundary(unittest.TestCase):
    def setUp(self):
        self.root = 'a' * 40
        self.owner = dict(kind='axone_reserved_native_sequence_owner', producer_root=self.root, finished=False, complete=False,
            phase='both_native_closed_original_poller_resume_pending', stages={})
        for key, count in (('shared216', 216), ('targeted13', 13)):
            self.owner['stages'][key] = dict(expected_count=count, all_owned_processes_closed=True, sealed=True, quantity_settled=True, success=False)
        self.ready = dict(producer_root=self.root, source_admission_verified=True, pid=123)
        self.parents = [dict(root_commit=root, finished=True, native_owned_job=dict(all_processes_closed=True)) for root in
            ('ce7def2ee29790f77d791f5d43e3da7780ab3fb6', '732244a2a3cb8c120225db88d2a6e19ebfb1a3d7')]
    def check(self): return p.boundary(self.owner, self.ready, self.parents, self.root)
    def reject(self):
        with self.assertRaises(ValueError): self.check()
    def test_closed_negative_native_is_not_automatically_repeated(self): self.check()
    def test_running_sequence_phase_is_refused(self): self.owner['phase'] = 'first_real_shared216'; self.reject()
    def test_finished_sequence_is_refused(self): self.owner['finished'] = True; self.reject()
    def test_an_extra_stage_cannot_borrow_the_boundary(self): self.owner['stages']['other'] = {}; self.reject()
    def test_changed_original_count_is_refused(self): self.owner['stages']['shared216']['expected_count'] = 1; self.reject()
    def test_unclosed_job_is_refused(self): self.owner['stages']['targeted13']['all_owned_processes_closed'] = False; self.reject()
    def test_unsealed_stage_is_refused(self): self.owner['stages']['shared216']['sealed'] = False; self.reject()
    def test_unsettled_quantity_is_refused(self): self.owner['stages']['targeted13']['quantity_settled'] = False; self.reject()
    def test_running_original195_is_refused(self): self.parents[1]['finished'] = False; self.reject()
    def test_another_original175_is_refused(self): self.parents[0]['root_commit'] = 'f' * 40; self.reject()
    def test_foreign_ready_root_is_refused(self): self.ready['producer_root'] = 'b' * 40; self.reject()
    def test_invalid_parent_pid_is_refused(self): self.ready['pid'] = 0; self.reject()


if __name__ == '__main__': unittest.main()
