"""Validate the actual bound worker/request before the unrun geometry Train."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import unittest


class ActualNsLengthWorkerDeclarations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        name=os.environ.get('TIMELEARNER_NS_LENGTH_REQUEST')
        if not name:raise unittest.SkipTest('requires the real bound worker/request')
        cls.path=Path(name);cls.raw=cls.path.read_bytes();cls.request=json.loads(cls.raw)
        spec=importlib.util.spec_from_file_location('bound_ns_length_worker',cls.path.parent/'worker.py')
        cls.worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.worker)

    def test_exact_request_preserves_inputs_and_selects_only_unrun_geometry(self):
        q=deepcopy(self.request)
        self.assertIs(self.worker.validate_request(q),q)
        self.assertEqual(q,self.request);self.assertEqual(self.path.read_bytes(),self.raw)
        self.assertEqual(q['roles'],['geometry8'])
        self.assertEqual(q['controller_memory_bytes']+q['native_memory_bytes'],18*1024**3)

    def test_baseline_retry_unknown_roles_and_unbounded_resources_are_refused(self):
        for key,value in [('roles',['baseline']),('roles',['baseline','geometry8']),
                          ('roles',['geometry8','geometry8']),('roles',[]),
                          ('controller_memory_bytes',True),('native_memory_bytes',0),
                          ('native_wall_seconds',64801),('maximum_campaign_seconds',1)]:
            q=deepcopy(self.request);q[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                self.worker.validate_request(q)

    def test_changed_predecessor_and_legacy_factor_smuggling_are_refused(self):
        q=deepcopy(self.request);q['predecessor_failure']['path']+='.other'
        with self.assertRaises(ValueError):self.worker.validate_request(q)
        q=deepcopy(self.request);q['schema_version']=1
        with self.assertRaises(ValueError):self.worker.validate_request(q)
        for key in ['roles','controller_memory_bytes','native_memory_bytes','predecessor_process_result']:
            q=deepcopy(self.request);q.pop(key)
            with self.subTest(missing=key),self.assertRaises(ValueError):self.worker.validate_request(q)

    def test_only_closed_timed_out_baseline_permits_the_new_role(self):
        f=dict(completed_cases=[],no_automatic_retry=True)
        r=dict(execution='timeout',reason='wall_budget_exhausted',all_processes_closed=True)
        p=dict(phase='native-cold-train',role='baseline',completed_cases=0)
        check=self.worker.failed_baseline_allows_unrun_geometry
        self.assertTrue(check(f,r,p))
        for which,key,value in [(0,'completed_cases',[{'role':'geometry8'}]),
                                (0,'no_automatic_retry',False),(1,'all_processes_closed',False),
                                (1,'execution','completed'),(1,'reason','unknown'),
                                (2,'role','geometry8'),(2,'completed_cases',False)]:
            values=deepcopy([f,r,p]);values[which][key]=value
            with self.subTest(key=key,value=value):self.assertFalse(check(*values))

    def test_legacy_request_keeps_the_original_four_source_contract(self):
        q=deepcopy(self.request);q['schema_version']=1;q['native_wall_seconds']=33000
        for key in ['roles','controller_memory_bytes','native_memory_bytes','predecessor_failure','predecessor_process_result']:
            q.pop(key)
        q['control_sources'].pop('test_ns_length_worker.py')
        self.assertIs(self.worker.validate_request(q),q)


if __name__=='__main__':unittest.main()
