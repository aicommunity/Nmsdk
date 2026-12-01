"""Filesystem/SQLite identities and real service jobs; no neuronal models."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import sys
import unittest

import main_evaluation_claim as claims
from main_capacity import DiskCapacity
import run_arbor_transfer_case as dispatch
import arbor_transfer_runtime as t

class ArborTransferDispatch(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_ARBOR_DISPATCH_TEST_ROOT']).resolve(strict=True)
        if not base.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')):raise RuntimeError('unit_directory_scope')
        self.root=base/self._testMethodName;self.root.mkdir()
        self.binding={'case_id':'unit_case','native_pointer':{'manifest_sha256':'1'*64},'archive':{'raw_sha256':'2'*64}}
    def test_sixteen_concurrent_claims_have_exactly_one_winner(self):
        registry=self.root/'claims';registry.mkdir()
        def claim(i):
            try:claims.acquire(registry,'unit_case',self.binding,'3'*40,'unit-attempt-'+str(i),protocol_id=t.PROTOCOL);return True
            except ValueError as error:
                self.assertEqual(str(error),'main_eval_primary_already_claimed_no_retry');return False
        with ThreadPoolExecutor(max_workers=8) as pool:winners=list(pool.map(claim,range(16)))
        self.assertEqual(winners.count(True),1);self.assertEqual(len(list(registry.glob('*/claim.json'))),1)
    def test_another_source_commit_cannot_replay_the_same_primary(self):
        registry=self.root/'claims';registry.mkdir()
        claims.acquire(registry,'unit_case',self.binding,'3'*40,'unit-first',protocol_id=t.PROTOCOL)
        with self.assertRaisesRegex(ValueError,'already_claimed'):
            claims.acquire(registry,'unit_case',self.binding,'4'*40,'unit-new-source',protocol_id=t.PROTOCOL)
    def test_missing_owner_record_does_not_release_a_claim(self):
        registry=self.root/'claims';registry.mkdir();key,_=claims.primary_identity('unit_case',self.binding,t.PROTOCOL);(registry/key).mkdir()
        with self.assertRaisesRegex(ValueError,'already_claimed'):
            claims.acquire(registry,'unit_case',self.binding,'3'*40,'unit-owner-gone',protocol_id=t.PROTOCOL)
    def test_P6_and_P8_have_separate_primary_identities(self):
        a,_=claims.primary_identity('unit_case',self.binding,'P6-all-spans-local-m4-evaluation-v2')
        b,_=claims.primary_identity('unit_case',self.binding,t.PROTOCOL)
        self.assertNotEqual(a,b)
    def test_metadata_bytes_do_not_double_count_overlapping_paths(self):
        folder=self.root/'records';folder.mkdir();path=folder/'unit.json';path.write_bytes(b'unit metadata')
        self.assertEqual(dispatch.tree_bytes([folder,path,folder]),len(b'unit metadata'))
    def test_metadata_retention_remains_reserved_without_a_native_proof(self):
        data=self.root/'unit-data';data.mkdir()
        pool=DiskCapacity.create(self.root/'registry',data,'unit-only-not-an-archive','UNITONLY',1024**3)
        meta=pool.reserve('unit-retention-metadata','unit_case_metadata','3'*40,128*1024**2,'unit-metadata-owner-0001')
        pool.reserve('unit-primary','unit_case','3'*40,512*1024**2,'unit-native-owner-0000001')
        proof=pool.admit(meta,case_id='unit_case_metadata',root_commit='3'*40,storage_id='unit-only-not-an-archive',minimum_bytes=128*1024**2)
        with pool.transaction() as db:
            quantity=pool.quantities(db);states=[r[0] for r in db.execute('SELECT state FROM allocations')]
        self.assertEqual(quantity['reserved_bytes'],640*1024**2);self.assertEqual(quantity['committed_bytes'],0)
        self.assertEqual(states,['reserved','reserved']);self.assertTrue(proof)
    def policy(self):
        value=t.dispatch_limits();value.update(analysis_job_memory_bytes=256*1024**2,analysis_job_wall_seconds=10,
            metadata_retention_reservation_bytes=8*1024**2);return value
    def test_positive_service_reader_job_is_closed(self):
        result=dispatch.supervise_reader(python=sys.executable,entry=Path(__file__).with_name('windows_worker_probe.py'),
            arguments=['positive'],output=self.root/'reader-job',metadata_paths=[self.root],policy=self.policy(),minimum_free_bytes=0)
        self.assertIs(result['worker']['all_processes_closed'],True);self.assertEqual(result['worker']['execution'],'completed')
        self.assertEqual(result['worker']['returncode'],0);self.assertIsNone(result['stop_reason'])
        self.assertIs(result['final_guard_after_job_closure'],True)
        self.assertLessEqual(result['final_metadata_bytes'],result['peak_metadata_bytes'])
    def test_metadata_budget_cancels_the_owned_service_job(self):
        policy=self.policy();policy['metadata_retention_reservation_bytes']=policy['metadata_stop_margin_bytes']
        result=dispatch.supervise_reader(python=sys.executable,entry=Path(__file__).with_name('windows_worker_probe.py'),
            arguments=['sleep'],output=self.root/'reader-job',metadata_paths=[self.root],policy=policy,minimum_free_bytes=0)
        self.assertEqual(result['stop_reason'],'metadata_retention_threshold');self.assertIs(result['worker']['all_processes_closed'],True)
        self.assertNotEqual(result['worker']['execution'],'completed')

if __name__=='__main__':unittest.main()
