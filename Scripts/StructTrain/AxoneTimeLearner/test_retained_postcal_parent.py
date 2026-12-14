"""Corruption fixtures for the metadata join, not scientific executions."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
import retained_postcal_parent as p


def fixture():
    name = 'axone_span200_c1000pf_ns_hetero_s05_b2048'
    typed = lambda model: dict(model=model, sha256=canonical(model), valid=True, diagnostics=[])
    tree = typed(dict(kind='fixture_tree'))
    receiver = typed(dict(kind='fixture_receiver'))
    identity = dict(frequency_hz=20000, tree_sha256=tree['sha256'],
                    receiver_sha256=receiver['sha256'], source=dict(kind='fixture_source'),
                    paths=['axon_p1', 'axon_p2', 'axon_p3', 'axon_p4'])
    training = dict(training_complete=True, native_pointer=dict(manifest_sha256='1'*64),
                    analysis_pointer=dict(manifest_sha256='2'*64))
    condition = dict(id=name, frequency_hz=20000, training_binding=training)
    lock = dict(identity=copy.deepcopy(identity), threshold=1., calibration_complete=False,
                training_complete=True, training_native_execution_verified=True,
                classifier_accepted_before_test=False, diagnostic_evaluation=True,
                parent_native_manifest_sha256='1'*64, parent_analysis_manifest_sha256='2'*64)
    archive = dict(kind='axone_network_archive', schema_version=1,
                   training_attested=False, dynamic_checkpoint=False,
                   physical_identity=copy.deepcopy(identity),
                   lineage=dict(run_id=name, parent_training_manifest_sha256='1'*64,
                                parent_training_analysis_sha256='2'*64))
    archive['sha256'] = canonical(archive)
    physical = dict(identity=copy.deepcopy(identity), tree_model_identity=tree,
                    receiver_model_identity=receiver, tree_model_identity_after=copy.deepcopy(tree),
                    receiver_model_identity_after=copy.deepcopy(receiver))
    checked = []; records = []; refs = []
    for i, key in enumerate([f'cal{i}' for i in range(17)] + ['test0']):
        phase = 'Characterization' if i < 17 else 'independent_Test'
        row = dict(id=key, phase=phase)
        for suffix, field in (('.csv', 'raw_sha256'), ('-observation.json', 'observation_sha256'),
                              ('-physical.json', 'physical_sha256')):
            digest = canonical(dict(id=key, suffix=suffix)); row[field] = digest
            records.append(dict(path=key+suffix+'.zlib', raw_sha256=digest))
        checked.append(row)
        if i < 17: refs.append(dict(id=key, purpose=phase))
    report = dict(external_observation_index=refs, requested_presentations=17,
                  actual_presentations=17, completed_observations=17,
                  expected_current_threshold=1., state='NoMeasuredGap', calibration_complete=False)
    partial = dict(kind='axone_retained_partial_main_evaluation_analysis',schema_version=1,
                   case_id=name, analysis_complete=True, finished=True,
                   numeric_identity_audit_complete=True, checked_windows=checked,
                   actual_windows=18, actual_samples=18*30001,
                   calibration=dict(confirmed=False, state='NoMeasuredGap', threshold=1.),
                   classifier_declared_in_original_lock=False,
                   missing_windows=[dict(id='test1')],
                   original_runtime_provenance_status_unchanged=True)
    for key in ('model_executed','new_training','new_calibration','native_execution_verified',
                'complete_test_attested','classification_attested','new_native_execution_authorized',
                'missing_samples_reconstructed'): partial[key] = False
    return [condition, dict(frequency_hz=20000, nominal_span_ms=200),
            dict(kind='axone_main_evaluation_observation', id=name, complete=False),
            copy.deepcopy(identity), lock, archive, report, partial, physical, records]


def audit(values, threshold=1.):
    return p.audit_documents(*values, canonical, threshold)


class RetainedPostCal(unittest.TestCase):
    def test_01_complete_measurement_does_not_promote_classifier_or_p7(self):
        row = audit(fixture())
        self.assertTrue(row['calibration_measurements_verified'])
        for field in ('classifier_accepted_before_test','original_p6_native_execution_verified',
                      'original_p6_complete_test_attested','actual_cold_import_verified',
                      'new_p7_native_authorized','p7_parent_admitted','model_executed_by_audit',
                      'numeric_trace_audit_repeated','dynamic_checkpoint'):
            self.assertIs(row[field], False)

    def test_02_wrong_case_or_complete_original_is_rejected(self):
        for index, field, value in ((2,'id','other'),(7,'case_id','other'),(2,'complete',True)):
            v=fixture();v[index][field]=value
            with self.assertRaises(ValueError):audit(v)

    def test_03_partial_numeric_or_unfinished_reader_is_rejected(self):
        for field in ('analysis_complete','finished','numeric_identity_audit_complete'):
            v=fixture();v[7][field]=False
            with self.assertRaises(ValueError):audit(v)

    def test_04_old_failures_cannot_be_promoted(self):
        for field in ('native_execution_verified','complete_test_attested','classification_attested',
                      'missing_samples_reconstructed','new_native_execution_authorized'):
            v=fixture();v[7][field]=True
            with self.assertRaises(ValueError):audit(v)

    def test_05_truncated_or_reordered_calibration_is_rejected(self):
        for mode in ('short','reorder','wrong_count'):
            v=fixture()
            if mode=='short':v[6]['external_observation_index'].pop()
            elif mode=='reorder':v[6]['external_observation_index'].reverse()
            else:v[6]['completed_observations']=16
            with self.assertRaises(ValueError):audit(v)

    def test_06_calibration_and_test0_payload_substitution_is_rejected(self):
        for index in (0,-1):
            v=fixture();v[9][index]['raw_sha256']='f'*64
            with self.assertRaises(ValueError):audit(v)

    def test_07_ambiguous_compressed_member_is_rejected(self):
        v=fixture();v[9].append(dict(v[9][0],path='cal0.csv'))
        with self.assertRaises(ValueError):audit(v)

    def test_08_missing_first_test_physics_is_rejected(self):
        v=fixture();v[7]['checked_windows'][-1]['id']='test1'
        with self.assertRaises(ValueError):audit(v)

    def test_09_effective_threshold_must_match_lock_and_readback(self):
        for value in (float('nan'),float('inf'),0.,.5):
            with self.assertRaises(ValueError):audit(fixture(),value)
        v=fixture();v[7]['calibration']['threshold']=.5
        with self.assertRaises(ValueError):audit(v)

    def test_10_no_gap_is_not_successful_calibration(self):
        for index, field in ((4,'calibration_complete'),(6,'calibration_complete'),
                             (4,'classifier_accepted_before_test')):
            v=fixture();v[index][field]=True
            with self.assertRaises(ValueError):audit(v)

    def test_11_frequency_span_and_source_cannot_change(self):
        for index, field, value in ((0,'frequency_hz',40000),(1,'nominal_span_ms',100),
                                    (3,'source',{}),(3,'tree_sha256','f'*64)):
            v=fixture();v[index][field]=value
            with self.assertRaises(ValueError):audit(v)

    def test_12_network_is_static_and_digest_checked(self):
        for field, value in (('dynamic_checkpoint',True),('training_attested',True),
                             ('sha256','f'*64),('physical_identity',{})):
            v=fixture();v[5][field]=value
            with self.assertRaises(ValueError):audit(v)

    def test_13_typed_first_test_physics_must_be_valid_and_unchanged(self):
        for field in ('tree_model_identity','receiver_model_identity'):
            v=fixture();v[8][field]['valid']=False
            with self.assertRaises(ValueError):audit(v)
            v=fixture();v[8][field+'_after']['model']['extra']=True
            with self.assertRaises(ValueError):audit(v)

    def test_14_training_parent_must_remain_exact(self):
        for key in ('native_pointer','analysis_pointer'):
            v=fixture();v[0]['training_binding'][key]['manifest_sha256']='f'*64
            with self.assertRaises(ValueError):audit(v)

    def test_15_absent_missing_windows_and_duplicate_ledger_rejected(self):
        v=fixture();v[7]['missing_windows']=[]
        with self.assertRaises(ValueError):audit(v)
        v=fixture();v[7]['checked_windows'][-1]=copy.deepcopy(v[7]['checked_windows'][0])
        with self.assertRaises(ValueError):audit(v)

    def test_16_damaged_trace_and_clock_uncertainty_are_preserved(self):
        v=fixture();v[7].update(kind='axone_retained_noncontiguous_main_evaluation_analysis',schema_version=2)
        v[7]['rejected_windows']=[dict(id='test182',reason='original_truncated_CSV')]
        v[7]['clock_gaps']=[dict(before='test181',after='test183',skipped_original_windows=1)]
        row=audit(v)
        self.assertEqual(row['original_rejected_windows'],v[7]['rejected_windows'])
        self.assertEqual(row['original_clock_gaps'],v[7]['clock_gaps'])
        self.assertTrue(row['original_runtime_uncertainty_preserved'])

    def test_17_historical_absent_flag_is_not_forged(self):
        v=fixture();del v[7]['missing_samples_reconstructed']
        self.assertEqual(audit(v)['original_reconstruction_field'],'not_recorded_in_prefix_schema')
        v[7].update(kind='axone_retained_noncontiguous_main_evaluation_analysis',schema_version=2)
        with self.assertRaises((ValueError,KeyError)):audit(v)

    def test_18_actual_published_corpus_is_used_without_invented_span_field(self):
        path=Path(os.environ['AXONE_RETAINED_REAL_CORPUS'])
        raw=path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),os.environ['AXONE_RETAINED_REAL_CORPUS_SHA256'])
        corpus=json.loads(raw)
        self.assertNotIn('span_ms',corpus)
        self.assertEqual(corpus['nominal_span_ms'],200)
        self.assertEqual(corpus['frequency_hz'],20000)
        values=fixture();values[1]=corpus
        self.assertTrue(audit(values)['calibration_measurements_verified'])


if __name__ == '__main__':unittest.main()
