"""Retry must never accept another closure or an unaccounted allocation."""
import copy
import json
import unittest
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


if __name__=='__main__':unittest.main()
