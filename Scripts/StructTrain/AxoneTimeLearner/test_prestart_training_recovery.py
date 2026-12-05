"""Actual sealed no-start predecessors and immutable successor guard checks."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parent))
import prestart_training_recovery as r


class PrestartTrainingRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.plan=Path(os.environ['AXONE_PRESTART_RECOVERY_TEST_PLAN']).resolve(strict=True)
        cls.commit=os.environ['AXONE_PRESTART_RECOVERY_TEST_BIN_COMMIT']
        cls.data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');cls.source=Path(r'C:\Projects\nmsdk-axone-sdks\11b4de07')
        cls.index=r.read(cls.source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P4/main-axone-training-index.json')
        sys.path.insert(0,str(cls.source))
        spec=importlib.util.spec_from_file_location('prestart_actual_test_seal',Path(__file__).parent/'Seal-Server15Attempt.py')
        cls.seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.seal)
        cls.selected=next(iter(r.IDS));cls.config,cls.condition=cls.documents(cls.selected)
        cls.admission=r.verify(cls.plan,cls.commit,data=cls.data,source=cls.source,config=cls.config,condition=cls.condition,seal=cls.seal)
        original=cls.data/'NativeChecks'/r.IDS[cls.selected]
        cls.original_result=r.read(original/'result.json')
        cls.original_pointer=r.read(cls.data/'Seals'/r.IDS[cls.selected]/'pointer.archive.json')

    @classmethod
    def documents(cls,selected):
        config=r.read(cls.source/cls.index['configurations'][selected]['workspace_path'])
        return config,r.read(cls.source/config['source_condition_record']['workspace_path'])

    def reject_status(self,*,result=None,status=None,has_native=False):
        with self.assertRaisesRegex(RuntimeError,'original_cpp_must_have_never_started'):
            r.original_status(result or self.original_result,status or self.original_pointer['status'],has_native_directory=has_native)

    def test_all_ten_actual_predecessors_admit_only_their_first_successor(self):
        for selected,attempt in r.IDS.items():
            with self.subTest(case=selected):
                config,condition=self.documents(selected)
                proof=r.verify(self.plan,self.commit,data=self.data,source=self.source,config=config,condition=condition,seal=self.seal)
                self.assertEqual(proof['original_attempt_id'],attempt)
                self.assertEqual(proof['successor_attempt_id'],attempt[:-2]+'02')
                self.assertFalse(proof['original_cpp_started']);self.assertFalse(proof['primary_claim_released'])
                self.assertFalse(proof['further_successor_authorized']);self.assertFalse(proof['previous_training_repeated'])

    def test_any_created_native_directory_is_refused_even_after_a_python_error(self):
        self.reject_status(has_native=True)

    def test_successful_or_completed_native_cannot_be_repeated(self):
        for key in ('complete','native_checks_passed'):
            value=deepcopy(self.original_result);value[key]=True;self.reject_status(result=value)

    def test_unknown_capture_or_other_failure_is_refused(self):
        value=deepcopy(self.original_result);value['error']='capture-ready PermissionError after Train';self.reject_status(result=value)

    def test_changed_failure_stack_is_refused(self):
        value=deepcopy(self.original_result);value['traceback']='different stage';self.reject_status(result=value)

    def test_closed_started_job_does_not_count_as_not_started(self):
        value=deepcopy(self.original_pointer['status']);value['process_closure']='bound_windows_job_closed';self.reject_status(status=value)

    def test_another_compiled_root_is_refused(self):
        value=deepcopy(self.original_result);value['source_commit']='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77';self.reject_status(result=value)

    def test_third_attempt_or_another_case_has_no_successor(self):
        for attempt in (self.admission['successor_attempt_id'],'am-11b4de07-159-01'):
            with self.assertRaisesRegex(RuntimeError,'finite_scope'):r.successor(attempt)

    def test_original_attempt_derivation_cannot_change(self):
        args=SimpleNamespace(prestart_recovery_plan=self.plan,prestart_recovery_bin_commit=self.commit)
        with self.assertRaisesRegex(RuntimeError,'derivation_changed'):
            r.select_attempt(args,data=self.data,source=self.source,config=self.config,condition=self.condition,
                seal=self.seal,normal_attempt='am-11b4de07-000-01')

    def test_missing_one_recovery_argument_is_refused(self):
        for plan,commit in ((self.plan,None),(None,self.commit)):
            args=SimpleNamespace(prestart_recovery_plan=plan,prestart_recovery_bin_commit=commit)
            with self.assertRaisesRegex(RuntimeError,'paired_arguments'):
                r.select_attempt(args,data=self.data,source=self.source,config=self.config,condition=self.condition,
                    seal=self.seal,normal_attempt=r.IDS[self.selected])

    def test_ordinary_first_attempt_is_unchanged(self):
        attempt,proof=r.select_attempt(SimpleNamespace(),data=self.data,source=self.source,config=self.config,
            condition=self.condition,seal=self.seal,normal_attempt='am-11b4de07-159-01')
        self.assertEqual(attempt,'am-11b4de07-159-01');self.assertIsNone(proof)

    def test_successor_guard_is_permanent_and_does_not_modify_the_original_claim(self):
        # A separate metadata-only test registry, never the production guard.
        fixture=self.plan.parent/'guard-test-workspace';self.assertFalse(fixture.exists());fixture.mkdir()
        original=Path(self.admission['original_primary_claim']['path']);before=original.read_bytes()
        with patch.object(r,'CTL',fixture):
            successor=r.acquire_successor(self.admission);saved=successor.read_bytes()
            self.assertEqual(json.loads(saved),self.admission)
            with self.assertRaisesRegex(RuntimeError,'already_claimed_no_retry'):r.acquire_successor(self.admission)
            self.assertEqual(successor.read_bytes(),saved)
        self.assertEqual(original.read_bytes(),before)


if __name__=='__main__':unittest.main()
