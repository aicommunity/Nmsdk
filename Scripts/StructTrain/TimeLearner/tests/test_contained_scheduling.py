import copy
import unittest
from unittest.mock import patch
from ..contained_scheduling import validate,properties
from ..native_process_policy import validate_policy,execute_native


class ContainedSchedulingTest(unittest.TestCase):
    def policy(self):
        return dict(kind='timelearner_native_process_policy',schema_version=3,backend='bound_cgroup',
            memory_bytes=1024**3,tasks=64,cooperative_capture=True,scheduling=dict(cpu_affinity=[10],nice=10))

    def test_explicit_scheduling_policy_is_an_independent_typed_copy(self):
        original=self.policy();checked=validate_policy(original)
        checked['scheduling']['cpu_affinity'].append(11)
        self.assertEqual(original['scheduling']['cpu_affinity'],[10])
        self.assertEqual(validate(dict(cpu_affinity=[2,10],nice=19)),dict(cpu_affinity=[2,10],nice=19))

    def test_malformed_or_privilege_raising_scheduling_is_rejected(self):
        for value in (dict(cpu_affinity=[],nice=10),dict(cpu_affinity=[True],nice=10),
            dict(cpu_affinity=[10,10],nice=10),dict(cpu_affinity=[10,2],nice=10),
            dict(cpu_affinity=[-1],nice=10),dict(cpu_affinity=[10],nice=-1),
            dict(cpu_affinity=[10],nice=20),dict(cpu_affinity=[10],nice=True),
            dict(cpu_affinity=[10],nice=10,extra=True)):
            with self.subTest(value=value),self.assertRaises(ValueError):
                validate_policy(dict(self.policy(),scheduling=value))

    def test_legacy_dispatch_has_no_implicit_scheduler_and_new_dispatch_forwards_it(self):
        legacy=self.policy();legacy['schema_version']=1;legacy.pop('scheduling')
        for policy in (legacy,self.policy()):
            with self.subTest(version=policy['schema_version']),patch('Scripts.StructTrain.TimeLearner.contained_runner.execute',return_value={'sentinel':True}) as execute:
                result=execute_native({},['native-argument'],'cwd','output',30,policy)
                self.assertEqual(result,{'sentinel':True})
                self.assertEqual('scheduling' in execute.call_args.kwargs,policy['schema_version']==3)
                if policy['schema_version']==3:self.assertEqual(execute.call_args.kwargs['scheduling'],policy['scheduling'])

    def test_unit_properties_bound_aggregate_CPU_and_do_not_use_a_shell(self):
        self.assertEqual(properties(dict(cpu_affinity=[10],nice=10)),
            ['--property=CPUAffinity=10','--property=Nice=10','--property=CPUQuota=100%'])
        self.assertIn('--property=CPUQuota=200%',properties(dict(cpu_affinity=[2,10],nice=19)))
