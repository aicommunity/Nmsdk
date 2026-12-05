"""Read actual build evidence; mutated metadata never grants runtime admission."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import unittest


class CompiledAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        path=Path(__file__).with_name('Run-Server15CompiledP6Admission.py')
        spec=importlib.util.spec_from_file_location('compiled_admission_checks',path)
        cls.p=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.p)
        ctl=cls.p.CTL;build=cls.p.DATA/'Builds/build-3b311fbe-01'
        cls.actual=[cls.p.read(path)for path in [ctl/'p6-retained-build-3b311fbe-01/state.json',
            ctl/'p6-prepared-build-196-01/controller/result.json',ctl/'p6-prepared-build-196-01/owned-worker.json',
            build/'build-result.json',build/'build-attempt.json']]

    def check(self,rows):return self.p.build_metadata(*rows)

    def test_actual_successful_build_and_failed_helper_wait_are_separate(self):
        self.assertIsNone(self.check(self.actual))
        self.assertFalse(self.actual[1]['complete']);self.assertEqual(self.actual[2]['returncode'],1)

    def test_partial_or_failed_compilation_is_refused(self):
        for field in ('configure_exit','build_exit','deployment_exit'):
            rows=deepcopy(self.actual);rows[3][field]=1
            with self.assertRaisesRegex(RuntimeError,'all_real_build_commands'):self.check(rows)

    def test_missing_or_failed_preflight_is_refused(self):
        rows=deepcopy(self.actual);rows[3]['preflight_exits'].pop()
        with self.assertRaises(RuntimeError):self.check(rows)
        rows=deepcopy(self.actual);rows[3]['preflight_exits'][0]['exit_code']=1
        with self.assertRaises(RuntimeError):self.check(rows)

    def test_other_supervisor_failure_cannot_use_this_readback(self):
        for edit in ({'error':'another failure'},{'build_returncode':1},{'producer_root':'f'*40},{'complete':True}):
            rows=deepcopy(self.actual);rows[1].update(edit)
            with self.assertRaisesRegex(RuntimeError,'finite_post_compile'):self.check(rows)

    def test_live_or_forced_original_owner_is_refused(self):
        for edit in ({'all_processes_closed':False},{'descendants_terminated':True},{'job_name':'another job'}):
            rows=deepcopy(self.actual);rows[2].update(edit)
            with self.assertRaisesRegex(RuntimeError,'closed_original_owner'):self.check(rows)

    def test_wrong_compiler_source_or_scientific_execution_is_refused(self):
        for edit in ({'root_commit':'f'*40},{'vc_tools_version':'14.44'},{'scientific_execution':True}):
            rows=deepcopy(self.actual);rows[4].update(edit)
            with self.assertRaisesRegex(RuntimeError,'exact_build_profile'):self.check(rows)

    def test_prepare_only_or_unfinished_stage_is_refused(self):
        for edit in ({'stage':'Prepare'},{'finished':False},{'full_sdk_compiled':False}):
            rows=deepcopy(self.actual);rows[0].update(edit)
            with self.assertRaisesRegex(RuntimeError,'completed_build_output'):self.check(rows)

    def test_boolean_exit_code_cannot_impersonate_success(self):
        rows=deepcopy(self.actual);rows[3]['build_exit']=False
        with self.assertRaises(RuntimeError):self.check(rows)


if __name__=='__main__':unittest.main()
