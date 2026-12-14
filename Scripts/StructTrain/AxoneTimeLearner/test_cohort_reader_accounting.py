"""Retry must never accept another closure or an unaccounted allocation."""
import copy
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import p8_cohort_independent_reading as reader
from p8_cohort_independent_reading import validate_allocation


class AccountingRetry(unittest.TestCase):
    def setUp(self):
        self.pointer=dict(total_bytes=12345,attempt_relative='NativeChecks/one',
            manifest=dict(bytes=100,sha256='a'*64))
        self.row=dict(state='committed',actual=12345,closure_record=json.dumps(self.pointer))

    def test_exact_commit_reused(self):
        self.assertEqual(validate_allocation(self.row,self.pointer),'committed')

    def test_same_size_other_archive_rejected(self):
        changed=copy.deepcopy(self.pointer);changed['manifest']['sha256']='b'*64
        with self.assertRaises(ValueError):validate_allocation(self.row,changed)

    def test_actual_size_mismatch_rejected(self):
        self.row['actual']+=1
        with self.assertRaises(ValueError):validate_allocation(self.row,self.pointer)

    def test_missing_or_released_allocation_rejected(self):
        for row in (None,dict(self.row,state='released')):
            with self.subTest(row=row),self.assertRaises(ValueError):validate_allocation(row,self.pointer)

    def test_reserved_requires_real_commit(self):
        self.assertEqual(validate_allocation(dict(state='reserved'),self.pointer),'reserved')


class ReadyCaseQueue(unittest.TestCase):
    def run_queue(self,*,first_ready,first_fails):
        # Metadata fixtures only: neither a real scientific archive nor an
        # allocation is fabricated or admitted by these orchestration tests.
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);data=root/'data';output=root/'output';data.mkdir();output.mkdir()
            cases={name:dict(case_id=name,attempt_id=name) for name in ('first','second')}
            for name in cases:
                if name=='first' and not first_ready:continue
                directory=data/'NativeChecks'/name;directory.mkdir(parents=True)
                (directory/'case-publication.json').write_text(json.dumps(cases[name]),encoding='utf-8')
            calls=[]
            def read_case(primary,directory,**kwargs):
                calls.append(primary.name)
                if first_fails and primary.name=='first':raise ValueError('explicit test-only damaged archive')
                return dict(complete=True)
            with patch.object(reader.contract,'bindings',return_value=dict(cases=cases)), \
                 patch.object(reader,'seal_and_account',return_value=dict(complete=True)), \
                 patch.object(reader,'read_case',side_effect=read_case):
                result=reader.read_published_cases(data_root=data,output=output,binding_path=root/'fixture',
                    sealer=None,pool=None,parent_reader=None,maximum_wait_seconds=.02,poll_seconds=.25)
            return result,calls

    def test_unready_first_does_not_block_ready_second(self):
        result,calls=self.run_queue(first_ready=False,first_fails=False)
        self.assertEqual(calls,['second']);self.assertEqual(result['finished'],['second'])
        self.assertEqual(result['pending_not_read'],['first']);self.assertFalse(result['complete'])

    def test_failed_first_preserved_and_second_still_read(self):
        result,calls=self.run_queue(first_ready=True,first_fails=True)
        self.assertEqual(calls,['first','second']);self.assertEqual(result['failed'],['first'])
        self.assertEqual(result['finished'],['second']);self.assertFalse(result['complete'])
        self.assertEqual(result['model_replays_performed'],0)


if __name__=='__main__':unittest.main()
