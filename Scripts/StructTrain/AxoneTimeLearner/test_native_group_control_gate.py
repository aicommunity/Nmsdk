"""Actual SQLite quota admission with fake control metadata; no native launch."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record
from Scripts.StructTrain.AxoneTimeLearner.native_group_control_gate import admit_control
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import write

GIB=1024**3
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


class NativeControlGate(unittest.TestCase):
    def setUp(self):
        name='case-'+hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12]
        self.data=Path(os.environ['AXONE_NATIVE_CONTROL_DATA_TEST_ROOT']).resolve(strict=True)/name
        self.data.mkdir(); write(self.data/'archive.root.json',{'kind':'explicit_unit_fixture','archive_id':ARCHIVE})
        directory=Path(os.environ['AXONE_NATIVE_CONTROL_CAPACITY_TEST_ROOT']).resolve(strict=True)/name
        self.pool=DiskCapacity.create(directory,self.data,ARCHIVE,'CC129017',16*GIB)
        self.limits=dict(maximum_wall_seconds=3600,maximum_memory_bytes=4*GIB,maximum_primary_bytes=2*GIB,
                         maximum_log_bytes=64*1024**2,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
        self.recipe=dict(kind='axone_local_m4_observer_control_contract',protocol_id='P5-local-m4-observer-control-v3',
            execution_limits=self.limits,capacity_case_id='native_group_m4_control',archive_id=ARCHIVE,data_root=str(self.data),
            capacity_policy={'registry_directory':str(directory),'capability_record':record(directory/'capability.json')},
            external_data_inputs=[{'name':'archive_marker','path':str(self.data/'archive.root.json'),**record(self.data/'archive.root.json')},
                {'name':'group_control_capacity_policy','path':str(directory/'capability.json'),**record(directory/'capability.json')}])
        self.ticket=self.pool.reserve('unit-native-control','native_group_m4_control','0'*40,3*GIB,str(uuid.uuid4()))
        self.args=SimpleNamespace(wall_seconds=3600,memory_bytes=4*GIB,study_capacity_reservation=self.ticket,
                                  expected_root_commit='0'*40,archive_id=ARCHIVE)

    def check(self,recipe=None,args=None):
        return admit_control(recipe or self.recipe,args or self.args,self.data,{'volume_serial':'CC129017'})

    def test_exact_active_quantity_is_admitted_without_a_process(self):
        result=self.check()
        self.assertEqual(result['capacity_admission']['ticket']['reserved_bytes'],3*GIB)
        self.assertEqual(len(result['external_data_inputs']),3)
        self.assertEqual(result['limits'],self.limits)

    def test_missing_ticket_is_refused(self):
        self.args.study_capacity_reservation=None
        with self.assertRaisesRegex(ValueError,'quantity_reservation_required'): self.check()

    def test_other_source_commit_cannot_borrow_the_ticket(self):
        self.args.expected_root_commit='1'*40
        with self.assertRaisesRegex(ValueError,'ticket_mismatch'): self.check()

    def test_changed_limits_are_refused(self):
        self.args.wall_seconds=3599
        with self.assertRaisesRegex(ValueError,'process_limits'): self.check()

    def test_changed_capability_record_is_refused(self):
        recipe=deepcopy(self.recipe); recipe['capacity_policy']['capability_record']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'capacity_policy'): self.check(recipe=recipe)

    def test_undeclared_external_input_is_refused(self):
        path=self.data/'other.json'; write(path,{'fixture':'undeclared'})
        recipe=deepcopy(self.recipe); recipe['external_data_inputs'].append({'name':'other','path':str(path),**record(path)})
        with self.assertRaisesRegex(ValueError,'external_inputs'): self.check(recipe=recipe)


if __name__=='__main__': unittest.main()
