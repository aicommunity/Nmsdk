"""A partial prefix must never satisfy the existing complete Test contract."""
import copy,importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('partial',Path(__file__).with_name('partial_main_evaluation_audit.py'))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)

class PrefixContract(unittest.TestCase):
    def setUp(self):
        self.corpus=dict(target=dict(id='target'),calibration_foils=[dict(id=f'calfoil{i}')for i in range(16)],
            independent_test_foils=[dict(id=f'foil{i}')for i in range(256)],historical_matrix=[dict(id=f'history{i}')for i in range(8)])
        self.calibration=dict(external_observation_index=[dict(id=f'cal{i}',purpose='Characterization')for i in range(17)])
        self.plan=p.window_plan(self.corpus,self.calibration)
        self.ids=[r['id']for r in self.plan[:229]]
    def test_exact_missing_windows(self):
        selected,missing=p.retained_prefix(self.plan,self.ids)
        self.assertEqual(len(selected),229);self.assertEqual(missing[0]['id'],'test212')
        self.assertEqual(len(missing),54);self.assertEqual(missing[-1]['id'],'target-replay')
    def test_incomplete_calibration_rejected(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,self.ids[:16])
    def test_no_test_rejected(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,self.ids[:17])
    def test_complete_run_requires_full_reader(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,[r['id']for r in self.plan])
    def test_hole_rejected(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,self.ids[:20]+self.ids[21:])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,self.ids+[self.ids[-1]])
    def test_unknown_window_rejected(self):
        with self.assertRaises(ValueError):p.retained_prefix(self.plan,self.ids+['test257'])
    def test_duplicate_calibration_journal_rejected(self):
        changed=copy.deepcopy(self.calibration);changed['external_observation_index'][1]['id']='cal0'
        with self.assertRaises(ValueError):p.window_plan(self.corpus,changed)
    def test_corrupted_calibration_phase_rejected(self):
        changed=copy.deepcopy(self.calibration);changed['external_observation_index'][16]['purpose']='Candidate'
        with self.assertRaises(ValueError):p.window_plan(self.corpus,changed)
    def test_confirmed_calibration_uses_all_fifty_one_windows(self):
        self.calibration['external_observation_index']=[dict(id=f'cal{i}',purpose=('Characterization','Candidate','Confirmation')[i//17])for i in range(51)]
        plan=p.window_plan(self.corpus,self.calibration)
        self.assertEqual(len(plan),317);self.assertEqual(plan[51]['id'],'test0')

if __name__=='__main__':unittest.main()
