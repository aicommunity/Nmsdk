"""Server-only checks of the finite P6 order and exclusion of invented admission."""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as m


class MainEvaluationMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def test_published_plan_contains_all_original_conditions_once(self):
        source=Path(__file__).resolve().parents[3]
        plan=m.h.read(source/'Bin'/m.PLAN);groups=m.validate(plan)
        self.assertEqual(len(groups),26)
        flattened=[selected for group in groups for selected in group['condition_ids']]
        self.assertEqual(flattened,sorted(m.matrix.all_ids()))
        self.assertEqual(len(set(flattened)),260)
        self.assertTrue(all(len(group['condition_ids'])==10 for group in groups))
        self.assertFalse(plan['runtime_execution_allowed'])

    def test_missing_duplicate_reordered_and_undeclared_cases_are_rejected(self):
        original=m.declaration()
        changes=[lambda p:p['groups'][0]['condition_ids'].pop(),
            lambda p:p['groups'][0]['condition_ids'].__setitem__(1,p['groups'][0]['condition_ids'][0]),
            lambda p:p['groups'].reverse(),
            lambda p:p['groups'][0]['condition_ids'].__setitem__(0,'another_case')]
        for change in changes:
            plan=deepcopy(original);change(plan)
            with self.assertRaises(RuntimeError):m.validate(plan)

    def test_aggregate_plan_does_not_authorize_execution_or_training(self):
        for field in ('runtime_execution_allowed','training_repeated','native_retries_allowed'):
            plan=m.declaration();plan[field]=True
            with self.assertRaises(RuntimeError):m.validate(plan)

    def test_review_cannot_be_removed_or_order_selected_by_outcomes(self):
        for field in ('first_group_review_required','order_independent_of_training_outcomes'):
            plan=m.declaration();plan[field]=False
            with self.assertRaises(RuntimeError):m.validate(plan)

    def test_boolean_counts_and_integer_flags_are_rejected(self):
        for field,value in [('schema_version',True),('condition_count',True),('maximum_native_workers',True),
            ('runtime_execution_allowed',0),('first_group_review_required',1)]:
            plan=m.declaration();plan[field]=value
            with self.assertRaisesRegex(RuntimeError,'plan_types'):m.validate(plan)

    def test_group_storage_is_finite_and_distinct(self):
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');root='a'*40
        folders=[m.locations(data,root,i)[0]for i in range(26)]
        self.assertEqual(len(set(folders)),26)
        for ordinal in (-1,26,True):
            with self.assertRaisesRegex(RuntimeError,'group_ordinal'):m.locations(data,root,ordinal)

    def test_actual_closed_p4_group_is_not_a_p6_first_review(self):
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        seal=m.h.load('matrix_test_archive',Path(r'C:\Projects\nmsdk-axone-sdks\3b311fbe')/m.h.SCRIPTS/'Seal-Server15Attempt.py')
        pointer=data/'Seals/main-native-11b4de07-h16-01/pointer.archive.json'
        with self.assertRaisesRegex(RuntimeError,'real_first_review_required'):
            m.verify_review(data,pointer,seal,'a'*40,{})


if __name__=='__main__':unittest.main()
