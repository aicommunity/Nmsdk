"""Pure catalogue/terminal-shape fixtures, never evidence of a finished queue."""
import copy
import json
import os
from pathlib import Path
import unittest

import accounted_parent_catalog as a
import bind_robustness_batches as bindings
import retained_postcal_p7_parent as postcal
from test_retained_postcal_p7_parent import fixture as postcal_fixture
import test_peer_main_pipeline_queue as scheduling_fixture
import test_peer_main_technical_closure as technical_fixture


def pointer(label):
    return dict(archive_relative='Seals/metadata-fixture-'+label+'/pointer.archive.json',bytes=100,
                sha256='1'*64,manifest_sha256='2'*64)


def direct(name):
    family,span = a.expected_parents()[name]
    binding = dict(kind='axone_robustness_frozen_parent_binding',schema_version=1,model_id=name,source_family=family,
        span_ms=span,classifier_accepted_before_test=False,evaluation_native_pointer=pointer('native'),evaluation_analysis_pointer=pointer('analysis'))
    analysis = dict(kind='axone_main_evaluation_analysis' if family=='P4' else 'axone_all_spans_local_m4_evaluation_analysis',
        case_id=name,analysis_complete=True,native_execution_verified=True,classification_evaluated=True,
        classifier_accepted_before_test=False,diagnostic_evaluation=True,native_manifest_sha256='2'*64,
        calibration=dict(state='NoMeasuredGap',confirmed=False,threshold=1.),actual_windows=283,actual_evaluation_windows=283,
        actual_samples=283*30001,independent_counts=dict(TP=0,FN=1,FP=0,TN=256),historical_counts=dict(TP=0,FN=1,FP=0,TN=7))
    locked = dict(classifier_accepted_before_test=False,diagnostic_evaluation=True,threshold=1.)
    return a.direct_row(binding,analysis,locked)


def composite(name,ordinal):
    # Deliberately synthetic partitions: they cannot pass handoff(), which
    # re-derives every actual prefix/tail and checks the sealed source files.
    original = 231 if ordinal==9 else 228
    row = a.common(name,'retained_composite')
    outcome = dict(case_id=name,evidence_kind='retained_composite',original_root_commit=a.legacy.ORIGINAL,
        continuation_root_commit=a.legacy.TAIL,original_native_execution_verified=False,composite_native_execution_verified=False,
        new_tail_native_execution_verified=True,original_runtime_uncertainty_preserved=True,classifier_accepted_before_test=False,
        actual_windows=283,actual_samples=283*30001,calibration=dict(state='NoMeasuredGap',confirmed=False,threshold=1.),
        independent_counts=dict(TP=0,FN=1,FP=0,TN=256),historical_counts=dict(TP=0,FN=1,FP=0,TN=7),
        quantities=dict(original_windows=original,new_windows=283-original),references={key:pointer(key) for key in a.REFS})
    row.update(retained_outcome=outcome,complete_numeric_observations=True,original_native_execution_verified=False,
        original_runtime_uncertainty_preserved=True,classifier_accepted_before_test=False,diagnostic_evaluation=True,
        **{key:copy.deepcopy(outcome[key]) for key in ('actual_windows','actual_samples','calibration','independent_counts','historical_counts')})
    a.row_shape(row);return row


def terminal():
    plan = copy.deepcopy(scheduling_fixture.PLAN);rows = []
    for group in plan['groups']:
        ordinal = group['group_ordinal'];node = group['initial_node'] or 'AQUA3060'
        row = dict(group_ordinal=ordinal,execution_node=node,condition_ids=copy.deepcopy(group['condition_ids']),phase='complete')
        if ordinal==6:
            row.update(phase='technical_closed',technical_closure_reference=scheduling_fixture.reference(),
                technical_closure_evidence=technical_fixture.closure(6,'AQUA3060'),technical_closure_owned_job=scheduling_fixture.job())
        rows.append(row)
    queue = dict(kind='axone_peer_main_dynamic_queue',groups=rows,finished=True,execution_complete=True,complete=False,
        scientific_matrix_complete=False,phase='execution_queue_exhausted_full_numeric_completion_separate',
        authority_implementation_commit=a.AUTHORITY,queue_source_commit=a.legacy.QUEUE_SOURCE,compiled_root_commit=a.legacy.MAIN,
        scientific_producer_root=a.legacy.SCIENCE_PRODUCER,models_executed_by_authority=False,training_repeated=False,
        original_g00_repeated=False,native_retries_allowed=False,original_runtime_uncertainty_preserved=True,reader_jobs={})
    identity = dict(pid=10720,creation_filetime='134411169634910052')
    job = dict(kind='axone_windows_owned_worker_result',schema_version=1,ownership_scope='bound_windows_worker_job',
        execution='process_error',validity='valid',returncode=1,all_processes_closed=True,descendants_terminated=False,
        process_times=dict(creation_filetime=identity['creation_filetime'],exit_filetime='134411169634910053'))
    owner = dict(kind='axone_closed_reader319_runtime_owner',finished=True,complete=False,models_executed_by_owner=False,
        producer_root=a.AUTHORITY,owned_process=identity,owned_job=job)
    return queue,owner,plan


class AccountedCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(os.environ['AXONE_READER_SOURCE_ROOT'])
        folder = source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/retained-postcal-parent-states-v1'
        states = [json.loads((folder/(name+'.json')).read_bytes()) for name in postcal.states.CASES]
        main = a.legacy.universe();rows = []
        for name in sorted(a.expected_parents()):
            if name in main[:10]:rows.append(composite(name,main.index(name)))
            elif name in main[60:70]:rows.append(a.postcal_row(postcal.binding(postcal_fixture(states[main.index(name)-60]))))
            else:rows.append(direct(name))
        cls.fixture = a.catalogue(rows)

    def value(self):return copy.deepcopy(self.fixture)

    def partial(self,value):return next(r for r in value['parents'] if r['evidence_kind']=='retained_postcal_partial')

    def test_01_exact_original310_models_and_five_spans(self):
        self.assertEqual(a.expected_parents(),bindings.expected_parents())
        self.assertEqual({span:sum(r['span_ms']==span for r in self.fixture['parents']) for span in a.SPANS},{s:62 for s in a.SPANS})

    def test_02_all_four_evidence_classes_are_retained(self):
        result = a.inventory(self.fixture)
        self.assertEqual([result[k] for k in ('direct_main','direct_local','retained_composite','retained_postcal_partial')],[240,50,10,10])

    def test_03_accounting_does_not_claim_full_numeric_or_scientific_completion(self):
        for key in ('p6_full_numeric_completion','p7_matrix_admitted','p7_computations_executed','scientific_matrix_complete'):
            value = self.value();self.assertIs(value[key],False);value[key]=True
            with self.assertRaises(ValueError):a.inventory(value)

    def test_04_all_ten_partial_counts_and_original_statuses_remain(self):
        rows = [r for r in self.fixture['parents'] if r['evidence_kind']=='retained_postcal_partial']
        self.assertEqual([r['original_runtime_status'] for r in rows],['captured_failed']*9+['unknown'])
        self.assertTrue(all(r['actual_windows']+r['missing_windows']==283 for r in rows))

    def test_05_missing_duplicate_or_reordered_parent_refused(self):
        for mode in ('missing','duplicate','order'):
            value = self.value()
            if mode=='missing':value['parents'].pop()
            elif mode=='duplicate':value['parents'][-1]=value['parents'][0]
            else:value['parents'].reverse()
            with self.subTest(mode=mode),self.assertRaises(ValueError):a.inventory(value)

    def test_06_changed_family_frequency_span_or_M_refused(self):
        for key,setting in (('source_family','P5'),('frequency_hz',40000),('span_ms',50),('M',2)):
            value = self.value();value['parents'][0][key]=setting
            with self.subTest(key=key),self.assertRaises(ValueError):a.inventory(value)

    def test_07_partial_test_counts_are_unknown_not_zero(self):
        value = self.value();row = self.partial(value);self.assertIsNone(row['independent_counts'])
        row['independent_counts'] = dict(TP=0,FN=0,FP=0,TN=0)
        with self.assertRaises(ValueError):a.inventory(value)

    def test_08_partial_test_cannot_be_promoted(self):
        for key in ('complete_numeric_observations','original_native_execution_verified'):
            value = self.value();self.partial(value)[key]=True
            with self.subTest(key=key),self.assertRaises(ValueError):a.inventory(value)

    def test_09_unknown_case69_cannot_become_captured(self):
        value = self.value();row = next(r for r in value['parents'] if r.get('original_runtime_status')=='unknown')
        row['original_runtime_status']='captured_failed'
        with self.assertRaises(ValueError):a.inventory(value)

    def test_10_partial_classifier_cannot_be_accepted(self):
        value = self.value();self.partial(value).update(classifier_accepted_before_test=True,diagnostic_evaluation=False)
        with self.assertRaises(ValueError):a.inventory(value)

    def test_11_g00_unknown_runtime_not_promoted(self):
        value = self.value();row = value['parents'][0]
        row['calibration']['target_minimum_inside']=.005
        row['retained_outcome']['calibration']['target_minimum_inside']=.005
        a.inventory(value)  # Actual historical calibration contains extra measured bounds.
        value = self.value();value['parents'][0]['retained_outcome']['original_native_execution_verified']=True
        with self.assertRaises(ValueError):a.inventory(value)

    def test_12_g00_prefix_and_tail_partition_cannot_change(self):
        value = self.value();value['parents'][0]['retained_outcome']['quantities']['new_windows']+=1
        with self.assertRaises(ValueError):a.inventory(value)

    def test_13_new_reference_is_distinct_from_legacy_full260(self):
        value = dict(kind=a.REFERENCE,schema_version=1,parent_count=310,complete_numeric_parent_count=300,
            partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
            reader_producer_root='a'*40,pointer=pointer('catalogue'))
        a.reference_contract(value)
        with self.assertRaises(ValueError):a.legacy.reference_contract(value)

    def test_14_path_escape_or_boolean_schema_refused(self):
        value = dict(kind=a.REFERENCE,schema_version=True,parent_count=310,complete_numeric_parent_count=300,
            partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
            reader_producer_root='a'*40,pointer=pointer('catalogue'))
        with self.assertRaises(ValueError):a.reference_contract(value)
        with self.assertRaises(ValueError):a.pointer_shape(dict(pointer('x'),archive_relative='Seals/../x/pointer.archive.json'))

    def test_15_negative_direct_outcomes_remain_complete_data(self):
        rows = [r for r in self.fixture['parents'] if r['evidence_kind']=='direct_local']
        self.assertEqual(len(rows),50);self.assertTrue(all(r['complete_numeric_observations'] for r in rows))
        self.assertTrue(all(not r['classifier_accepted_before_test'] for r in rows))

    def test_16_nonfinite_or_boolean_threshold_refused(self):
        for setting in (float('nan'),True):
            value = self.value();value['parents'][-1]['calibration']['threshold']=setting
            with self.subTest(value=setting),self.assertRaises(ValueError):a.inventory(value)

    def test_17_exhausted_queue_shape_preserves_negative_owner(self):
        result = a.terminal_queue(*terminal())
        self.assertFalse(result['full_numeric_completion']);self.assertEqual(result['authority_original_returncode'],1)

    def test_18_live_queue_or_invented_scientific_completion_refused(self):
        for key,setting in (('finished',False),('execution_complete',False),('complete',True),('scientific_matrix_complete',True)):
            values = terminal();values[0][key]=setting
            with self.subTest(key=key),self.assertRaises(ValueError):a.terminal_queue(*values)

    def test_19_forced_open_or_different_owner_refused(self):
        for key,setting in (('descendants_terminated',True),('all_processes_closed',False),('returncode',0)):
            values = terminal();values[1]['owned_job'][key]=setting
            with self.subTest(key=key),self.assertRaises(ValueError):a.terminal_queue(*values)

    def test_20_other_technical_group_or_promoted_g06_refused(self):
        for ordinal,phase in ((6,'complete'),(7,'review')):
            values = terminal();values[0]['groups'][ordinal-1]['phase']=phase
            with self.subTest(ordinal=ordinal),self.assertRaises(ValueError):a.terminal_queue(*values)


if __name__ == '__main__':unittest.main()
