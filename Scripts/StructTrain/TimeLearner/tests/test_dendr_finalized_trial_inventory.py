import copy
import unittest

from Scripts.StructTrain.TimeLearner.dendr_finalized_trial_inventory import finalized_trial_inventory
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class FinalizedTrialInventoryTests(unittest.TestCase):
    def case(self, complete=False, count=12):
        prefix = 'train_state_trial_' if complete else 'train_stopped_trial_'
        rows = [dict(path=prefix+str(i)+ext, bytes=100+i, sha256=f'{i:064x}')
                for i in range(1, count+1) for ext in ('.csv', '.json')]
        execution = dict(execution='completed', completed_boundary=complete,
                         native_execution_counts=dict(native_trials=count), artifacts=rows[::-1])
        index = {'controller/cases/train/native/'+r['path']: {k:r[k] for k in ('bytes','sha256')}
                 for r in rows}
        return execution, index

    def inventory(self, execution, index):
        return finalized_trial_inventory(execution, index, native_member='controller/cases/train/native')

    def test_both_finalized_outcomes_have_numeric_order(self):
        for complete in (False, True):
            e, b = self.case(complete)
            got = self.inventory(e, b)
            self.assertEqual([r['ordinal'] for r in got], list(range(1,13)))
            self.assertTrue(got[-1]['trace']['path'].endswith('_12.csv'))

    def test_missing_extra_duplicate_and_wrong_boundary_rejected(self):
        e, b = self.case()
        mutations = []
        a = copy.deepcopy(e); a['artifacts'].pop(); mutations.append((a,b))
        a = copy.deepcopy(e); a['artifacts'].append(a['artifacts'][0]); mutations.append((a,b))
        a = copy.deepcopy(e); a['completed_boundary'] = True; mutations.append((a,b))
        a = copy.deepcopy(e); a['artifacts'].append(dict(path='raw-trial-1.csv')); mutations.append((a,b))
        a = dict(b); a['controller/cases/train/native/train_stopped_trial_13.csv'] = next(iter(b.values())); mutations.append((e,a))
        for a, index in mutations:
            with self.assertRaises(EvidenceError): self.inventory(a, index)

    def test_execution_index_hash_and_length_join(self):
        e, b = self.case()
        for key, value in (('bytes', 17), ('sha256', 'f'*64)):
            changed = copy.deepcopy(b); next(iter(changed.values()))[key] = value
            with self.assertRaises(EvidenceError): self.inventory(e, changed)

    def test_unclosed_execution_and_invalid_count_rejected(self):
        for change in (dict(execution='process_error'), dict(completed_boundary=None),
                       dict(native_execution_counts=dict(native_trials=0)),
                       dict(native_execution_counts=dict(native_trials=True))):
            e,b = self.case(); e.update(change)
            with self.assertRaises(EvidenceError): self.inventory(e,b)


if __name__ == '__main__':
    unittest.main()
