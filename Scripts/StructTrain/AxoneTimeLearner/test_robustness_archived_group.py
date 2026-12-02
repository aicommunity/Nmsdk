"""Archived boundary components; metadata fixtures do not prove Native execution."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_archived_group as p
import test_robustness_group_admission as fixtures


class ArchivedGroup(unittest.TestCase):
    def setUp(self):
        self.root='a'*40
        self.stage=dict(kind=p.KIND,schema_version=1,root_commit=self.root,analysis_complete=True,
            native_group_complete=True,all_owned_worker_jobs_closed=True,independent_group_audit_complete=False,
            scientific_matrix_complete=False,cases={'case'+str(i):{'native_pointer':{'path':'pointer'+str(i)}} for i in range(10)})
        self.manifest={'group_id':'group-id','owner':{'pid':7,'creation_filetime':'123'}}
        self.registration={'binding':{'pid':8,'job_name':'job'}}
        self.before=dict(kind='axone_native_group_slot_admission',schema_version=2,execution_scope=p.admission.SCOPE,
            case_id='case0',group_id='group-id',scientific_condition_admitted=True,scientific_execution_authorized=True,
            training_attested=False,caller_kernel_job_membership_verified=True,coordinator_lock_observed_held=True,
            caller_pid=9,owner=self.manifest['owner'],worker_binding=self.registration['binding'])

    def boundary(self, before=None, after=None):
        value=before or self.before
        return p.boundary(value, after or deepcopy(value), self.manifest, self.registration, 'case0')

    def test_01_native_stage_header_is_only_metadata(self):self.assertIsNone(p.header(self.stage,self.root))
    def test_02_control_execution_is_not_a_scientific_native_stage(self):
        with self.assertRaises(ValueError):p.header(dict(self.stage,kind='axone_robustness_control_execution'),self.root)
    def test_03_incomplete_stage_or_job_closure_is_refused(self):
        for key in ('analysis_complete','native_group_complete','all_owned_worker_jobs_closed'):
            with self.assertRaises(ValueError):p.header(dict(self.stage,**{key:False}),self.root)
    def test_04_native_stage_cannot_claim_finished_independent_science(self):
        for key in ('independent_group_audit_complete','scientific_matrix_complete'):
            with self.assertRaises(ValueError):p.header(dict(self.stage,**{key:True}),self.root)
    def test_05_missing_or_reused_native_pointer_is_refused(self):
        value=deepcopy(self.stage);value['cases']['case9']=value['cases']['case0']
        with self.assertRaises(ValueError):p.header(value,self.root)
        value['cases'].pop('case9')
        with self.assertRaises(ValueError):p.header(value,self.root)
    def test_06_other_root_and_boolean_schema_are_refused(self):
        for change in ({'root_commit':'b'*40},{'schema_version':True}):
            with self.assertRaises(ValueError):p.header(dict(self.stage,**change),self.root)
    def test_07_equal_boundary_is_only_a_component(self):self.assertIsNone(self.boundary())
    def test_08_changed_after_boundary_is_refused(self):
        with self.assertRaisesRegex(ValueError,'before_after'):self.boundary(after=dict(self.before,caller_pid=99))
    def test_09_engineering_control_cannot_impersonate_scientific_scope(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,execution_scope='native_qualification_only'))
    def test_10_other_case_and_group_cannot_borrow_boundary(self):
        for change in ({'case_id':'other'},{'group_id':'other'}):
            with self.assertRaises(ValueError):self.boundary(dict(self.before,**change))
    def test_11_false_kernel_membership_is_refused(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,caller_kernel_job_membership_verified=False))
    def test_12_missing_coordinator_lock_is_refused(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,coordinator_lock_observed_held=False))
    def test_13_other_owner_or_worker_is_refused(self):
        for change in ({'owner':{'pid':99}},{'worker_binding':{'job_name':'other'}}):
            with self.assertRaises(ValueError):self.boundary(dict(self.before,**change))
    def test_14_archived_admission_does_not_attest_training(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,training_attested=True))
    def test_15_boolean_or_zero_caller_pid_is_refused(self):
        for value in (True,0):
            with self.assertRaises(ValueError):self.boundary(dict(self.before,caller_pid=value))
    def test_16_schema_one_cannot_impersonate_scientific_binding(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,schema_version=1))
    def test_17_archive_mode_does_not_open_live_SQLite_pool(self):
        with patch.object(p.control,'DiskCapacity',side_effect=AssertionError('live registry opened')):
            self.assertIsNone(p.control.quantity_pool({},True))
    def test_18_live_mode_still_requires_the_real_pool(self):
        with patch.object(p.control,'DiskCapacity',side_effect=FileNotFoundError('missing real registry')):
            with self.assertRaises(FileNotFoundError):p.control.quantity_pool({'capacity_policy':{'registry_directory':'absent'}},False)
    def test_19_boolean_archive_selector_cannot_be_replaced_by_integer(self):
        with self.assertRaises(ValueError):p.control.quantity_pool({},1)
    def test_20_archival_control_shape_cannot_admit_new_Native(self):
        fixture=fixtures.ScientificGroup();fixture.setUp();proof=dict(fixture.proof,live_quantity_registry_rechecked=False)
        with self.assertRaises(ValueError):p.admission.control_summary(proof,fixture.root)
    def test_21_archival_control_shape_can_be_read_without_grant(self):
        fixture=fixtures.ScientificGroup();fixture.setUp();proof=dict(fixture.proof,live_quantity_registry_rechecked=False)
        self.assertIsNone(p.admission.control_summary(proof,fixture.root,require_live_quantities=False))
        self.assertIs(proof['runtime_execution_authorized'],False)
    def test_22_original_source_pool_flags_are_not_scientific_acceptance(self):
        value=p.control.initial_result()
        self.assertIs(value['live_quantity_registry_rechecked'],False)
        self.assertIs(value['runtime_execution_authorized'],False)
        self.assertIs(value['scientific_group_execution_accepted'],False)
    def test_23_actual_retained_file_hash_can_be_checked_without_original_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'retained.json';path.write_bytes(b'{}')
            self.assertIsNone(p.same_record({'path':r'C:\missing-registry\record.json',**p.record(path)},path))
    def test_24_changed_retained_bytes_are_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'retained.json';path.write_bytes(b'{}');row={'path':'original',**p.record(path)};path.write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError,'retained_file_changed'):p.same_record(row,path)
    def test_25_full_case_needs_actual_closed_group_pointer(self):
        with self.assertRaisesRegex(ValueError,'closed_native_group_pointer'):
            p.readback(None,None,None,None,None,None,None)
    def test_26_archive_mode_rejects_non_boolean_before_any_read(self):
        with self.assertRaisesRegex(ValueError,'explicit_archive_mode'):p.control.readback(None,None,None,archive_only=1)
    def test_27_control_verifier_rejects_non_boolean_archive_mode(self):
        with self.assertRaisesRegex(ValueError,'explicit_archive_mode'):p.admission.verify_control(None,None,None,None,None,None,archive_only=1)
    def test_28_scientific_admission_must_be_true_in_both_boundaries(self):
        with self.assertRaises(ValueError):self.boundary(dict(self.before,scientific_condition_admitted=False))


if __name__ == '__main__':unittest.main()
