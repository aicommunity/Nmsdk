"""Real completed build metadata and negative admissions; never run a model."""
from copy import deepcopy
import importlib.util
import os
from pathlib import Path
import sys
import unittest

spec=importlib.util.spec_from_file_location('compiled_bound_p6_subject',Path(__file__).with_name('Run-Server15CompiledBoundP6Continuation.py'))
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


class CompiledBoundAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(subject.SDK));os.environ['PATH']=str(Path(subject.GIT).parent)+os.pathsep+os.environ.get('PATH','')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        stage=subject.CTL/'bound-main-p6-build-0af2f8e0-01';build=subject.DATA/'Builds/build-main-p6-0af2f8e0-01'
        paths=[stage/'state.json',build/'build-result.json',subject.DATA/'Reviews/bound-main-p6-build-0af2f8e0-01/result.json',
            stage/'source-before.json',stage/'source-after.json',build/'build-attempt.json',
            subject.CTL/'bound-main-p6-209-run-03/build-controller/result.json',subject.CTL/'bound-main-p6-209-run-03/result.json']
        cls.values=[subject.read(p)for p in paths]+[source_closure(subject.SDK)]

    def test_completed_compilation_and_identified_cleanup(self):
        value=subject.metadata(*deepcopy(self.values))
        self.assertTrue(value['compiled_files_admitted']);self.assertFalse(value['original_failure_promoted'])

    def test_failed_compiler_command_rejected(self):
        values=deepcopy(self.values);values[1]['preflight_exits'][0]['exit_code']=1
        with self.assertRaisesRegex(ValueError,'compiler_commands'):subject.metadata(*values)

    def test_unclosed_original_job_rejected(self):
        values=deepcopy(self.values);values[2]['all_processes_closed']=False
        with self.assertRaisesRegex(ValueError,'exact_closed_build_job'):subject.metadata(*values)

    def test_unknown_auxiliary_or_reused_pid_rejected(self):
        for field,value in (('executable',r'C:\unknown.exe'),('creation_filetime','0')):
            values=deepcopy(self.values);values[6]['observed_actual_auxiliaries'][0][field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'identified_telemetry'):subject.metadata(*values)

    def test_changed_source_rejected(self):
        values=deepcopy(self.values);values[8]['root']['status']=' M source.cpp'
        with self.assertRaisesRegex(ValueError,'unchanged_compiled_source'):subject.metadata(*values)

    def test_promoted_original_failure_rejected(self):
        values=deepcopy(self.values);values[7]['complete']=True
        with self.assertRaisesRegex(ValueError,'owner_failure_preserved'):subject.metadata(*values)


if __name__=='__main__':unittest.main()
