"""Lock faults on 160 real declarations and source joins of two real Cal.

Synthetic lock entries and modified traces are only rejection fixtures.
No Test foil, new Native window or scientific model is executed here.
"""
from copy import deepcopy
import os
from pathlib import Path
import unittest

from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix
from Scripts.StructTrain.TimeLearner.dendr_variant_selection import propose
from Scripts.StructTrain.TimeLearner.dendr_evaluation_lock import required_primary_conditions,key,check,freeze,sources_for_Cal,frozen_entry
from Scripts.StructTrain.TimeLearner.dendr_evaluation import replay_fingerprint
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.native_evidence import load,EvidenceError
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext


class EvaluationLock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix=load_matrix(Path(os.environ['TIMELEARNER_DENDR2_SDK']))
        cls.required=required_primary_conditions(cls.matrix)
        cls.context=ArchiveContext(Path(os.environ['TIMELEARNER_DENDR2_PRIMARY_ROOT']),'dendr-timelearner2',
            '5cbbc5fc-e234-404b-939b-62ee332464f2','96685a22-e756-46c2-aa94-0072ba026f60','primary')
        cls.context.checked()

    def fixture(self):
        entries=[];records=[]
        for identity,c in sorted(self.required.items()):
            row=dict(condition_id=identity,frequency_hz=2000 if c['receiver_capacity_f']==1e-9 else 20000,
                training_physical_windows=1000 if c['variant'] in ('B','F') else 900,calibration_success=True,
                Cal_early_target_response=False,training_converged=True,training_result={'synthetic':identity+'/Train'},
                Cal_result={'synthetic':identity+'/Cal'},frozen_model={'synthetic':identity+'/model'},
                frozen_revision='a'*64,frozen_threshold=.1)
            sources=dict(training_terminal={'synthetic':identity+'/Train-terminal'},training_result=row['training_result'],
                Cal_terminal={'synthetic':identity+'/Cal-terminal'},Cal_result=row['Cal_result'],frozen_model=row['frozen_model'],
                phase_results={'synthetic':'not_a_real_phase_reference'})
            entries.append(dict(inventory_key=key(identity,row['frequency_hz']),sources=sources,selection_row=row,
                conditional_frequency_control=False,Cal_physical_windows=51,evaluation_wall_seconds_remaining=21000.,
                diagnostic_training=False,threshold_frozen=True,model_bytes_frozen=True,Test_launched=False))
            if c['variant']!='B':records.append(row)
        proposal=propose(self.matrix,records)
        lock=dict(kind='dendr_timelearner2_preTest_model_lock',schema_version=1,
            proposal_reference={'synthetic':'proposal'},proposal_sha256=proposal['sha256'],
            required_primary_comparison_models=160,locked_model_count=160,inventory=entries,
            all_comparison_sources_joined=True,threshold_or_frequency_selection_from_Test=False,
            Test_launched=False,scientific_trains=0,scientific_verdict=None)
        self.seal(lock);return lock,proposal

    def seal(self,value):value['sha256']=digest({k:v for k,v in value.items() if k!='sha256'})

    def checked(self,lock,proposal):
        r=proposal['records'][0]
        return check(lock,proposal,identity=r['condition_id'],frequency=r['frequency_hz'],
            Cal_result=r['Cal_result'],frozen_model=r['frozen_model'])

    def test_exact_160_B_F_F1_F5_models_are_required(self):
        lock,proposal=self.fixture()
        self.assertEqual(len(self.required),160)
        self.assertTrue(self.checked(lock,proposal)['model_bytes_frozen'])

    def test_unrelated_model_cannot_replace_a_missing_B_baseline(self):
        lock,proposal=self.fixture();entry=next(e for e in lock['inventory'] if e['selection_row']['condition_id'].endswith('_b'))
        entry['inventory_key']='synthetic_other_model-f2000';self.seal(lock)
        with self.assertRaisesRegex(EvidenceError,'missing_B_comparison'):self.checked(lock,proposal)

    def test_model_threshold_and_Cal_cannot_change_after_lock(self):
        for fault in ('model','threshold','Cal'):
            lock,proposal=self.fixture();wanted=proposal['records'][0]
            entry=next(e for e in lock['inventory'] if e['selection_row']['condition_id']==wanted['condition_id'])
            # Keep proposal independent, as with distinct immutable CAS objects.
            entry['selection_row']=deepcopy(entry['selection_row'])
            if fault=='model':entry['sources']['frozen_model']={'synthetic':'changed'}
            elif fault=='threshold':entry['selection_row']['frozen_threshold']=.2
            else:entry['sources']['Cal_result']={'synthetic':'changed'}
            self.seal(lock)
            with self.assertRaises(EvidenceError):self.checked(lock,proposal)

    def test_changed_proposal_or_Test_based_choice_is_rejected(self):
        for fault in ('proposal','Test'):
            lock,proposal=self.fixture()
            if fault=='proposal':proposal['selected_variant']='F5';self.seal(proposal)
            else:lock['threshold_or_frequency_selection_from_Test']=True;self.seal(lock)
            with self.assertRaises(EvidenceError):self.checked(lock,proposal)

    def test_duplicate_or_incomplete_inventory_is_rejected(self):
        for fault in ('duplicate','missing'):
            lock,proposal=self.fixture()
            if fault=='duplicate':lock['inventory'][-1]=deepcopy(lock['inventory'][0])
            else:lock['inventory'].pop()
            self.seal(lock)
            with self.assertRaisesRegex(EvidenceError,'inventory_count'):self.checked(lock,proposal)

    def test_frequency_control_cannot_replace_primary_comparison_model(self):
        lock,proposal=self.fixture();wanted=proposal['records'][0]
        next(e for e in lock['inventory'] if e['selection_row']['condition_id']==wanted['condition_id'])['conditional_frequency_control']=True
        self.seal(lock)
        with self.assertRaisesRegex(EvidenceError,'comparison_model_changed'):self.checked(lock,proposal)
        with self.assertRaises(EvidenceError):key(wanted['condition_id'],2000.)

    def test_two_actual_completed_Cal_sources_remain_negative_without_recalculation(self):
        jobs=(('calibration-classic-ns-c1000pf-f2000-20261210-a1',312),
            ('cal-dtl2_classic_span480_c1000pf_rs_canonical_b2048_f-f2000-20261210-a2',192))
        for job,windows in jobs:
            entry=frozen_entry(self.context,sources_for_Cal(self.context,job))
            self.assertEqual(entry['Cal_physical_windows'],17)
            self.assertEqual(entry['selection_row']['training_physical_windows'],windows)
            self.assertFalse(entry['selection_row']['calibration_success'] or entry['Test_launched'])
            self.assertFalse(entry['conditional_frequency_control'])

    def test_one_real_Cal_cannot_create_global_lock(self):
        sources=sources_for_Cal(self.context,'calibration-classic-ns-c1000pf-f2000-20261210-a1')
        with self.assertRaisesRegex(EvidenceError,'complete_comparison_inventory_required'):
            freeze(self.context,self.matrix,{'synthetic':'not_resolved'},[sources])

    def actual_Cal_target(self):
        return load(self.context.checked()/'historical-input-cache/calibration-classic-ns-c1000pf-f2000-20261210-a1/'
            'controller/cases/characterisation/native/trial-0.json')

    def test_full_replay_fingerprint_ignores_only_global_time_origin(self):
        first=self.actual_Cal_target();shifted=deepcopy(first)
        for field in ('begin','end'):shifted[field]+=2.
        for field in ('stimulus_times','spike_times'):shifted[field]=[t+2. for t in shifted[field]]
        for sample in shifted['samples']:
            sample['time']+=2.
            for field in ('stimulus_history','spike_history'):sample[field]=[t+2. for t in sample[field]]
        self.assertEqual(replay_fingerprint(first),replay_fingerprint(shifted))

    def test_changed_LT_trace_or_off_grid_sample_is_not_identical_replay(self):
        first=self.actual_Cal_target();changed=deepcopy(first);changed['samples'][10]['lt_potential']+=1e-8
        self.assertNotEqual(replay_fingerprint(first),replay_fingerprint(changed))
        changed['samples'][10]['time']+=.0002
        with self.assertRaisesRegex(EvidenceError,'off_grid'):replay_fingerprint(changed)


if __name__=='__main__':unittest.main()
