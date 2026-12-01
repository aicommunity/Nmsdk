"""Analytic trace identities, not native execution or training-success fixtures."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import local_feedback_mechanism as m

RULE={'trace_time_constant_s':.02,'learning_rate_s':.005,'desired_lead_s':.001,'declared_feedback_latency_s':.002}
def event(arrival_edge,feedback_edge,**state):
    before=dict(arrival=0.,arrival_age=0.,feedback=0.,feedback_age=0.);before.update(state)
    lead=.15
    delta=.005*((before['arrival_age']-lead*before['arrival'] if feedback_edge else 0.)-
        (before['feedback_age']+lead*before['feedback'] if arrival_edge else 0.)-(lead if arrival_edge and feedback_edge else 0.))
    return {'arrival_edge':arrival_edge,'feedback_edge':feedback_edge,'before':before,'delay_increment_s':delta}

class LocalFeedbackMechanism(unittest.TestCase):
    def test_arrival_without_any_feedback_trace_has_exact_zero_update(self):
        value=event(True,False,arrival=3.,arrival_age=2.)
        self.assertEqual(m.event_terms(value,RULE),{'feedback_triggered_s':0.,'arrival_triggered_s':0.,'coincident_s':0.})
    def test_feedback_after_one_trace_time_constant_has_positive_term(self):
        e=math.exp(-1);terms=m.event_terms(event(False,True,arrival=e,arrival_age=e),RULE)
        self.assertAlmostEqual(terms['feedback_triggered_s'],.005*.85*e)
        self.assertGreater(terms['feedback_triggered_s'],0.)
    def test_arrival_after_feedback_has_negative_term(self):
        e=math.exp(-1);terms=m.event_terms(event(True,False,feedback=e,feedback_age=e),RULE)
        self.assertAlmostEqual(terms['arrival_triggered_s'],-.005*1.15*e)
    def test_coincident_edges_include_the_separate_negative_term(self):
        self.assertAlmostEqual(m.event_terms(event(True,True),RULE)['coincident_s'],-.00075)
    def test_false_recorded_increment_is_rejected(self):
        value=event(True,False);value['delay_increment_s']=.001
        with self.assertRaisesRegex(ValueError,'not_trace_derived'):m.event_terms(value,RULE)
    def test_same_traces_and_parameters_give_identical_path_updates(self):
        value=event(False,True,arrival=.7,arrival_age=.8)
        self.assertEqual(m.event_terms(value,RULE),m.event_terms(deepcopy(value),deepcopy(RULE)))
    def test_negative_trace_state_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'trace_state'):m.event_terms(event(True,False,feedback=-1.),RULE)
    def test_silent_ticks_cannot_be_fabricated_as_events(self):
        with self.assertRaisesRegex(ValueError,'event_flags'):m.event_terms(event(False,False),RULE)

if __name__=='__main__':unittest.main()
