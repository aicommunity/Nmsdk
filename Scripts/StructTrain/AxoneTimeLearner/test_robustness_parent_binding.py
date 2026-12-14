"""Pure declaration tests; synthetic parents never admit Native or enter Bin."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind_robustness_batches as p
from robustness_batch_reader import declaration

SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])


def fixture(name):
    family, span = p.expected_parents()[name]
    return {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
            'model_id': name, 'source_family': family, 'span_ms': span,
            'classifier_accepted_before_test': name.endswith('_managed')}


class BindingDeclarations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = p.source_inputs(SOURCE)
        cls.parents = [fixture(name) for name in sorted(p.expected_parents())]
        cls.files = p.declaration_files(cls.parents, cls.inputs)

    def test_all_310_outcomes_and_five_spans(self):
        manifest = json.loads(self.files[p.OUTPUT+'manifest.json'])
        self.assertEqual(manifest['model_count'], 310)
        self.assertEqual({row['model_id'] for row in manifest['parents']}, set(p.expected_parents()))
        self.assertEqual({span: sum(row['span_ms'] == span for row in manifest['parents']) for span in p.SPANS},
                         {span: 62 for span in p.SPANS})

    def test_all_16740_conditions_and_66_shards(self):
        index = json.loads(self.files[p.OUTPUT+'index.json'])
        self.assertEqual(index['task_count'], 16740)
        self.assertEqual(len(index['shards']), 66)
        self.assertEqual(len(self.files), 17118)
        tasks = [task for ref in index['shards'] for task in json.loads(self.files[ref['workspace_path']])['tasks']]
        self.assertEqual(len(tasks), len({task['id'] for task in tasks}))
        self.assertEqual({task['id'] for task in tasks},
                         {name+f'__batch{i:03d}' for name in p.expected_parents() for i in range(54)})

    def test_every_shard_is_bounded_and_exactly_hashed(self):
        index = json.loads(self.files[p.OUTPUT+'index.json'])
        for ref in index['shards']:
            raw = self.files[ref['workspace_path']]
            self.assertEqual(p.record(ref['workspace_path'], raw), ref)
            tasks = json.loads(raw)['tasks']
            self.assertTrue(0 < len(tasks) <= 256)
            for task in tasks:
                self.assertEqual(p.record(task['record']['workspace_path'], self.files[task['record']['workspace_path']]), task['record'])

    def test_all_parent_references_and_diagnostic_flags_preserved(self):
        manifest = json.loads(self.files[p.OUTPUT+'manifest.json'])
        self.assertEqual(sum(row['classifier_accepted_before_test'] for row in manifest['parents']), 10)
        for row in manifest['parents']:
            raw = self.files[row['record']['workspace_path']]
            self.assertEqual(p.record(row['record']['workspace_path'], raw), row['record'])
            self.assertEqual(json.loads(raw), fixture(row['model_id']))

    def test_every_condition_retains_whole_groups_and_sample_budgets(self):
        for name, (family, span) in p.expected_parents().items():
            source = self.inputs[span]
            groups, samples, windows = [], 0, 0
            for batch in source['partition']['batches']:
                condition = json.loads(self.files[p.OUTPUT+'conditions/'+name+'__'+batch['id']+'.json'])
                # The full source plan is independently recomputed once per span
                # by source_inputs; compare every declared group below.
                self.assertEqual(condition['model_id'], name)
                self.assertEqual(condition['data_root'], p.DATA)
                self.assertEqual({key: condition[key] for key in ('group_indices', 'samples', 'root_windows')},
                                 {key: batch[key] for key in ('group_indices', 'samples', 'root_windows')})
                self.assertEqual(condition['corpus_record'], source['corpus_record'])
                self.assertEqual(condition['plan_record'], source['plan_record'])
                self.assertEqual(condition['batch_source_record'], source['batch_source_record'])
                groups.extend(condition['group_indices']); samples += condition['samples']; windows += condition['root_windows']
            self.assertEqual(groups, list(range(len(source['plan']['groups']))))
            self.assertEqual(samples, source['plan']['samples_per_frozen_model'])
            self.assertEqual(windows, source['plan']['root_windows'])

    def test_representative_condition_passes_independent_reader_for_every_span(self):
        for span in p.SPANS:
            name = f'span{span}_uniform_managed'
            binding = fixture(name);source = self.inputs[span]
            condition = json.loads(self.files[p.OUTPUT+'conditions/'+name+'__batch000.json'])
            actual = declaration(condition, binding, source['plan'], source['partition'], source['corpus'],
                                 {'classifier_accepted_before_test': True, 'diagnostic_evaluation': False})
            self.assertEqual(actual, [source['plan']['groups'][i] for i in condition['group_indices']])

    def test_no_published_file_contains_large_data_or_exceeds_1MiB(self):
        for name, raw in self.files.items():
            self.assertTrue(name.startswith(p.OUTPUT))
            self.assertLessEqual(len(raw), 1024**2)
            self.assertNotIn(b'\r', raw)
            value = json.loads(raw)
            self.assertNotIn('physical_identity', value)
            self.assertNotIn('trace', value)

    def test_declared_matrix_is_not_claimed_executed_or_admitted(self):
        for suffix in ('index.json', 'manifest.json'):
            value = json.loads(self.files[p.OUTPUT+suffix])
            self.assertFalse(value['scientific_matrix_complete'])
            self.assertFalse(value['native_resource_admission_complete'])

    def test_stable_generation_independent_of_parent_order(self):
        self.assertEqual(self.files, p.declaration_files(list(reversed(self.parents)), self.inputs))

    def test_full_scope_rejects_missing_negative_parent(self):
        with self.assertRaisesRegex(ValueError, 'scope_requires_all_outcomes'):
            p.declaration_files(self.parents[:-1], self.inputs)

    def test_full_scope_rejects_success_only_subset(self):
        with self.assertRaisesRegex(ValueError, 'scope_requires_all_outcomes'):
            p.declaration_files([x for x in self.parents if x['classifier_accepted_before_test']], self.inputs)

    def test_duplicate_parent_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate_model'):
            p.declaration_files(self.parents+[self.parents[0]], self.inputs)

    def test_unknown_parent_rejected(self):
        row = dict(self.parents[0], model_id='unknown')
        with self.assertRaisesRegex(ValueError, 'unknown_or_duplicate_model'):
            p.declaration_files([row], self.inputs, p.ENGINEERING)

    def test_changed_family_or_duration_rejected(self):
        for edit in ({'source_family': 'P5'}, {'span_ms': 25}, {'span_ms': True}, {'schema_version': True}):
            row = dict(self.parents[0], **edit)
            with self.assertRaisesRegex(ValueError, 'parent_identity_or_outcome'):
                p.declaration_files([row], self.inputs, p.ENGINEERING)

    def test_non_boolean_outcome_rejected(self):
        row = dict(self.parents[0], classifier_accepted_before_test=1)
        with self.assertRaisesRegex(ValueError, 'parent_identity_or_outcome'):
            p.declaration_files([row], self.inputs, p.ENGINEERING)

    def test_engineering_scope_is_explicit_and_never_full(self):
        files = p.declaration_files(self.parents[:1], self.inputs, p.ENGINEERING)
        manifest = json.loads(files[p.OUTPUT+'manifest.json'])
        self.assertEqual(manifest['scope'], p.ENGINEERING)
        self.assertFalse(manifest['full_parent_inventory_declared'])
        self.assertEqual(manifest['model_count'], 1)
        self.assertEqual(manifest['task_count'], 54)
        self.assertFalse(manifest['parents'][0]['classifier_accepted_before_test'])

    def test_engineering_cannot_silently_admit_multiple_parents(self):
        for rows in ([], self.parents[:2]):
            with self.assertRaisesRegex(ValueError, 'scope_requires_all_outcomes'):
                p.declaration_files(rows, self.inputs, p.ENGINEERING)

    def test_unknown_scope_rejected(self):
        with self.assertRaisesRegex(ValueError, 'explicit_scope'):
            p.declaration_files(self.parents[:1], self.inputs, 'success-only')

    def test_missing_duration_source_rejected(self):
        inputs = dict(self.inputs);inputs.pop(25)
        with self.assertRaisesRegex(ValueError, 'all_five_source_durations'):
            p.declaration_files(self.parents, inputs)

    def test_member_record_uses_identity_codec_for_plain_json(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory);folder = data/'Experiments/parent';folder.mkdir(parents=True)
            target = folder/'result.json';target.write_bytes(b'{"actual":true}\n')
            rec = {'bytes': target.stat().st_size, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
            (data/'manifest.json').write_text(json.dumps({'files': {'result.json': rec}}))
            value = p.member_record(data, {'attempt_relative': 'Experiments/parent', 'manifest_relative': 'manifest.json'}, target)
            self.assertEqual(value['encoding'], 'identity')
            self.assertEqual(value['raw_sha256'], rec['sha256'])

    def test_changed_stored_member_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory);folder = data/'parent';folder.mkdir();target = folder/'r.json';target.write_bytes(b'{}')
            (data/'manifest.json').write_text(json.dumps({'files': {'r.json': {'bytes': 3, 'sha256': '0'*64}}}))
            with self.assertRaisesRegex(ValueError, 'parent_file_manifest'):
                p.member_record(data, {'attempt_relative': 'parent', 'manifest_relative': 'manifest.json'}, target)


if __name__ == '__main__':
    unittest.main()
