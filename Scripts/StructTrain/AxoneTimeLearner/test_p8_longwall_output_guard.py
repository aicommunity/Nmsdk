"""Actual owned-directory output-guard checks; no Native/model execution."""
import copy
import json
import os
from pathlib import Path
import unittest

import p8_longwall_output_guard as guard

GIB=1024**3


class LongWallOutputGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context=json.loads(Path(os.environ['AXONE_P8_GUARD524_CONTEXT']).read_bytes())
        cls.manifest=json.loads(Path(cls.context['runtime_manifest']).read_bytes())
        cls.base=Path(cls.context['fixtures']);cls.base.mkdir(exist_ok=False)

    def directory(self,suffix):
        path=self.base/(self._testMethodName+'-'+suffix);path.mkdir(exist_ok=False);return path

    def limits(self,wall=159600):
        return dict(maximum_wall_seconds=wall,maximum_memory_bytes=2*GIB,maximum_primary_bytes=128*1024,
            maximum_log_bytes=32*1024,minimum_free_bytes=64*GIB,guard_poll_seconds=.05)

    def make(self,name,limits=None,manifest=None):
        root=self.directory(name)
        return root,guard.LongWallOutputGuard(root,root/'resource-cancel.json',limits or self.limits(),manifest or self.manifest)

    def test_all_declared_long_budgets_are_preserved(self):
        for wall in (108000,159600,187200,604800):
            root,value=self.make(str(wall),self.limits(wall));value.preflight()
            value(dict(pid=os.getpid(),wall_seconds=1.));report=value.report()
            self.assertEqual(report['limits']['maximum_wall_seconds'],wall)
            self.assertEqual(report['wall_ownership']['actual_Native_wall_seconds'],wall)
            self.assertEqual(report['wall_ownership']['legacy_constructor_wall_projection'],86400)
            self.assertFalse(report['stop_requested']);self.assertFalse((root/'resource-cancel.json').exists())

    def test_previous_runtime_is_rejected(self):
        manifest=copy.deepcopy(self.manifest);manifest['runtime_fingerprint']='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610'
        with self.assertRaises(ValueError):self.make('previous',manifest=manifest)

    def test_missing_explicit_long_wall_policy_is_rejected(self):
        manifest=copy.deepcopy(self.manifest);manifest['build_flags']['windows_wall_budget_policy']='default_24h'
        with self.assertRaises(ValueError):self.make('missing-policy',manifest=manifest)

    def test_nonfinite_boolean_and_unbounded_wall_are_rejected(self):
        for n,wall in enumerate((True,0,-1,float('inf'),float('nan'),604801)):
            with self.assertRaises(ValueError):self.make(str(n),self.limits(wall))

    def test_actual_primary_overshoot_requests_only_owned_cancellation(self):
        root,value=self.make('primary');value.preflight();(root/'own-fixture.bin').write_bytes(b'x'*(129*1024))
        value(dict(pid=os.getpid(),wall_seconds=1.));report=value.report()
        self.assertTrue(report['stop_requested']);self.assertEqual(report['first_stop']['reason'],'primary_output_stop_threshold')
        self.assertEqual(json.loads((root/'resource-cancel.json').read_bytes())['pid'],os.getpid())
        self.assertEqual(report['limits']['maximum_wall_seconds'],159600)
        self.assertFalse(report['process_termination_performed_by_this_guard'])

    def test_actual_log_overshoot_is_preserved(self):
        root,value=self.make('log');value.preflight();logs=root/'native-gate/process';logs.mkdir(parents=True)
        (logs/'stdout.log').write_bytes(b'x'*(33*1024));value(dict(pid=os.getpid(),wall_seconds=1.))
        self.assertEqual(value.report()['first_stop']['reason'],'log_output_stop_threshold')

    def test_all_nonwall_validation_remains_original(self):
        changes=(('maximum_memory_bytes',1),('maximum_primary_bytes',True),('maximum_log_bytes',2*GIB),
            ('minimum_free_bytes',1),('guard_poll_seconds',float('nan')))
        for n,(name,value) in enumerate(changes):
            limits=self.limits();limits[name]=value
            with self.assertRaises(ValueError):self.make(str(n),limits)

    def test_sampling_paths_and_cancellation_methods_are_inherited(self):
        for name in ('__call__','_snapshot','_identity','preflight','_stop'):
            self.assertIs(getattr(guard.LongWallOutputGuard,name),getattr(guard.OutputBudgetGuard,name))


if __name__=='__main__':unittest.main()
