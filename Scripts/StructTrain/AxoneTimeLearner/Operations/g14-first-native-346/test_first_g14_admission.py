"""Corrupt copies of the actual prestart observations, never a neural model."""
import copy
import json
import os
from pathlib import Path
import unittest
import first_g14_admission as guard


class FirstG14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(os.environ['AXONE_G14_346_INPUTS']);assert p.stat().st_size<=1024**2
        cls.original=json.loads(p.read_bytes())
    def setUp(self):self.value=copy.deepcopy(self.original)
    def reject(self,reason):
        with self.assertRaisesRegex(ValueError,reason):guard.admit(self.value)
    def test_actual_closed_memory_preflight_admits_only_first_native(self):
        result=guard.admit(self.value)
        self.assertFalse(result['scientific_execution_attested'])
        self.assertFalse(result['new_native_retry_allowed'])
    def test_positive_original_result_is_not_this_recovery(self):
        self.value['original']['complete']=True;self.reject('original_failure')
    def test_another_original_failure_is_rejected(self):
        self.value['original']['error']='other';self.reject('original_failure')
    def test_changed_compiled_source_is_rejected(self):
        self.value['original']['compiled_root_commit']='a'*40;self.reject('original_failure')
    def test_repeated_training_is_rejected(self):
        self.value['original']['training_repeated']=True;self.reject('original_failure')
    def test_nonempty_previous_ledger_is_rejected(self):
        self.value['old_ledger']['allocations']=[{'state':'held'}];self.reject('old_registry_was_empty')
    def test_previous_group_manifest_is_rejected(self):
        self.value['old_registry_groups']=1;self.reject('old_registry_was_empty')
    def test_unobserved_old_exit_is_rejected(self):
        self.value['observed_group']['group_exit_observed']=False;self.reject('original_process_not_closed')
    def test_pid_reuse_cannot_replace_the_original_identity(self):
        self.value['observed_group']['process_times']['creation_filetime']='1';self.reject('original_process_not_closed')
    def test_still_live_original_group_is_rejected(self):
        self.value['old_group_identity_live']=True;self.reject('actual_no_start_observation')
    def test_unverified_share_is_rejected(self):
        self.value['verified_shared_volume']=False;self.reject('actual_no_start_observation')
    def test_missing_case_is_rejected(self):
        self.value['rows'].pop();self.reject('exact_first_ten')
    def test_duplicate_attempt_is_rejected(self):
        self.value['rows'][1]['attempt_id']=self.value['rows'][0]['attempt_id'];self.reject('exact_first_ten')
    def test_started_primary_claim_is_rejected(self):
        self.value['rows'][0]['started_exists']=True;self.reject('a_native_was_already_started')
    def test_local_native_output_is_rejected(self):
        self.value['rows'][0]['local_native_exists']=True;self.reject('a_native_was_already_started')
    def test_central_native_output_is_rejected(self):
        self.value['rows'][0]['central_native_exists']=True;self.reject('a_native_was_already_started')
    def test_unverified_runtime_is_rejected(self):
        self.value['rows'][0]['runtime_verified']=None;self.reject('prepared_runtime_not_verified')
    def test_unverified_manifest_is_rejected(self):
        self.value['rows'][0]['manifest_verified']=False;self.reject('prepared_runtime_not_verified')


if __name__=='__main__':unittest.main()
