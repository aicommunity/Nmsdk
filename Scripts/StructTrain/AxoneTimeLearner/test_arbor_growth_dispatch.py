"""Atomic claim and reader boundaries on files; no neuronal models or Native."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_arbor_growth_case as p


class GrowthDispatch(unittest.TestCase):
    def setUp(self):
        base=Path(os.environ['AXONE_GROWTH_DISPATCH_TEST_ROOT']).resolve(strict=True)
        p.need(base.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')), 'test_directory_scope')
        self.root=base/self._testMethodName;self.root.mkdir()
        self.case='span25_uniform_managed';self.code='a'*40
        self.config=dict(id=self.case,span_ms=25,donor_ids=p.r.design.donor_ids(self.case),source_isi_s=[.001,.004,.008,.012],
            expected_source_ticks=[20,100,260,500],frequency_hz=20000,attachment_segment=1,
            attachment_section_policy='original_host_root_section',receiver_checkpoints=[1,2,4,8,16],
            rollback_before_each_attachment=True,retention_after_every_attachment=True,cold_replay_at_each_checkpoint=True)
        self.parents={f'span25_{method}':dict(tree='1'*64,receiver='2'*64,images='3'*64,original_training='4'*64)
            for method in p.r.design.transfer.METHODS}
        self.key,self.value=p.identity(self.config,self.parents)
        self.registry=self.root/'claims';self.registry.mkdir()

    def test_01_schedule_identity_survives_json_storage(self):
        self.assertEqual(self.value,json.loads(p.encoded(self.value)))
    def test_02_metadata_paths_and_root_do_not_change_primary(self):
        changed=dict(self.config,data_root='another-path',binding_source_commit='b'*40,capacity_policy={'else':'where'})
        self.assertEqual(p.identity(changed,self.parents),(self.key,self.value))
    def test_03_parent_pointer_resealing_cannot_change_physical_key(self):
        c=dict(self.config,component_admission={'archive_relative':'another'},parent_bundle={'bytes':123})
        self.assertEqual(p.identity(c,self.parents)[0],self.key)
    def test_04_one_changed_donor_receiver_changes_primary(self):
        parents=deepcopy(self.parents);parents['span25_uniform_activity_frozen']['receiver']='5'*64
        self.assertNotEqual(p.identity(self.config,parents)[0],self.key)
    def test_05_missing_donor_is_rejected(self):
        parents=dict(self.parents);parents.pop('span25_hetero_managed')
        with self.assertRaises(ValueError):p.identity(self.config,parents)
    def test_06_reordered_scientific_donors_are_rejected(self):
        with self.assertRaises(ValueError):p.identity(dict(self.config,donor_ids=list(reversed(self.config['donor_ids']))),self.parents)
    def test_07_changed_input_changes_primary(self):
        c=deepcopy(self.config);c['source_isi_s'][1]+=.00005
        self.assertNotEqual(p.identity(c,self.parents)[0],self.key)
    def test_08_sixteen_claimants_have_exactly_one_winner(self):
        def claim(i):
            try:p.acquire(self.registry,self.key,self.value,self.code);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=8) as pool:values=list(pool.map(claim,range(16)))
        self.assertEqual(values.count(True),1);self.assertEqual(len(list(self.registry.glob('*/claim.json'))),1)
    def test_09_another_source_cannot_replay_claimed_primary(self):
        p.acquire(self.registry,self.key,self.value,self.code)
        with self.assertRaisesRegex(ValueError,'already_claimed'):p.acquire(self.registry,self.key,self.value,'b'*40)
    def test_10_partial_claim_is_not_automatically_released(self):
        (self.registry/self.key).mkdir()
        with self.assertRaisesRegex(ValueError,'already_claimed'):p.acquire(self.registry,self.key,self.value,self.code)
    def test_11_existing_claim_requires_original_root(self):
        p.acquire(self.registry,self.key,self.value,self.code)
        with self.assertRaises(ValueError):p.existing(self.registry,self.key,self.value,'b'*40)
    def test_12_native_admission_is_consumed_once(self):
        p.acquire(self.registry,self.key,self.value,self.code);gate=self.root/p.attempt(self.key);gate.mkdir()
        with patch.object(p.r,'CLAIMS',self.registry),patch.object(p,'physical_parents',return_value=self.parents):
            value=p.admit_native(self.config,{},self.code,gate)
            self.assertFalse(value['consumption']['native_execution_attested'])
            with self.assertRaises(FileExistsError):p.admit_native(self.config,{},self.code,gate)
    def test_13_wrong_native_output_does_not_consume_admission(self):
        p.acquire(self.registry,self.key,self.value,self.code);gate=self.root/'wrong';gate.mkdir()
        with patch.object(p.r,'CLAIMS',self.registry),patch.object(p,'physical_parents',return_value=self.parents):
            with self.assertRaises(ValueError):p.admit_native(self.config,{},self.code,gate)
        self.assertFalse((self.registry/self.key/'native-admitted.json').exists())
    def test_14_archived_readback_does_not_reopen_live_registry(self):
        p.acquire(self.registry,self.key,self.value,self.code);gate=self.root/p.attempt(self.key);gate.mkdir()
        with patch.object(p.r,'CLAIMS',self.registry),patch.object(p,'physical_parents',return_value=self.parents):
            p.admit_native(self.config,{},self.code,gate)
        with patch.object(p.r,'CLAIMS',self.root/'unavailable'),patch.object(p,'physical_parents',return_value=self.parents):
            result=p.archived_claim(gate,self.config,{},self.code)
        self.assertFalse(result['live_registry_reopened']);self.assertFalse(result['actual_native_attested_by_claim'])
    def test_15_changed_archived_parent_is_rejected(self):
        p.acquire(self.registry,self.key,self.value,self.code);gate=self.root/p.attempt(self.key);gate.mkdir()
        with patch.object(p.r,'CLAIMS',self.registry),patch.object(p,'physical_parents',return_value=self.parents):p.admit_native(self.config,{},self.code,gate)
        changed=deepcopy(self.parents);changed[self.case]['tree']='6'*64
        with patch.object(p,'physical_parents',return_value=changed):
            with self.assertRaises(ValueError):p.archived_claim(gate,self.config,{},self.code)
    def test_16_active_native_model_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'active_model'):p.require_idle([{'Name':'Test_PulseLib_StorageComponents.exe','ProcessId':123}])
    def test_17_active_build_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'active_model'):p.require_idle([{'Name':'cl.exe','ProcessId':123}])
    def test_18_non_model_service_does_not_complete_or_block_science(self):
        rows=[{'Name':'python.exe','ProcessId':123}];self.assertEqual(p.require_idle(rows),rows)
    def test_19_changed_worker_request_stops_before_source(self):
        path=self.root/'request.json';path.write_bytes(b'{}')
        with patch.object(p,'context',side_effect=AssertionError('unexpected source access')):
            with self.assertRaisesRegex(ValueError,'immutable_worker_request'):p.worker(type('Args',(),{'worker_request':path,'request_sha256':'0'*64})())
    def test_20_missing_arguments_do_not_take_global_lock(self):
        with patch.object(sys,'argv',['growth']),patch.object(p,'exclusive_dispatch',side_effect=AssertionError('unexpected lock')):
            with self.assertRaisesRegex(ValueError,'complete_arguments'):p.main()


if __name__ == '__main__':unittest.main()
