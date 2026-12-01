"""Server-only checks; synthetic matchings are arithmetic, never model evidence."""
from copy import deepcopy
from itertools import combinations
import os
from pathlib import Path
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import conduction_envelope_audit as a
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner import run_conduction_native_group as g

def brute(inputs,outputs,maximum):
    def paths(i,start):
        if i==len(inputs):return {()}
        result=paths(i+1,start)
        for j in range(start,len(outputs)):
            if 0<=outputs[j]-inputs[i]<=maximum:
                result|={((i,j),)+tail for tail in paths(i+1,j+1)}
        return result
    all_paths=paths(0,0);best=max(map(len,all_paths));optimal=[v for v in all_paths if len(v)==best]
    out=[sorted({j for v in optimal for ii,j in v if ii==i}) for i in range(len(inputs))]
    ins=[sorted({i for v in optimal for i,jj in v if jj==j}) for j in range(len(outputs))]
    um_in=[any(all(ii!=i for ii,j in v) for v in optimal) for i in range(len(inputs))]
    um_out=[any(all(jj!=j for i,jj in v) for v in optimal) for j in range(len(outputs))]
    certain=set.intersection(*(set(v) for v in optimal))
    ambiguous=len(optimal)>1
    return dict(maximum_matched=best,possible_inputs=ins,possible_outputs=out,input_can_be_unmatched=um_in,
        output_can_be_unmatched=um_out,certain_pairs=[dict(input=i,output=j,lag_ticks=outputs[j]-inputs[i]) for i,j in sorted(certain)],
        ambiguous=ambiguous,complete_one_to_one=best==len(inputs)==len(outputs) and not ambiguous,
        minimum_lag_ticks=0,maximum_lag_ticks=maximum)

class ConductionGroups(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime as r
        root=Path(os.environ['AXONE_CONDUCTION_SOURCE_ROOT'])
        cls.ids=sorted(v['id'] for v in r.e.cases(root));cls.recipe=dict(bound_condition_ids=cls.ids)
    def test_independent_dynamic_program_matches_exhaustive_enumeration(self):
        vectors=[list(v) for n in range(4) for v in combinations(range(5),n)]
        for inputs in vectors[1:]:
            for outputs in vectors:
                for maximum in (0,1,3):self.assertEqual(a.association(inputs,outputs,maximum),brute(inputs,outputs,maximum))
    def test_missing_outputs_remain_valid_negative_matching(self):
        value=a.association([10,20],[],5)
        self.assertEqual(value['maximum_matched'],0);self.assertEqual(value['input_can_be_unmatched'],[True,True])
        self.assertFalse(value['ambiguous']);self.assertFalse(value['complete_one_to_one'])
    def test_extra_output_is_not_silently_discarded(self):
        value=a.association([10],[12,14],5)
        self.assertTrue(value['ambiguous']);self.assertFalse(value['complete_one_to_one'])
    def test_outputs_before_source_cannot_match(self):
        self.assertEqual(a.association([10],[9],100)['maximum_matched'],0)
    def test_boundaries_are_inclusive(self):
        self.assertTrue(a.association([10],[15],5)['complete_one_to_one'])
        self.assertFalse(a.association([10],[16],5)['complete_one_to_one'])
    def test_duplicate_source_events_are_refused(self):
        with self.assertRaisesRegex(RuntimeError,'assignment_order'):a.association([10,10],[11],5)
    def test_boolean_tick_is_refused(self):
        with self.assertRaisesRegex(RuntimeError,'assignment_order'):a.association([False],[11],5)
    def test_native_label_mutation_is_detected(self):
        inputs=[{'onset_tick':10}];outputs=[{'onset_tick':12}];native=a.association([10],[12],5)
        native['claim_scope']='Temporal association, not causal identification.'
        native['certain_pairs'][0]['lag_ticks']=1
        with self.assertRaisesRegex(RuntimeError,'disagrees_with_independent'):a.assignment(native,inputs,outputs,5,20000)
    def test_native_scope_is_checked_along_with_all_matching_fields(self):
        native=dict(a.association([10],[12],5),claim_scope='Temporal association, not causal identification.')
        result=a.assignment(native,[{'onset_tick':10}],[{'onset_tick':12}],5,20000)
        self.assertTrue(result['complete_one_to_one']);self.assertEqual(result['certain_lags_s'],[.0001])
    def test_causal_claim_cannot_replace_temporal_scope(self):
        native=dict(a.association([10],[12],5),claim_scope='causal identity')
        with self.assertRaisesRegex(RuntimeError,'disagrees_with_independent'):
            a.assignment(native,[{'onset_tick':10}],[{'onset_tick':12}],5,20000)
    def test_primary_group_id_is_order_invariant(self):
        ids=self.ids[:10]
        self.assertEqual(g.group_identity('a'*40,ids,self.recipe),g.group_identity('a'*40,list(reversed(ids)),self.recipe))
    def test_last_eight_has_its_own_primary_group(self):
        self.assertNotEqual(g.group_identity('a'*40,self.ids[-8:],self.recipe),g.group_identity('a'*40,self.ids[:10],self.recipe))
    def test_shifted_group_cannot_repeat_already_assigned_conditions(self):
        with self.assertRaisesRegex(RuntimeError,'declared_batch'):g.group_identity('a'*40,self.ids[1:11],self.recipe)
    def test_guard_records_metadata_threshold(self):self.assertEqual(x.guard_reason(x.META-x.MARGIN,100*x.GIB,64*x.GIB),'conduction_metadata_threshold')
    def test_guard_keeps_minimum_free_space(self):self.assertEqual(x.guard_reason(0,63*x.GIB,64*x.GIB),'conduction_minimum_free_disk')
    def test_guard_allows_space_at_declared_minimum(self):self.assertIsNone(x.guard_reason(0,64*x.GIB,64*x.GIB))
    def rows(self):
        rows=[]
        for i in range(156):
            for j in range(3):rows.append(dict(id=f'g{i}_r{j}',cold_repeat_group='g'+str(i),cold_repeat_index=j,
                capture_valid=True,csv_sha256='a'*64,association={'complete_one_to_one':True}))
        return rows
    def test_repeat_summary_requires_all_468(self):
        with self.assertRaisesRegex(RuntimeError,'full_inventory'):a.repeat_summary(self.rows()[:-1])
    def test_matching_counts_do_not_replace_exact_repeat_waveforms(self):
        rows=self.rows();rows[0]['csv_sha256']='b'*64
        result=a.repeat_summary(rows);self.assertEqual(result['deterministic_repeat_groups_equal'],155)
        self.assertEqual(result['complete_conduction_conditions'],468)
    def test_valid_conduction_loss_is_not_a_capture_failure(self):
        rows=self.rows();rows[0]['association']['complete_one_to_one']=False
        result=a.repeat_summary(rows);self.assertEqual(result['valid_captures'],468);self.assertEqual(result['complete_conduction_conditions'],467)
    def test_incomplete_capture_cannot_be_promoted_by_two_good_repeats(self):
        rows=self.rows();rows[0]['capture_valid']=False
        result=a.repeat_summary(rows);self.assertEqual(result['valid_captures'],467);self.assertFalse(result['groups'][0]['all_captures_valid'])
    def test_repeats_are_not_pooled_as_independent_random_trials(self):self.assertFalse(a.repeat_summary(self.rows())['inferential_pooling_performed'])

if __name__=='__main__':unittest.main()
