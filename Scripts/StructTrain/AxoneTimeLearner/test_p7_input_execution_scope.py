"""Scoped461 integration; old8/45911 cases are retained, never replayed."""
import importlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import p7_input_control_operations as operations
import p7_input_execution_adapter as adapter

ACTUAL_LIBRARY=None
ACTUAL_BINDING=None
ACTUAL_ARTIFACT_BEFORE=None
OUTPUT_ROOT=None
LEGACY=operations.D/'NativeChecks/alme-41f4f1c4-049-01'


class ExactScope(unittest.TestCase):
    def setUp(self):
        if ACTUAL_LIBRARY is None or ACTUAL_BINDING is None or ACTUAL_ARTIFACT_BEFORE is None:
            raise RuntimeError('actual_server15_source_context_required')
        self.capacity,_=operations.capacity_binding(ACTUAL_LIBRARY)
        self.raw=(operations.VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes()
        self.original=importlib.import_module(self.capacity.BASE_MODULE)

    def test_exact_eleven_paths_and_real_legacy_parent_use_original32(self):
        before=ACTUAL_ARTIFACT_BEFORE;root=before['context']['execution_root'];condition=before['controlled_condition_id']
        family=adapter.family(root,condition)
        scope=operations.exact_gate_scope(dict(control_family=family,execution_root=root,controlled_condition_id=condition))
        self.assertTrue(all(scope(operations.D/'NativeChecks'/(family+'-'+suffix+'-01'))
                            for suffix in ('s0',*('p'+str(i) for i in range(10)))))
        for gate in (LEGACY,operations.D/'NativeChecks'/(family+'-p10-01'),operations.D/'Experiments'/(family+'-s0-01')):
            self.assertFalse(scope(gate))
        def unexpected(gate):raise AssertionError('new_receipt_required_for_legacy')
        with patch.object(self.original,'verify_gate',wraps=self.original.verify_gate) as original_check:
            with adapter.installed_bundle(self.capacity,self.raw,verify_receipt=unexpected,profile_scope=scope) as current:
                result=current.verify_gate(LEGACY)
                self.assertEqual(self.original.MAXIMUM_MEMBERS,32)
                original_check.assert_called_once_with(LEGACY)
                self.assertFalse(result['native_execution_attested'])

    def test_selected_profile_scope_never_falls_back_when_receipt_is_missing(self):
        # Use the same real unchanged old package to exercise the other
        # dispatch branch. It has no new receipt: this must remain a refusal,
        # not a reason to fall back to the legacy validator.
        calls=[]
        def missing(gate):
            calls.append(gate);operations.read(gate/'input-capacity-profile.json')
        with patch.object(self.original,'verify_gate',side_effect=AssertionError('forbidden_legacy_fallback')):
            with adapter.installed_bundle(self.capacity,self.raw,verify_receipt=missing,profile_scope=lambda gate:True) as current:
                with self.assertRaisesRegex(ValueError,'regular_bounded_file'):current.verify_gate(LEGACY)
        self.assertEqual(calls,[LEGACY])
        with self.assertRaisesRegex(ValueError,'explicit_profile_scope_required'):
            with adapter.installed_bundle(self.capacity,self.raw,verify_receipt=missing):pass

    def test_new_namespace_six_fresh_actual_entries_import_the_scoped_adapter(self):
        for role,entry in operations.ACTORS.items():
            with self.subTest(role=role):
                result=subprocess.run([sys.executable,'-I','-S','-B',str(operations.OWN/entry),'--source-role-probe'],
                    capture_output=True,timeout=120,creationflags=0x08000000)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                self.assertEqual(json.loads(result.stdout),dict(role=role,actual_entry=str(operations.OWN/entry),
                    maximum_members=64,models_executed=False,compiler_executed=False))
