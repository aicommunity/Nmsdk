"""Atomic real SQLite/metadata tests; synthetic state is never native proof."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from threading import Barrier
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_capacity as capacity
import run_main_native_group as group
import run_main_group_batch as batch
import run_main_matrix_case as reader
import main_canonical_phase as phase
from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as state


class PreclaimMemoryWait(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.now=0.;self.samples=[];self.reads=0
    def sleep(self,seconds):self.now+=seconds
    def wait(self,values,timeout=10.):
        values=iter(values)
        def read():self.reads+=1;return next(values)
        return group.wait_for_group_memory(read,self.samples.append,clock=lambda:self.now,sleep=self.sleep,timeout=timeout)
    def test_available_ram_must_cover_the_unchanged_full_group_and_reserve(self):
        self.assertEqual(group.REQUIRED_AVAILABLE_MEMORY,17*1024**3)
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
            group.wait_for_group_memory(lambda:(_ for _ in ()).throw(OSError('kernel unavailable')),
                self.samples.append,clock=lambda:self.now,sleep=self.sleep)
        self.assertEqual(self.samples,[])
    def test_invalid_kernel_quantity_cannot_admit_a_group(self):
        for value in (True,-1,None):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'invalid_available_memory'):
                self.wait([value])


class MainNativeGroup(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT']).resolve(strict=True)
        self.temp=tempfile.TemporaryDirectory(prefix='group-quantity-',dir=base)
        self.root=Path(self.temp.name).resolve(strict=True)
        self.assertTrue(self.root.is_relative_to(base))
        data=self.root/'data';data.mkdir()
        self.pool=capacity.DiskCapacity.create(self.root/'registry',data,'metadata-fixture','fixture-volume',1000)
        self.ids=batch.partitions()[0][2]

    def tearDown(self):self.temp.cleanup()

    def requests(self,prefix='unit',amount=10):
        return [dict(attempt_id=prefix+'-'+str(i)+'-01',case_id='case_'+str(i),root_commit='1'*40,
                     amount=amount,owner_nonce='unit-fixture-owner-nonce',purpose='native') for i in range(10)]

    def reserved(self):
        with self.pool.transaction() as db:return self.pool.quantities(db)['reserved_bytes']

    def mode(self,**kw):
        return reader.reader_mode(SimpleNamespace(**{'analysis_number':1,'analysis_only':False,
            'native_preexecuted':False,'native_group_pointer':None,**kw}))

    def test_all_ten_reservations_are_admissible_only_after_full_commit(self):
        requests=self.requests();paths=self.pool.reserve_many(requests)
        self.assertEqual(len(paths),10);self.assertEqual(self.reserved(),100)
        for r in requests:
            value=self.pool.admit(paths[r['attempt_id']],case_id=r['case_id'],root_commit=r['root_commit'],
                storage_id='metadata-fixture',minimum_bytes=r['amount'])
            self.assertEqual(value['ticket']['attempt_id'],r['attempt_id'])

    def test_batch_shortage_publishes_no_partial_ticket(self):
        with self.assertRaisesRegex(ValueError,'quantity_exhausted'):self.pool.reserve_many(self.requests(amount=101))
        self.assertEqual(self.reserved(),0)
        self.assertFalse(list((self.root/'data/Reservations/MainDisk').glob('*.json')))

    def test_bad_tenth_request_is_validated_before_any_file(self):
        rows=self.requests();rows[-1]['amount']=0
        with self.assertRaisesRegex(ValueError,'reservation_arguments'):self.pool.reserve_many(rows)
        self.assertEqual(self.reserved(),0);self.assertFalse((self.root/'data/Reservations').exists())

    def test_existing_tenth_attempt_blocks_the_complete_batch(self):
        rows=self.requests();r=rows[-1]
        self.pool.reserve(r['attempt_id'],r['case_id'],r['root_commit'],r['amount'],r['owner_nonce'])
        with self.assertRaisesRegex(ValueError,'already_registered'):self.pool.reserve_many(rows)
        self.assertEqual(self.reserved(),10)
        self.assertEqual(len(list((self.root/'data/Reservations/MainDisk').glob('*.json'))),1)

    def test_duplicate_attempt_cannot_hide_inside_a_batch(self):
        rows=self.requests();rows[-1]['attempt_id']=rows[0]['attempt_id']
        with self.assertRaisesRegex(ValueError,'duplicate_attempt'):self.pool.reserve_many(rows)
        self.assertEqual(self.reserved(),0)

    def test_concurrent_batches_cannot_overcommit_quantity(self):
        barrier=Barrier(2)
        def reserve(prefix):
            barrier.wait()
            try:self.pool.reserve_many(self.requests(prefix,61));return True
            except ValueError as error:
                self.assertIn('quantity_exhausted',str(error));return False
        with ThreadPoolExecutor(max_workers=2) as workers:values=list(workers.map(reserve,['batch-a','batch-b']))
        self.assertEqual(sum(values),1);self.assertEqual(self.reserved(),610)
        self.assertEqual(len(list((self.root/'data/Reservations/MainDisk').glob('*.json'))),10)

    def test_filesystem_failure_rolls_back_all_rows_and_retains_inadmissible_orphans(self):
        rows=self.requests();persist=capacity._persist_ticket;calls=0
        def fail_last(path,ticket):
            nonlocal calls
            calls+=1
            if calls==10:raise OSError('injected final ticket write failure')
            persist(path,ticket)
        with patch.object(capacity,'_persist_ticket',side_effect=fail_last):
            with self.assertRaisesRegex(OSError,'injected'):self.pool.reserve_many(rows)
        self.assertEqual(self.reserved(),0)
        files=list((self.root/'data/Reservations/MainDisk').glob('*.json'));self.assertEqual(len(files),9)
        with self.assertRaisesRegex(ValueError,'not_active'):
            self.pool.admit(files[0],case_id=json.loads(files[0].read_bytes())['case_id'],root_commit='1'*40,
                storage_id='metadata-fixture',minimum_bytes=10)
        with self.assertRaisesRegex(ValueError,'path_already_exists'):self.pool.reserve_many(rows)

    def test_mixed_source_commits_are_rejected_before_publication(self):
        rows=self.requests();rows[-1]['root_commit']='2'*40
        with self.assertRaisesRegex(ValueError,'mixed_source'):self.pool.reserve_many(rows)

    def test_boolean_quantity_is_rejected(self):
        rows=self.requests();rows[0]['amount']=True
        with self.assertRaisesRegex(ValueError,'reservation_arguments'):self.pool.reserve_many(rows)

    def test_single_reservation_api_keeps_native_ticket_format(self):
        path=self.pool.reserve('single-01','case','1'*40,10,'unit-fixture-owner-nonce')
        value=json.loads(path.read_bytes());self.assertEqual(value['schema_version'],1)
        self.assertEqual(value['purpose'],'native');self.assertEqual(self.reserved(),10)

    def test_metadata_reservation_cannot_be_admitted_as_native(self):
        rows=self.requests();rows[-1]['purpose']='analysis';paths=self.pool.reserve_many(rows)
        with self.assertRaisesRegex(ValueError,'ticket_mismatch'):
            self.pool.admit(paths[rows[-1]['attempt_id']],case_id='case_9',root_commit='1'*40,
                storage_id='metadata-fixture',minimum_bytes=10)

    def test_all_260_conditions_form_six_then_twenty_groups(self):
        groups=batch.partitions();self.assertEqual(len(groups),26)
        self.assertEqual([x[0] for x in groups],['canonical']*6+['heterogeneous']*20)
        flattened=[v for _,_,ids in groups for v in ids]
        self.assertEqual(len(flattened),len(set(flattened)));self.assertEqual(set(flattened),phase.all_ids())
        self.assertTrue(all(len(ids)==10 for _,_,ids in groups))

    def test_group_identity_requires_ten_unique_conditions(self):
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):group.group_identity('1'*40,self.ids[:9])
        with self.assertRaisesRegex(RuntimeError,'ten_unique'):group.group_identity('1'*40,[self.ids[0]]*10)

    def test_canonical_and_heterogeneous_cannot_mix_in_one_group(self):
        ids=self.ids[:9]+batch.partitions()[6][2][:1]
        with self.assertRaisesRegex(RuntimeError,'cannot_mix_phases'):group.group_identity('1'*40,ids)

    def test_group_identity_retains_declared_order_and_source(self):
        key=group.group_identity('1'*40,self.ids)
        self.assertNotEqual(key,group.group_identity('2'*40,self.ids))
        self.assertNotEqual(key,group.group_identity('1'*40,list(reversed(self.ids))))

    def test_metadata_guard_stops_before_reserved_limit(self):
        self.assertEqual(group.metadata_guard(group.META-reader.STOP_MARGIN,100*group.GIB,64*group.GIB),
            'main_native_group_metadata_threshold')

    def test_metadata_guard_stops_on_free_disk_shortage(self):
        self.assertEqual(group.metadata_guard(100,63*group.GIB,64*group.GIB),'main_native_group_free_disk_threshold')

    def test_first_group_reader_requires_closed_group_pointer(self):
        with self.assertRaisesRegex(RuntimeError,'first_group_reader_mode'):self.mode(native_preexecuted=True)
        self.assertTrue(self.mode(native_preexecuted=True,native_group_pointer=Path('fixture-pointer.json')))

    def test_first_group_reader_is_not_a_reader_retry(self):
        with self.assertRaisesRegex(RuntimeError,'first_group_reader_mode'):
            self.mode(native_preexecuted=True,native_group_pointer=Path('fixture-pointer.json'),analysis_only=True,analysis_number=2)

    def test_reader_retry_still_skips_native_without_claiming_a_first_group_read(self):
        self.assertFalse(self.mode(analysis_only=True,analysis_number=2))

    def test_legacy_native_mode_cannot_ignore_a_group_pointer(self):
        with self.assertRaisesRegex(RuntimeError,'unused_group_pointer'):self.mode(native_group_pointer=Path('fixture-pointer.json'))

    def test_nine_metadata_cases_do_not_prove_a_closed_ten_case_group(self):
        value={'kind':state.KIND,'schema_version':1,'analysis_complete':True,'native_group_complete':True,
            'all_owned_worker_jobs_closed':True,'independent_training_audit_complete':False,'classification_evaluated':False,
            'cases':{str(i):{'native_pointer':{'path':str(i)}} for i in range(9)}}
        with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory(value)

    def test_reused_pointer_cannot_fill_ten_slots(self):
        value={'kind':state.KIND,'schema_version':1,'analysis_complete':True,'native_group_complete':True,
            'all_owned_worker_jobs_closed':True,'independent_training_audit_complete':False,'classification_evaluated':False,
            'cases':{str(i):{'native_pointer':{'path':'same'}} for i in range(10)}}
        with self.assertRaisesRegex(RuntimeError,'reused_native_pointer'):state.checked_inventory(value)

    def test_boolean_closed_group_schema_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'complete_inventory'):state.checked_inventory({'kind':state.KIND,'schema_version':True})

    def test_read_dispatch_locks_are_case_scoped_and_validate_the_identity(self):
        with patch.object(reader,'CONTROL',self.root):
            a=reader.dispatch_lock('am-case-one',True);b=reader.dispatch_lock('am-case-two',True)
            self.assertNotEqual(a,b);self.assertEqual(a.parent,self.root)
            self.assertEqual(reader.dispatch_lock('am-case-one',False),self.root/'local-evaluation-admission-worker.lock')
            for attempt,mode in (('../outside',True),('am-case-one',1)):
                with self.assertRaisesRegex(RuntimeError,'dispatch_lock_identity'):reader.dispatch_lock(attempt,mode)

    def test_independent_readers_can_hold_locks_during_other_native_dispatch(self):
        with patch.object(reader,'CONTROL',self.root):
            with reader.exclusive_dispatch(reader.dispatch_lock('am-native',False)):
                with reader.exclusive_dispatch(reader.dispatch_lock('am-one',True)):
                    with reader.exclusive_dispatch(reader.dispatch_lock('am-two',True)):pass

    def test_the_same_reader_still_has_an_exclusive_windows_lock(self):
        with patch.object(reader,'CONTROL',self.root):
            path=reader.dispatch_lock('am-one',True)
            with reader.exclusive_dispatch(path):
                with self.assertRaises(OSError):
                    with reader.exclusive_dispatch(path):pass


if __name__=='__main__':unittest.main()
