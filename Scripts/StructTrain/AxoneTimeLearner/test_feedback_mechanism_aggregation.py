"""Synthetic aggregation checks do not attest a model or its source archives."""
from copy import deepcopy
import importlib.util
import os
from pathlib import Path
import socket
import sys
import unittest

SOURCE=Path(os.environ['AXONE_MECHANISM_SOURCE_ROOT']).resolve(strict=True)
sys.path.insert(0,str(SOURCE));sys.path.insert(0,str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'))
path=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Aggregate-Server15LocalFeedbackMechanism.py'
spec=importlib.util.spec_from_file_location('feedback_join',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def fixtures():
    reports=[]
    for spans in ((25,50,100),(200,),(480,)):
        rows=[]
        for span in spans:
            for state in ('uniform','hetero'):
                for mode in ('teacher_plastic','teacher_frozen','activity_plastic','activity_frozen'):
                    initial=[40,40,40,40] if state=='uniform' else [100,140,220,40];activity=mode.startswith('activity')
                    rows.append(dict(id=f'span{span}_{state}_{mode}',span_ms=span,learning_presentations=120,
                        method='receiver_activity' if activity else 'physical_teacher',plasticity_enabled=mode.endswith('plastic'),
                        initial_ticks=initial,final_ticks=list(initial),new_model_executed=False,classification_evaluated=False,
                        no_learning_feedback_edges=activity,all_event_updates_zero=True,actual_delay_change_windows=0,clipped_path_occurrences=0,
                        paths=[dict(arrival_edges=480,feedback_edges=0 if activity else 120,sum_event_updates_s=0.) for _ in range(4)]))
        reports.append(dict(kind=module.KIND,analysis_complete=True,models_executed=False,raw_waveforms_reaudited=False,
            classification_evaluated=False,threshold_bootstrap_cause_isolated=False,conditions=rows))
    return reports

class FeedbackJoin(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.reports=fixtures()
    def test_exact_forty_outcomes_and_learning_window_arithmetic(self):
        result=module.combine(self.reports)
        self.assertEqual(result['condition_count'],40);self.assertEqual(result['learning_windows'],4800)
        self.assertEqual(result['activity_summary']['conditions'],20);self.assertEqual(result['activity_summary']['learning_windows'],2400)
        self.assertFalse(result['inferential_pooling_performed'])
    def test_missing_outcome_cannot_be_filled_from_another_span(self):
        self.reports[-1]['conditions'].pop()
        with self.assertRaisesRegex(RuntimeError,'all_forty'):module.combine(self.reports)
    def test_duplicate_cannot_fill_forty(self):
        self.reports[-1]['conditions'][-1]=deepcopy(self.reports[-1]['conditions'][0])
        with self.assertRaisesRegex(RuntimeError,'all_forty'):module.combine(self.reports)
    def test_journal_summary_cannot_claim_classification(self):
        self.reports[0]['classification_evaluated']=True
        with self.assertRaisesRegex(RuntimeError,'journal_scope'):module.combine(self.reports)
    def test_wrong_duration_is_not_relabelled(self):
        self.reports[-1]['conditions'][0]['span_ms']=25
        with self.assertRaisesRegex(RuntimeError,'condition_scope'):module.combine(self.reports)
    def test_zero_feedback_claim_requires_zero_updates_and_delivered_edges(self):
        row=next(r for r in self.reports[0]['conditions'] if r['method']=='receiver_activity');row['paths'][0]['feedback_edges']=1
        with self.assertRaisesRegex(RuntimeError,'zero_feedback_invariant'):module.combine(self.reports)
    def test_frozen_parameter_change_cannot_be_aggregated(self):
        row=next(r for r in self.reports[0]['conditions'] if not r['plasticity_enabled']);row['final_ticks'][0]+=1
        with self.assertRaisesRegex(RuntimeError,'frozen_changed'):module.combine(self.reports)
    def test_reference_parameter_change_cannot_be_aggregated(self):
        self.reports[0]['conditions'][0]['final_ticks'][3]+=1
        with self.assertRaisesRegex(RuntimeError,'frozen_changed'):module.combine(self.reports)
    def test_join_does_not_mutate_source_rows(self):
        before=deepcopy(self.reports);result=module.combine(self.reports);result['conditions'][0]['final_ticks'][0]+=1
        self.assertEqual(self.reports,before)

if __name__=='__main__':unittest.main()
