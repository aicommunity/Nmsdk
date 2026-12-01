"""Server-only partition, retry and real quantity tests; no Native pass fixtures."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_capacity as capacity
import run_all_span_local_evaluation_pipeline as reader
import run_all_span_local_evaluation_case as dispatch
import run_local_evaluation_native_group as native
import run_local_evaluation_group_batch as batch
from Scripts.StructTrain.AxoneTimeLearner import local_evaluation_group_state as state


class PreclaimMemoryWait(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.now=0.;self.samples=[];self.reads=0
    def sleep(self,seconds):self.now+=seconds
    def wait(self,values,timeout=10.):
        values=iter(values)
        def read():self.reads+=1;return next(values)
        return native.wait_for_group_memory(read,self.samples.append,clock=lambda:self.now,sleep=self.sleep,timeout=timeout)
    def test_available_ram_must_cover_the_unchanged_full_group_and_reserve(self):
        self.assertEqual(native.REQUIRED_AVAILABLE_MEMORY,17*1024**3)
        value=self.wait([17*1024**3,17*1024**3])
        self.assertTrue(value['memory_admitted']);self.assertEqual(self.reads,2);self.assertEqual(self.now,1.)
    def test_transient_shortage_waits_before_admission(self):
        value=self.wait([16*1024**3,17*1024**3,18*1024**3])
        self.assertEqual(self.reads,3);self.assertFalse(self.samples[0]['memory_admitted'])
        self.assertEqual(value['elapsed_seconds'],2.)
    def test_a_drop_resets_the_required_consecutive_observations(self):
        value=self.wait([17*1024**3,16*1024**3,17*1024**3,17*1024**3])
        self.assertEqual(self.reads,4);self.assertEqual(value['consecutive_adequate_observations'],2)
    def test_deadline_failure_preserves_the_last_insufficient_observation(self):
        with self.assertRaisesRegex(RuntimeError,'memory_wait_expired_before_workers'):
            self.wait([16*1024**3]*3,timeout=2.)
        self.assertEqual(self.reads,2);self.assertFalse(self.samples[-1]['memory_admitted'])
    def test_failed_kernel_query_cannot_become_memory_admission(self):
        with self.assertRaisesRegex(OSError,'kernel unavailable'):
            native.wait_for_group_memory(lambda:(_ for _ in ()).throw(OSError('kernel unavailable')),
                self.samples.append,clock=lambda:self.now,sleep=self.sleep)
        self.assertEqual(self.samples,[])
    def test_invalid_kernel_quantity_cannot_admit_a_group(self):
        for value in (True,-1,None):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'invalid_available_memory'):
                self.wait([value])


class LocalNativeGroups(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_LOCAL_GROUP_TEST_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='p6-group-quantity-',dir=base);self.root=Path(self.temp.name)
        data=self.root/'data';data.mkdir()
        self.pool=capacity.DiskCapacity.create(self.root/'registry',data,'metadata-fixture','fixture-volume',1000)
        self.ids=state.members(25)
    def tearDown(self):self.temp.cleanup()
    def mode(self,**kw):
        return reader.reader_mode(SimpleNamespace(**{'analysis_number':1,'analysis_only':False,
            'native_preexecuted':False,'native_group_pointer':None,**kw}))
    def requests(self):
        return [dict(attempt_id='unit-'+str(i)+'-01',case_id='case_'+str(i),root_commit='1'*40,amount=10,
            owner_nonce='unit-only-owner-nonce',purpose='native' if i<10 else 'analysis') for i in range(11)]
    def test_all_fifty_inputs_are_partitioned_once(self):
        groups=batch.partitions();ids=[i for _,values in groups for i in values]
        source=Path(os.environ['AXONE_LOCAL_PIPELINE_SOURCE_ROOT']).resolve(strict=True)
        manifest=json.loads((source/(reader.e.SOURCE+'manifest.json')).read_bytes())
        configs=[json.loads((source/r['workspace_path']).read_bytes()) for r in manifest['condition_records']]
        self.assertEqual(len(groups),5);self.assertEqual(len(ids),len(set(ids)));self.assertEqual(set(ids),{c['id'] for c in configs})
        for span,values in groups:
            rows=[c for c in configs if c['id'] in values]
            self.assertEqual(len(rows),10);self.assertEqual({c['span_ms'] for c in rows},{span})
            self.assertEqual({(c['method'],c['plasticity_enabled']) for c in rows},
                {('managed',True),('physical_teacher',True),('physical_teacher',False),
                 ('receiver_activity',True),('receiver_activity',False)})
    def test_partition_order_is_the_declared_duration_order(self):self.assertEqual([s for s,_ in batch.partitions()],[25,50,100,200,480])
    def test_one_duration_contains_two_states_and_every_method(self):
        self.assertEqual(self.ids,[f'span25_{s}_{m}' for s in ('uniform','hetero') for m in state.METHODS])
    def test_mixed_durations_cannot_share_a_primary_group(self):
        self.ids[-1]=state.members(50)[-1]
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):native.group_identity('1'*40,self.ids)
    def test_duplicate_condition_cannot_fill_a_slot(self):
        self.ids[-1]=self.ids[0]
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):native.group_identity('1'*40,self.ids)
    def test_nine_conditions_cannot_be_substituted_for_ten(self):
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):native.group_identity('1'*40,self.ids[:-1])
    def test_unrecognized_method_cannot_enter_group(self):
        self.ids[-1]='span25_hetero_unrecognized'
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):native.group_identity('1'*40,self.ids)
    def test_boolean_duration_is_not_a_known_duration(self):
        with self.assertRaisesRegex(RuntimeError,'known_duration'):state.members(True)
    def test_distinct_durations_have_distinct_group_identifiers(self):
        values=[native.group_identity('1'*40,state.members(s)) for s in reader.e.SPANS]
        self.assertEqual(len(set(values)),5)
    def test_metadata_limit_reserves_the_stop_margin(self):
        self.assertIsNone(native.metadata_guard(native.META-reader.MARGIN-1,100,100))
        self.assertEqual(native.metadata_guard(native.META-reader.MARGIN,100,100),'local_native_group_metadata_threshold')
    def test_free_disk_shortage_stops_metadata_owner(self):
        self.assertEqual(native.metadata_guard(0,99,100),'local_native_group_free_disk_threshold')
    def test_closed_group_first_reader_does_not_require_new_native(self):self.assertTrue(self.mode(native_preexecuted=True,native_group_pointer=Path('unit-only-pointer')))
    def test_first_group_reader_requires_a_group_pointer(self):
        with self.assertRaisesRegex(RuntimeError,'first_group_reader'):self.mode(native_preexecuted=True)
    def test_reanalysis_does_not_reenter_primary_group_mode(self):
        with self.assertRaisesRegex(RuntimeError,'first_group_reader'):
            self.mode(analysis_only=True,analysis_number=2,native_preexecuted=True,native_group_pointer=Path('unit-only-pointer'))
    def test_unused_group_pointer_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'unused_group_pointer'):self.mode(native_group_pointer=Path('unit-only-pointer'))
    def test_boolean_like_group_flag_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'first_group_reader'):self.mode(native_preexecuted=1,native_group_pointer=Path('unit-only-pointer'))
    def test_group_ticket_requires_preallocated_capacity(self):
        with self.assertRaisesRegex(RuntimeError,'preallocated_capacity'):dispatch.group_mode(Path('unit-ticket'),None)
    def test_preallocated_capacity_requires_group_ticket(self):
        with self.assertRaisesRegex(RuntimeError,'preallocated_capacity'):dispatch.group_mode(None,Path('unit-capacity'))
    def test_group_pair_and_legacy_dispatch_modes_remain_distinct(self):
        self.assertTrue(dispatch.group_mode(Path('unit-ticket'),Path('unit-capacity')));self.assertFalse(dispatch.group_mode(None,None))
    def test_eleven_tickets_commit_together_with_analysis_purpose(self):
        rows=self.requests();paths=self.pool.reserve_many(rows)
        with self.pool.transaction() as db:self.assertEqual(self.pool.quantities(db)['reserved_bytes'],110)
        last=rows[-1];path=paths[last['attempt_id']]
        admitted=self.pool.admit(path,case_id=last['case_id'],root_commit=last['root_commit'],storage_id='metadata-fixture',minimum_bytes=10,purpose='analysis')
        self.assertEqual(admitted['ticket']['purpose'],'analysis')
        with self.assertRaisesRegex(ValueError,'ticket_mismatch'):
            self.pool.admit(path,case_id=last['case_id'],root_commit=last['root_commit'],storage_id='metadata-fixture',minimum_bytes=10)
    def test_failed_eleventh_ticket_retains_no_admissible_native_reservations(self):
        persist=capacity._persist_ticket;calls=0
        def fail_metadata(path,value):
            nonlocal calls
            calls+=1
            if calls==11:raise OSError('injected metadata write failure')
            persist(path,value)
        with patch.object(capacity,'_persist_ticket',side_effect=fail_metadata):
            with self.assertRaisesRegex(OSError,'injected'):self.pool.reserve_many(self.requests())
        with self.pool.transaction() as db:self.assertEqual(self.pool.quantities(db)['reserved_bytes'],0)
        files=list((self.root/'data/Reservations/MainDisk').glob('*.json'));self.assertEqual(len(files),10)
        value=json.loads(files[0].read_bytes())
        with self.assertRaisesRegex(ValueError,'not_active'):
            self.pool.admit(files[0],case_id=value['case_id'],root_commit=value['root_commit'],storage_id='metadata-fixture',minimum_bytes=10)
    def test_native_ticket_cannot_be_relabelled_as_metadata(self):
        path=self.pool.reserve('unit-native-01','case','1'*40,10,'unit-only-owner-nonce')
        with self.assertRaisesRegex(ValueError,'ticket_mismatch'):
            self.pool.admit(path,case_id='case',root_commit='1'*40,storage_id='metadata-fixture',minimum_bytes=10,purpose='analysis')
    def test_incomplete_group_is_never_an_actual_native_proof(self):
        with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory({'kind':state.KIND,'schema_version':1,'analysis_complete':False})
    def test_training_group_does_not_attest_local_evaluation(self):
        with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory({'kind':'axone_main_native_group_execution'})


if __name__=='__main__':unittest.main()
