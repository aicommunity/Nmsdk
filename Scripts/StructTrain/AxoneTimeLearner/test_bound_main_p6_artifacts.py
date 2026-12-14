"""Actual build metadata with negative mutations; never runs a model/build."""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bound_main_p6_artifacts as a


class BuildArtifacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        s=a.CTL/'bound-main-p6-build-0e7b1271-01';b=a.DATA/'Builds/build-main-p6-0e7b1271-01'
        cls.actual=[a.read(p)for p in (s/'state.json',b/'build-result.json',
            a.DATA/'Reviews/bound-main-p6-build-0e7b1271-01/result.json',s/'source-before.json',s/'source-after.json',
            b/'build-attempt.json',a.CTL/'bound-main-p6-203-run-02/steps/result.json')]
        cls.actual.append(deepcopy(cls.actual[3]['source_closure']))

    def check(self,rows):return a.metadata(*rows)

    def test_completed_files_are_distinct_from_failed_cleanup(self):
        value=self.check(deepcopy(self.actual));self.assertTrue(value['compiled_files_admitted'])
        self.assertFalse(value['original_failed_owner_promoted']);self.assertFalse(value['auxiliary_descendant_identity_known'])
        self.assertTrue(value['actual_new_binary_25_case_admission_still_required'])

    def test_failed_or_partial_compilation_refused(self):
        for key in ('configure_exit','build_exit','deployment_exit'):
            rows=deepcopy(self.actual);rows[1][key]=1
            with self.assertRaisesRegex(RuntimeError,'all_real_build_commands'):self.check(rows)

    def test_another_or_unclosed_job_refused(self):
        for edit in ({'all_processes_closed':False},{'job_name':'another'},{'returncode':1},{'descendants_at_main_exit':[1,1520]}):
            rows=deepcopy(self.actual);rows[2].update(edit)
            with self.assertRaisesRegex(RuntimeError,'exact_closed_auxiliary'):self.check(rows)

    def test_actual_source_change_refused(self):
        rows=deepcopy(self.actual);rows[7]['root']['head']='f'*40
        with self.assertRaisesRegex(RuntimeError,'unchanged_actual_source'):self.check(rows)

    def test_incomplete_or_another_compiler_refused(self):
        rows=deepcopy(self.actual);rows[0]['full_sdk_compiled']=False
        with self.assertRaisesRegex(RuntimeError,'completed_build_stage'):self.check(rows)
        rows=deepcopy(self.actual);rows[5]['vc_tools_version']='another'
        with self.assertRaisesRegex(RuntimeError,'exact_compiled_profile'):self.check(rows)

    def test_prior_dispatch_or_promoted_failure_refused(self):
        for edit in ({'complete':True},{'main_p6_dispatch_requested':True}):
            rows=deepcopy(self.actual);rows[6].update(edit)
            with self.assertRaisesRegex(RuntimeError,'original_failure_not_promoted'):self.check(rows)


if __name__=='__main__':unittest.main()
