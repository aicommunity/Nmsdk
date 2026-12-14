"""Request/plan boundaries only; no Native, primary claim, or capacity ticket."""
from copy import deepcopy
from pathlib import Path
import unittest
import frozen_m4_control_execution as e


class FrozenControlExecution(unittest.TestCase):
    def setUp(self):
        self.prepared=e.read(e.PREPARED);self.root='a'*40
        self.ctx=dict(root=self.root,qualification=dict(path='fixture-only-qualification',bytes=100,sha256='b'*64),
            plan_record=dict(path=str(e.REVIEW/'plan.json'),bytes=200,sha256='c'*64))
        self.owner=e.C/'fixture-only-not-created/result.json'
    def value(self,case='serial_0'):
        ref=dict(path=str(e.D/'Reservations/MainDisk'/('ngc-2d04abb4-'+e.labels(case)+'-01.json')),bytes=300,sha256='d'*64)
        return e.request_value(case,ref,self.ctx,self.owner,'e'*40)
    def test_explicit_plan_changes_only_execution_metadata(self):
        old=deepcopy(self.prepared);value=e.plan(self.prepared,self.root)
        self.assertIs(value['runtime_execution_allowed'],True)
        changed={'runtime_execution_allowed','schema_version'}
        self.assertEqual({k:v for k,v in old.items() if k not in changed},{k:value[k] for k in old if k not in changed})
        self.assertEqual(self.prepared,old);self.assertEqual(value['dispatcher_producer_root'],self.root)
    def test_changed_frequency_or_window_cannot_activate(self):
        for key,val in (('frequency_hz',2000),('end_tick',3000),('windows_per_case',8)):
            with self.subTest(key=key):
                value=deepcopy(self.prepared);value[key]=val
                with self.assertRaises(ValueError):e.plan(value,self.root)
    def test_changed_original_resource_profile_cannot_activate(self):
        for key in ('worker_tree_memory_bytes','group_memory_capacity_bytes','coordinator_memory_bytes','worker_maximum_wall_seconds'):
            with self.subTest(key=key):
                value=deepcopy(self.prepared);value[key]//=2
                with self.assertRaises(ValueError):e.plan(value,self.root)
    def test_already_executable_input_is_not_a_source_preparation(self):
        self.prepared['runtime_execution_allowed']=True
        with self.assertRaises(ValueError):e.plan(self.prepared,self.root)
    def test_unpinned_producer_and_missing_case_are_rejected(self):
        with self.assertRaises(ValueError):e.plan(self.prepared,'develop')
        self.prepared['case_ids'].pop()
        with self.assertRaises(ValueError):e.plan(self.prepared,self.root)
    def test_all_eleven_requests_have_unique_fixed_attempts_and_runtimes(self):
        values=[self.value(case) for case in e.NAMES]
        for value in values:e.request_valid(value,self.ctx)
        self.assertEqual(len({v['attempt_id'] for v in values}),11);self.assertEqual(len({v['runtime'] for v in values}),11)
    def test_wrong_compiled_source_or_test_is_rejected(self):
        for key,val in (('source_root','other-sdk'),('root_commit','0'*40),('selected_test_id','P4Main/Train')):
            with self.subTest(key=key):
                value=self.value();value[key]=val
                with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_unknown_case_cannot_request_a_native_attempt(self):
        with self.assertRaises(ValueError):self.value('parallel_10')
        value=self.value();value['case_id']='scientific_case'
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_another_ticket_path_cannot_authorize_the_slot(self):
        value=self.value();value['capacity_ticket']['path']=str(e.C/'unknown.json')
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_stale_qualification_or_plan_is_rejected(self):
        for key in ('source_qualification','execution_plan'):
            with self.subTest(key=key):
                value=self.value();value[key]['sha256']='0'*64
                with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_extra_json_authorization_field_is_rejected(self):
        value=self.value();value['skip_boundary']=True
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_sequence_owner_outside_the_own_control_root_is_rejected(self):
        value=self.value();value['sequence_owner']=str(e.D/'result.json')
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_serial_command_uses_the_explicit_external_protocol(self):
        value=self.value();command=e.gate_command(value,None,'python.exe')
        self.assertEqual(command[command.index('--protocol')+1],str(e.g.PROTOCOL))
        self.assertEqual(command[command.index('--expected-root-commit')+1],e.ROOT)
        self.assertNotIn('--native-group-ticket',command)
        self.assertNotIn('protocol_workspace_path',value)
    def test_parallel_slot_requires_its_group_ticket(self):
        value=self.value('parallel_0')
        with self.assertRaises(ValueError):e.gate_command(value,None,'python.exe')
        command=e.gate_command(value,Path('ticket.json'),'python.exe')
        self.assertEqual(command[-2:],['--native-group-ticket','ticket.json'])
    def test_serial_reference_cannot_borrow_a_parallel_ticket(self):
        with self.assertRaises(ValueError):e.gate_command(self.value(),Path('ticket.json'),'python.exe')
    def test_another_dispatcher_producer_is_rejected(self):
        value=self.value();value['producer_root_commit']='0'*40
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_unpinned_sequence_and_malformed_ticket_digest_are_rejected(self):
        value=self.value();value['expected_sequence_root']='develop'
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
        value=self.value();value['capacity_ticket']['sha256']='bad'
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)
    def test_boolean_quantity_is_not_a_capacity_record(self):
        value=self.value();value['capacity_ticket']['bytes']=True
        with self.assertRaises(ValueError):e.request_valid(value,self.ctx)


if __name__=='__main__':unittest.main()
