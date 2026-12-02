"""Check the real replay watcher's parent and first-party admission decisions."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('replay_wait', Path(__file__).with_name('Run-Server15P6CalibrationReplayWhenSealed.py'))
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class ReplayWaitChecks(unittest.TestCase):
    def setUp(self):
        self.owner = dict(root_commit=w.ROOT,process_id=4252,process_creation_utc='exact-creation')
        self.state = dict(root_commit=w.ROOT,process_id=4252,new_training=False,finished=False,
                          kind='axone_lineage_evaluation_recovery_matrix')
        self.cases = [dict(case_id=f'span25_{initial}_{method}')
                      for initial in ('uniform','hetero') for method in w.METHODS]
        self.matrix = dict(root_commit=w.ROOT,kind='axone_local_evaluation_group_matrix_dispatch',cases=self.cases)

    def test_waits_for_all_ten_audited_cases(self):
        self.assertTrue(w.ready_cases(self.matrix))
        value = copy.deepcopy(self.matrix)
        value['cases'].pop()
        self.assertFalse(w.ready_cases(value))
        value['cases'].append(dict(case_id='span50_uniform_managed'))
        self.assertFalse(w.ready_cases(value))

    def test_rejects_duplicate_unknown_and_other_matrix(self):
        for rows in ([*self.cases,self.cases[0]],[dict(case_id='span25_unknown')]):
            value = dict(self.matrix,cases=rows)
            with self.assertRaises(RuntimeError):w.ready_cases(value)
        for key in ('root_commit','kind'):
            value = dict(self.matrix);value[key] = 'other'
            with self.assertRaises(RuntimeError):w.ready_cases(value)

    def test_missing_or_closed_parent_is_not_a_live_wait(self):
        self.assertEqual(w.owner_decision(self.owner,self.state,'exact-creation',False),'wait')
        for creation in (None,'reused-pid'):
            with self.assertRaisesRegex(RuntimeError,'missing_without_terminal'):
                w.owner_decision(self.owner,self.state,creation,False)
        terminal = dict(self.state,finished=True,complete=False)
        self.assertEqual(w.owner_decision(self.owner,terminal,'exact-creation',False),'wait')
        with self.assertRaisesRegex(RuntimeError,'closed_without_ten'):
            w.owner_decision(self.owner,terminal,None,False)

    def test_completed_first_party_survives_later_failure_but_not_changed_identity(self):
        terminal = dict(self.state,finished=True,complete=False)
        self.assertEqual(w.owner_decision(self.owner,terminal,None,True),'compare')
        for key in ('root_commit','process_id','kind','new_training'):
            value = dict(terminal);value[key] = 'changed'
            with self.assertRaisesRegex(RuntimeError,'identity_changed'):
                w.owner_decision(self.owner,value,None,True)


if __name__ == '__main__':
    unittest.main()
