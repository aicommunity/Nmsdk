"""Metadata-only P4 claims, phase ordering and bounded-reader guards."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import math
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_training_claim as claims
import run_main_matrix_case as case
import run_main_matrix_batch as batch
import main_canonical_phase as phase

CONDITION={'id':'axone_span25_c25pf_ns_canonical_b128','method':'axone','isi_s':[.000520833,.00416667,.00833333,.0125]}

class MainMatrixDispatch(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='matrix-dispatch-unit-',dir=base);self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def claim(self,root='1'*40,attempt='unit-main-01'):
        return claims.acquire(self.root,CONDITION,'a'*64,root,attempt)
    def test_one_of_sixteen_concurrent_claimants_wins(self):
        def claim(_):
            try:self.claim();return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=16) as pool:self.assertEqual(sum(pool.map(claim,range(16))),1)
    def test_source_commit_change_cannot_repeat_primary_training(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'already_claimed'):self.claim('2'*40,'unit-new-root-01')
    def test_incomplete_claim_is_not_automatically_released(self):
        key,_=claims.identity(CONDITION,'a'*64);(self.root/key).mkdir()
        with self.assertRaisesRegex(ValueError,'already_claimed'):self.claim()
    def test_existing_claim_has_the_same_primary_attempt(self):
        path=self.claim();self.assertEqual(claims.existing(self.root,CONDITION,'a'*64,'unit-main-01'),path)
    def test_existing_claim_cannot_be_borrowed_by_another_attempt(self):
        self.claim()
        with self.assertRaisesRegex(ValueError,'not_the_same_attempt'):claims.existing(self.root,CONDITION,'a'*64,'unit-other-01')
    def test_changed_binary64_input_is_a_different_scientific_condition(self):
        changed=deepcopy(CONDITION);changed['isi_s'][0]=math.nextafter(changed['isi_s'][0],math.inf)
        self.assertNotEqual(claims.identity(CONDITION,'a'*64)[0],claims.identity(changed,'a'*64)[0])
    def test_receiver_reference_is_part_of_primary_identity(self):
        self.assertNotEqual(claims.identity(CONDITION,'a'*64)[0],claims.identity(CONDITION,'b'*64)[0])
    def test_analysis_threshold_stops_with_margin(self):
        self.assertEqual(case.reader_guard(case.ANALYSIS_BYTES-case.STOP_MARGIN,0,100*case.GIB,64*case.GIB),'analysis_output_threshold')
    def test_metadata_threshold_stops_with_margin(self):
        self.assertEqual(case.reader_guard(0,case.META_BYTES-case.STOP_MARGIN,100*case.GIB,64*case.GIB),'metadata_output_threshold')
    def test_low_disk_space_stops_reader(self):
        self.assertEqual(case.reader_guard(0,0,63*case.GIB,64*case.GIB),'minimum_free_disk_bytes')
    def test_bounded_reader_can_continue(self):
        self.assertIsNone(case.reader_guard(1024,1024,100*case.GIB,64*case.GIB))
    def test_canonical_order_begins_with_the_declared_25ms_control(self):
        ids=batch.ordered(phase.canonical_ids());self.assertEqual(len(ids),60)
        self.assertEqual(ids[0],'axone_span25_c25pf_ns_canonical_b128')
        self.assertEqual(ids[-1],'axone_span480_c1000pf_rs_canonical_b2048')
    def test_whole_matrix_retains_sixty_plus_two_hundred_conditions(self):
        self.assertEqual(len(batch.ordered(phase.all_ids())),260)
        self.assertEqual(len(batch.ordered(phase.all_ids()-phase.canonical_ids())),200)
    def test_unknown_case_cannot_enter_the_batch(self):
        with self.assertRaisesRegex(RuntimeError,'unknown_condition'):batch.ordered({'unknown'})
    def test_owned_output_accounting_deduplicates_overlapping_paths(self):
        folder=self.root/'output';folder.mkdir();(folder/'unit.txt').write_bytes(b'12345')
        self.assertEqual(case.tree_bytes([folder,folder/'unit.txt']),5)
    def test_primary_identity_ignores_dictionary_order(self):
        reversed_condition=dict(reversed(list(CONDITION.items())))
        self.assertEqual(claims.identity(CONDITION,'a'*64),claims.identity(reversed_condition,'a'*64))

if __name__=='__main__':unittest.main()
