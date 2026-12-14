"""Synthetic full-batch observations; no Native execution or P6 admission."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_batch_reader as reader
import test_robustness_window_reader as fixture
from robustness_batches import batches
from robustness_execution_plan import make_plan, record

SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def document(folder, name, value):
    raw = encoded(value)
    (folder/name).write_bytes(raw)
    return {'path': name, 'encoding': 'identity', 'raw_bytes': len(raw), 'stored_bytes': len(raw),
            'raw_sha256': hashlib.sha256(raw).hexdigest(), 'stored_sha256': hashlib.sha256(raw).hexdigest()}


def build(folder):
    corpus_name = BASE+'all-spans-robustness-source-v1/span25_f20000.json'
    corpus_raw = (SOURCE/corpus_name).read_bytes()
    corpus = json.loads(corpus_raw)
    corpus_record = record(corpus_name, corpus_raw)
    plan = make_plan(corpus, corpus_record)
    plan_record = record(BASE+'all-spans-robustness-execution-source-v1/span25_f20000.json', encoded(plan))
    partition = batches(plan)
    partition['execution_plan_record'] = plan_record
    batch = partition['batches'][0]
    condition = {'kind': 'axone_robustness_window_batch_configuration', 'schema_version': 1,
                 'runtime_execution_allowed': True, 'data_root': r'E:\Nmsdk-AxoneTimeLearner-Data',
                 'model_id': 'synthetic_fixture', 'id': 'synthetic_fixture__'+batch['id'],
                 'batch_id': batch['id'], 'plan_record': plan_record, 'corpus_record': corpus_record,
                 **{k: batch[k] for k in ('group_indices', 'samples', 'root_windows')}}
    binding = {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
               'model_id': condition['model_id'], 'source_family': 'P5', 'span_ms': 25,
               'classifier_accepted_before_test': False}
    archive = {'synthetic_fixture_only': True}
    index = []
    locked = None
    for group_index in condition['group_indices']:
        group = plan['groups'][group_index]
        for window in group['windows']:
            _, physical, physical_lock, raw = fixture.fixture(onsets=window['expected_local_source_ticks'],
                end=window['local_end_tick'], origin=window['clock_origin_tick'],
                neuron_ticks=(window['expected_local_source_ticks'][-1]+50,))
            if locked is None:
                locked = dict(physical_lock, classifier_accepted_before_test=False, diagnostic_evaluation=True)
            else:
                assert physical_lock['identity'] == locked['identity']
            isi = corpus
            for token in window['source_isi_pointer'][1:].split('/'):
                isi = isi[int(token)] if type(isi) is list else isi[token]
            physical.update(capture_complete=True, samples=window['maximum_samples'], reasons=[], threshold=.25,
                stimulus={'source_isi_s': isi, 'source_event_count': len(isi), 'path_count': 4, 'frequency_hz': 20000,
                          'end_tick': window['local_end_tick'], 'maximum_samples': window['maximum_samples'],
                          'pulse_width_s': .001, 'amplitude': 1., 'output_event_threshold': .5,
                          'run_id': condition['id'], 'trial_id': window['id'],
                          'begin_s': window['clock_origin_tick']/20000, 'end_s': window['end_tick']/20000})
            ordinal = len(index)
            trace = fixture.frame(folder, ''.join(raw))
            name = 'window'+str(ordinal)+'.csv.qcf'
            (folder/trace['path']).rename(folder/name)
            trace['path'] = name
            meta = document(folder, 'window'+str(ordinal)+'-physical.json', physical)
            index.append({'id': window['id'], 'group_id': group['id'], 'window': window,
                          'threshold': .25, 'trace': trace, 'physical': meta, 'samples': window['maximum_samples']})
    artifacts = [document(folder, name, value) for name, value in
        [('condition.json', condition), ('parent-binding.json', binding),
         ('parent-evaluation-archive.json', archive), ('parent-pre-test-lock.json', locked)]]
    artifacts.extend(r[k] for r in index for k in ('trace', 'physical'))
    study = {'kind': 'axone_robustness_window_batch_observation', 'schema_version': 1,
             'complete': True, 'training_performed': False, 'calibration_performed': False,
             'classification_calculated': False, 'id': condition['id'], 'model_id': binding['model_id'],
             'batch_id': condition['batch_id'], 'parent_source_family': 'P5',
             'classifier_accepted_before_test': False, 'diagnostic_evaluation': True,
             'actual_windows': len(index), 'actual_samples': condition['samples'], 'index': index, 'artifacts': artifacts}
    (folder/'study.json').write_bytes(encoded(study))
    return study, condition, binding, plan, partition, corpus, locked, archive


class BatchReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name)
        cls.original = build(cls.folder)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        (self.study, self.condition, self.binding, self.plan, self.partition,
         self.corpus, self.locked, self.archive) = copy.deepcopy(self.original)

    def audit(self):
        return reader.audit_batch(self.folder, self.study, self.condition, self.binding, self.plan,
            self.partition, self.corpus, self.locked, self.archive, fixture.CODEC, fixture.canonical, fixture.EVENTS)

    def refused(self):
        with self.assertRaises((ValueError, KeyError, IndexError, RuntimeError)):
            self.audit()

    def test_complete_real_sized_batch_is_consumed_once(self):
        result = self.audit()
        self.assertEqual(result['actual_samples'], self.condition['samples'])
        self.assertEqual(result['actual_windows'], self.condition['root_windows'])
        self.assertTrue(result['all_declared_groups_and_artifacts_consumed'])
        self.assertFalse(result['native_execution_admitted_by_this_component'])
        self.assertTrue(result['diagnostic_evaluation'])
        self.assertTrue(all(g['group_declaration']['id'] == g['group_id'] for g in result['groups']))
        self.assertTrue(all(not g['classification_accuracy_calculated'] for g in result['groups']))

    def test_unbound_task(self):
        self.condition['runtime_execution_allowed'] = False; self.refused()

    def test_boolean_schema(self):
        self.condition['schema_version'] = True; self.refused()

    def test_wrong_data_volume(self):
        self.condition['data_root'] = r'C:\wrong'; self.refused()

    def test_foreign_model(self):
        self.binding['model_id'] = 'another'; self.refused()

    def test_unknown_family(self):
        self.binding['source_family'] = 'P6'; self.refused()

    def test_changed_corpus(self):
        self.corpus['nominal_target_exact']['isi_s'][1] += .001; self.refused()

    def test_changed_plan(self):
        self.plan['groups'][0]['windows'][0]['end_tick'] -= 1; self.refused()

    def test_changed_partition(self):
        self.partition['batches'][0]['group_indices'].pop(); self.refused()

    def test_split_group(self):
        self.condition['root_windows'] -= 1; self.refused()

    def test_boolean_group_index(self):
        self.condition['group_indices'][0] = False; self.refused()

    def test_incomplete_study(self):
        self.study['complete'] = False; self.refused()

    def test_failure_even_with_complete_flag(self):
        self.study['failure'] = 'original cancellation'; self.refused()

    def test_training_in_P7(self):
        self.study['training_performed'] = True; self.refused()

    def test_calibration_in_P7(self):
        self.study['calibration_performed'] = True; self.refused()

    def test_diagnostic_cannot_be_promoted(self):
        self.study['classifier_accepted_before_test'] = True; self.refused()

    def test_boolean_outcome_required(self):
        self.locked['diagnostic_evaluation'] = 1; self.refused()

    def test_missing_window(self):
        self.study['index'].pop(); self.refused()

    def test_duplicate_window(self):
        self.study['index'][-1] = self.study['index'][0]; self.refused()

    def test_wrong_group(self):
        self.study['index'][0]['group_id'] = 'another'; self.refused()

    def test_missing_artifact(self):
        self.study['artifacts'].pop(); self.refused()

    def test_duplicate_artifact(self):
        self.study['artifacts'].append(self.study['artifacts'][0]); self.refused()

    def test_escape_artifact(self):
        self.study['artifacts'][0]['path'] = '../condition.json'; self.refused()

    def test_forged_physical_record(self):
        self.study['index'][0]['physical']['raw_sha256'] = '0'*64; self.refused()

    def test_reused_trace(self):
        self.study['index'][1]['trace'] = self.study['index'][0]['trace']; self.refused()

    def test_changed_trace_digest(self):
        name = self.study['index'][0]['trace']['path']
        path = self.folder/name; raw = path.read_bytes()
        try:
            path.write_bytes(raw+b'x'); self.refused()
        finally:
            path.write_bytes(raw)

    def test_extra_raw_file(self):
        path = self.folder/'undeclared.json'
        try:
            path.write_bytes(b'{}'); self.refused()
        finally:
            path.unlink()


class SourceRecordReader(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.source = Path(self.temporary.name)
        self.name = BASE+'fixture.json'
        self.path = self.source/self.name
        self.path.parent.mkdir(parents=True)
        self.raw = b'{"value":7}\n'
        self.path.write_bytes(self.raw)
        self.record = record(self.name, self.raw)
        self.declared = {self.name: {'workspace_path': self.name, 'canonical_lf_bytes': len(self.raw),
                                    'canonical_lf_sha256': hashlib.sha256(self.raw).hexdigest()}}
        self.cli = fixture.load('P7_batch_source_record_cli',
            Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))

    def audit(self):
        return self.cli.source_document(self.source, self.declared, self.record)

    def refused(self):
        with self.assertRaises((ValueError, KeyError, RuntimeError)):
            self.audit()

    def test_raw_and_canonical_record_schemas_are_joined(self):
        self.assertEqual(self.audit(), {'value': 7})

    def test_wrong_digest(self):
        self.record['sha256'] = '0'*64; self.refused()

    def test_unregistered_source(self):
        self.declared.clear(); self.refused()

    def test_line_endings_cannot_change_exact_cpp_bytes(self):
        self.path.write_bytes(self.raw.replace(b'\n', b'\r\n')); self.refused()

    def test_wrong_scope(self):
        self.record['workspace_path'] = 'Bin/outside.json'; self.refused()

    def test_wrong_length(self):
        self.record['bytes'] += 1; self.refused()


if __name__ == '__main__':
    unittest.main()
