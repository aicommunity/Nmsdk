"""Check every original condition, history and sample across all P7 batches."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import unittest

SOURCE=Path(os.environ['AXONE_ROBUSTNESS_SOURCE_ROOT'])
spec=importlib.util.spec_from_file_location('robustness_batches_under_test',Path(__file__).with_name('robustness_batches.py'))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


class RobustnessBatches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/all-spans-robustness-execution-source-v1'
        cls.plans={s:json.loads((base/f'span{s}_f20000.json').read_bytes()) for s in (25,50,100,200,480)}

    def test_all_conditions_once_in_original_order(self):
        for plan in self.plans.values():
            result=p.batches(plan)
            self.assertEqual([x for b in result['batches'] for x in b['group_ids']],[g['id'] for g in plan['groups']])
            self.assertEqual([x for b in result['batches'] for x in b['group_indices']],list(range(len(plan['groups']))))

    def test_no_reset_condition_is_split(self):
        for plan in self.plans.values():
            result=p.batches(plan)
            owner={i:b['id'] for b in result['batches'] for i in b['group_indices']}
            for i,g in enumerate(plan['groups']):
                if g.get('reset_before_each_pattern'):
                    self.assertEqual(len(g['windows']),8)
                    self.assertIn(i,owner)

    def test_continuous_source_is_still_one_window(self):
        for plan in self.plans.values():
            for g in plan['groups']:
                if g['phase']=='stream' and not g['reset_before_each_pattern']:
                    self.assertEqual(len(g['windows']),1)
                    self.assertEqual(len(g['windows'][0]['expected_absolute_source_ticks']),32)

    def test_every_sample_and_root_window_is_retained(self):
        for plan in self.plans.values():
            result=p.batches(plan)
            self.assertEqual(sum(b['samples'] for b in result['batches']),plan['samples_per_frozen_model'])
            self.assertEqual(sum(b['root_windows'] for b in result['batches']),plan['root_windows'])

    def test_each_batch_fits_and_is_not_silently_truncated(self):
        for plan in self.plans.values():
            rows=p.batches(plan)['batches']
            for i,b in enumerate(rows):
                self.assertGreater(b['samples'],0);self.assertLessEqual(b['samples'],600000)
                if i+1<len(rows):
                    next_group=plan['groups'][rows[i+1]['group_indices'][0]]
                    self.assertGreater(b['samples']+sum(w['maximum_samples'] for w in next_group['windows']),600000)

    def test_all_repeated_jitter_presentations_remain(self):
        plan=self.plans[25];result=p.batches(plan)
        selected=[plan['groups'][i] for b in result['batches'] for i in b['group_indices']]
        jitter=[g for g in selected if g['phase']=='jitter' and g['jitter_basis_points']==50]
        self.assertEqual(len(jitter),100);self.assertEqual(len({g['variant_index'] for g in jitter}),24)

    def test_no_runtime_parent_is_invented(self):
        for plan in self.plans.values():
            result=p.batches(plan)
            self.assertFalse(result['runtime_execution_allowed']);self.assertFalse(result['parent_models_bound'])

    def test_plan_is_not_mutated(self):
        for plan in self.plans.values():
            before=p.encode(plan);first=p.batches(plan)
            self.assertEqual(before,p.encode(plan));self.assertEqual(p.encode(first),p.encode(p.batches(plan)))

    def test_oversized_atomic_condition_is_refused(self):
        plan=deepcopy(self.plans[25]);plan['groups'][0]['windows'][0]['maximum_samples']=600001
        with self.assertRaises(ValueError):p.batches(plan)

    def test_incomplete_source_inventory_is_refused(self):
        plan=deepcopy(self.plans[25]);plan['groups'].pop()
        with self.assertRaises(ValueError):p.batches(plan)

    def test_bound_plan_cannot_be_used_as_source(self):
        plan=deepcopy(self.plans[25]);plan['runtime_execution_allowed']=True
        with self.assertRaises(ValueError):p.batches(plan)

    def test_deterministic_unique_batch_names(self):
        for plan in self.plans.values():
            result=p.batches(plan)
            self.assertEqual([b['id'] for b in result['batches']],['batch'+str(i).zfill(3) for i in range(result['batch_count'])])


if __name__=='__main__':unittest.main()
