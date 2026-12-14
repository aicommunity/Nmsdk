"""Recovered handoff components; synthetic closure is not real admission."""
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import robustness_compute_guard as p
from main_capacity import record
from test_p4_recovery_predecessor import fixture

SOURCE=Path(os.environ['AXONE_READER_SOURCE_ROOT'])
POLICY='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/engineering-pipeline-source-v1/compute-predecessor.json'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


class RecoveredHandoff(unittest.TestCase):
    def setUp(self):
        self.policy=json.loads((SOURCE/POLICY).read_bytes())
        self.value=fixture()

    def closed(self, value=None):
        value=value or self.value
        return p.closed_recovery_records(value['launch'],value['job'],value['owned'],value['request'],value['entry'])

    def test_01_exact_current_policy_is_only_a_request_shape(self):
        self.assertIsNone(p.contract(self.policy))
        self.assertIs(self.policy['runtime_execution_allowed'],False)

    def test_02_legacy_policy_version_is_rejected(self):
        self.policy['schema_version']=1
        with self.assertRaisesRegex(ValueError,'handoff_contract'):p.contract(self.policy)

    def test_03_original_failed_P6_is_not_the_recovered_execution(self):
        for key,value in [('control_name','lineage-evaluation-v5-matrix-control-01'),
            ('matrix_pointer_relative','Seals/local-p6-group-matrix-41f4f1c4-execution-01/pointer.archive.json')]:
            changed=deepcopy(self.policy);changed['P6'][key]=value
            with self.assertRaisesRegex(ValueError,'recovered_predecessors_only'):p.contract(changed)

    def test_04_closed_P4_07_is_not_the_new_waiter(self):
        self.policy['P4']['control_name']='main-group-matrix-control-07'
        with self.assertRaisesRegex(ValueError,'recovered_predecessors_only'):p.contract(self.policy)

    def test_05_wrong_recovery_owner_or_source(self):
        for key,value in [('owner_directory_relative','Reviews/other'),('recovery_producer_commit','0'*40)]:
            changed=deepcopy(self.policy);changed['P6'][key]=value
            with self.assertRaises(ValueError):p.contract(changed)

    def test_06_idle_snapshot_cannot_replace_the_handoff_or_lock(self):
        for key,value in [('shared_preparation_lock_required',False),
            ('P4_publication_while_engineering_is_active_allowed',True),
            ('absence_of_model_processes_alone_is_sufficient',True),('runtime_execution_allowed',True)]:
            changed=dict(self.policy,**{key:value})
            with self.assertRaisesRegex(ValueError,'handoff_contract'):p.contract(changed)

    def test_07_complete_unique_startup_inventory_required(self):
        for mode in ('missing','duplicate','path'):
            changed=deepcopy(self.policy);rows=changed['P6']['recovery_source_records']
            if mode=='missing':rows.pop()
            elif mode=='duplicate':rows[-1]=rows[0]
            else:rows[0]['path']=str(p.CONTROL/'foreign.py')
            with self.assertRaisesRegex(ValueError,'recovery_source_inventory'):p.contract(changed)

    def test_08_invalid_digests_or_boolean_sizes_are_rejected(self):
        changed=deepcopy(self.policy);changed['P6']['launch_sha256']='bad'
        with self.assertRaisesRegex(ValueError,'launch_digest'):p.contract(changed)
        changed=deepcopy(self.policy);changed['P6']['recovery_source_records'][0]['bytes']=True
        with self.assertRaisesRegex(ValueError,'recovery_source_inventory'):p.contract(changed)

    def test_09_metadata_accepts_observed_FILETIME_and_CIM_precision(self):
        self.assertIsNone(self.closed())

    def test_10_unclosed_failed_or_forcibly_terminated_jobs_are_rejected(self):
        for key,value in [('all_processes_closed',False),('execution','running'),
                          ('validity','incomplete'),('descendants_terminated',True),('child_resumed',False)]:
            changed=deepcopy(self.value);changed['job'][key]=value
            with self.assertRaisesRegex(ValueError,'closed_recovery_job'):self.closed(changed)

    def test_11_false_is_not_an_integer_zero_return_code(self):
        for value in (False,1):
            changed=deepcopy(self.value);changed['job']['returncode']=value
            with self.assertRaisesRegex(ValueError,'closed_recovery_job'):self.closed(changed)

    def test_12_kernel_creation_and_positive_lifetime_must_match(self):
        changed=deepcopy(self.value);changed['job']['process_times']['creation_filetime']='134407120157586046'
        with self.assertRaisesRegex(ValueError,'recovery_identity'):self.closed(changed)
        changed=deepcopy(self.value);changed['job']['process_times']['exit_filetime']=changed['owned']['creation_filetime']
        with self.assertRaisesRegex(ValueError,'recovery_identity'):self.closed(changed)

    def test_13_another_CIM_creation_is_rejected(self):
        self.value['launch']['process_creation_utc']='2026-12-02T19:06:55.7586050Z'
        with self.assertRaisesRegex(ValueError,'recovery_CIM_creation'):self.closed()

    def test_14_reused_PID_and_foreign_job_are_rejected(self):
        changed=deepcopy(self.value);changed['owned']['pid']+=1
        with self.assertRaisesRegex(ValueError,'recovery_identity'):self.closed(changed)
        changed=deepcopy(self.value)
        for key in ('job','owned','request'):changed[key]['job_name']='foreign'
        with self.assertRaisesRegex(ValueError,'recovery_identity'):self.closed(changed)

    def test_15_changed_entry_or_python_is_rejected(self):
        for key,value in [('sha256','0'*64),('path',str(p.CONTROL/'foreign.py'))]:
            changed=deepcopy(self.value);changed['request']['entry'][key]=value
            with self.assertRaisesRegex(ValueError,'entry_or_limits'):self.closed(changed)
        changed=deepcopy(self.value);changed['owned']['executable']='foreign.exe'
        with self.assertRaisesRegex(ValueError,'entry_or_limits'):self.closed(changed)

    def test_16_changed_limits_or_producer_arguments_are_rejected(self):
        for key in ('memory_bytes','maximum_processes','maximum_wall_seconds'):
            changed=deepcopy(self.value);changed['request'][key]-=1
            with self.assertRaisesRegex(ValueError,'entry_or_limits'):self.closed(changed)
        changed=deepcopy(self.value);changed['request']['arguments'][1]='0'*40
        with self.assertRaisesRegex(ValueError,'entry_or_limits'):self.closed(changed)

    def test_17_incomplete_matrix_stops_before_reading_any_archive(self):
        launch=dict(self.value['launch'],output=str(DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'))
        state=self.value['state']
        with patch.object(p,'read_control',return_value=(Path('unused'),launch,state)):
            with self.assertRaisesRegex(ValueError,'P6_full_matrix_not_complete'):
                p.ready(DATA,self.policy,None)

    def test_18_active_compute_stops_even_after_positive_matrix_flags(self):
        launch=dict(self.value['launch'],output=str(DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'))
        state=dict(self.value['state'],finished=True,complete=True,evaluation_matrix_complete=True)
        with patch.object(p,'read_control',return_value=(Path('unused'),launch,state)),patch.object(p,'process_inventory',
            return_value=[{'pid':17,'name':'Test_PulseLib_StorageComponents.exe','creation_utc':'now'}]):
            with self.assertRaisesRegex(ValueError,'active_model_or_build'):p.ready(DATA,self.policy,None)

    def test_19_real_file_changed_after_its_declaration_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'source.py';path.write_bytes(b'old')
            row={'path':str(path),**record(path)};path.write_bytes(b'new')
            with self.assertRaisesRegex(ValueError,'P6_recovery_source_changed'):
                p.recovery_owner(DATA,{'recovery_source_records':[row]},self.value['launch'])

    def test_20_bytes_from_another_Git_producer_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'source.py';path.write_bytes(b'current')
            row={'path':str(path),**record(path)}
            with patch.object(p.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'foreign')):
                with self.assertRaisesRegex(ValueError,'P6_recovery_unpublished_source'):
                    p.recovery_owner(DATA,{'recovery_source_records':[row]},self.value['launch'])


if __name__=='__main__':unittest.main()
