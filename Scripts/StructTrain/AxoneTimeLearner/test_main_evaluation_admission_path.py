"""Server-only naming compatibility; metadata names never grant Native admission."""
import json
from pathlib import Path
import socket
import sys
import unittest

sys.path[:0]=[str(Path(__file__).resolve().parents[3]),str(Path(__file__).parent)]
import bind_main_axone_evaluation as p
import generate_main_axone_evaluation_source as generator

ROOT='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
ATTEMPT='NativeChecks/p6-main-admission-3b311fbe-01'


class AdmissionPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def test_published_waiter_name_and_original_full_prefix(self):
        self.assertTrue(p.full_admission_attempt(ATTEMPT,ROOT))
        self.assertTrue(p.full_admission_attempt('NativeChecks/main-evaluation-admission-full-3b311fbe-01',ROOT))

    def test_waiter_alias_is_finite_to_exact_name_and_compiled_root(self):
        self.assertFalse(p.full_admission_attempt(ATTEMPT,'f'*40))
        for name in (ATTEMPT.replace('-01','-02'),ATTEMPT.replace('3b311fbe','ffffffff'),None,
                     'NativeChecks/P6MainPlan-selected','Experiments/p6-main-admission-3b311fbe-01'):
            self.assertFalse(p.full_admission_attempt(name,ROOT))

    def test_25_test_source_inventory_and_no_selected_test_are_preserved(self):
        self.assertEqual(len(generator.PLAN_TESTS),25)
        self.assertEqual(len(set(generator.PLAN_TESTS)),25)
        source=Path(r'C:\Projects\nmsdk-axone-sdks\3b311fbe')
        recipe=p.h.read(source/p.BASE/'protocols/P6-main-axone-evaluation-admission-v5.json')
        self.assertEqual(recipe['expected_test_ids'],['P6MainPlan.'+name for name in generator.PLAN_TESTS])
        self.assertEqual(recipe['kind'],'axone_main_evaluation_admission_v5_contract')

    def test_real_captured_p4_native_cannot_be_used_as_full_p6_admission(self):
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');source=Path(r'C:\Projects\nmsdk-axone-sdks\3b311fbe')
        completed=p.h.read(Path(r'C:\Projects\nmsdk-axone-control\p4-h17-198-completed-readers.json'))
        pointer=Path(completed['cases'][0]['native_pointer']['path'])
        seal=p.h.load('full_admission_path_test_archive',source/p.SCRIPTS/'Seal-Server15Attempt.py')
        with self.assertRaisesRegex(RuntimeError,'main_eval_binding_full_twenty_five_case_admission_required'):
            p.declaration_admission(source,source,ROOT,data,pointer,seal,generator)


if __name__=='__main__':unittest.main()
