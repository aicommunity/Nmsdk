"""Real closed pre-C++ metadata plus isolated one-use receipt tests; no Native."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(os.environ['AXONE_FIRST_EXECUTION_REFERENCE_SOURCE'])))
name='Scripts.StructTrain.AxoneTimeLearner.main_evaluation_first_execution'
spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name('main_evaluation_first_execution.py'))
first=importlib.util.module_from_spec(spec);spec.loader.exec_module(first)


class FirstExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration=json.loads(Path(os.environ['AXONE_FIRST_EXECUTION_REGISTRATION']).read_bytes())
        cls.group=first.h.read(cls.registration['group_result']['path'])
        cls.group_run=first.h.read(cls.registration['group_run']['path'])

    def inputs(self,row):
        claim=first.h.read(row['original_primary_claim']['path'])
        return [row['case_id'],row['attempt_id'],claim['claim_key'],deepcopy(claim['primary_identity']),deepcopy(self.group),deepcopy(self.group_run),
            claim,first.h.read(row['failed_native_result']['path']),first.h.read(row['failed_native_pointer']['path']),
            first.h.read(row['dispatch']['path'])]

    def test_all_ten_actual_pre_cpp_failures(self):
        self.assertEqual(len(self.registration['cases']),10)
        for row in self.registration['cases']:
            with self.subTest(case=row['case_id']):first.original_metadata(*self.inputs(row))

    def test_running_worker_rejected(self):
        args=self.inputs(self.registration['cases'][0]);next(iter(args[5]['workers'].values()))['all_processes_closed']=False
        with self.assertRaisesRegex(ValueError,'worker_closure'):first.original_metadata(*args)

    def test_forced_worker_closure_rejected(self):
        args=self.inputs(self.registration['cases'][0]);next(iter(args[5]['workers'].values()))['descendants_terminated']=True
        with self.assertRaisesRegex(ValueError,'worker_closure'):first.original_metadata(*args)

    def test_possible_native_start_rejected(self):
        args=self.inputs(self.registration['cases'][0]);args[8]['status']['process_evidence']['execution']='completed'
        with self.assertRaisesRegex(ValueError,'native_may_have_started'):first.original_metadata(*args)

    def test_other_failure_rejected(self):
        args=self.inputs(self.registration['cases'][0]);args[7]['error']='unrelated'
        with self.assertRaisesRegex(ValueError,'not_registered_pre_cpp_failure'):first.original_metadata(*args)

    def test_changed_training_identity_rejected(self):
        args=self.inputs(self.registration['cases'][0]);args[6]['primary_identity']['training_archive_raw_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'original_claim_changed'):first.original_metadata(*args)

    def test_unclosed_dispatch_rejected(self):
        args=self.inputs(self.registration['cases'][0]);args[9]['finished']=False
        with self.assertRaisesRegex(ValueError,'dispatch_not_closed'):first.original_metadata(*args)

    def test_receipt_is_atomic_permanent_and_preserves_original(self):
        row=self.registration['cases'][0];claim=first.h.read(row['original_primary_claim']['path'])
        binding=dict(case_id=row['case_id'],native_pointer=dict(manifest_sha256=claim['primary_identity']['training_native_manifest_sha256']),
            archive=dict(raw_sha256=claim['primary_identity']['training_archive_raw_sha256']))
        with tempfile.TemporaryDirectory()as name:
            directory=Path(name);parent=directory/claim['claim_key'];parent.mkdir();original=parent/'claim.json'
            original.write_bytes(b'isolated original claim');before=original.read_bytes()
            c=SimpleNamespace(config=dict(id=row['case_id'],training_binding=binding),attempt='ae-unit-first-01')
            value=dict(root_commit_at_dispatch='a'*40,attempt_id=c.attempt)
            with patch.object(first,'CLAIMS',directory),patch.object(first,'evidence',return_value=(original,value)):
                path=first.acquire(c,'a'*40)
                self.assertEqual(first.h.read(path),value)
                with self.assertRaises(FileExistsError):first.acquire(c,'a'*40)
                self.assertEqual(original.read_bytes(),before)


if __name__=='__main__':unittest.main()
