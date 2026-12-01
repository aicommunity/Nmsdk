"""Explain audited local updates from complete event/edit journals; no simulation."""
from __future__ import annotations
import math

def need(value,reason):
    if not value:raise ValueError('local_mechanism_'+reason)

def near(actual,expected,reason):
    need(math.isfinite(actual) and math.isfinite(expected) and math.isclose(actual,expected,rel_tol=3e-11,abs_tol=2e-13),reason)

def event_terms(event,rule):
    before=event['before'];arrival=event['arrival_edge'];feedback=event['feedback_edge']
    need(type(arrival) is bool and type(feedback) is bool and (arrival or feedback),'event_flags')
    tau=rule['trace_time_constant_s'];eta=rule['learning_rate_s']
    need(math.isfinite(tau) and tau>0 and math.isfinite(eta) and eta>=0,'rule_parameters')
    lead=(rule['desired_lead_s']+rule['declared_feedback_latency_s'])/tau
    need(math.isfinite(lead) and lead>=0 and all(math.isfinite(before[k]) and before[k]>=0 for k in
        ('arrival','arrival_age','feedback','feedback_age')),'trace_state')
    terms={'feedback_triggered_s':eta*(before['arrival_age']-lead*before['arrival']) if feedback else 0.,
        'arrival_triggered_s':-eta*(before['feedback_age']+lead*before['feedback']) if arrival else 0.,
        'coincident_s':-eta*lead if arrival and feedback else 0.}
    near(math.fsum(terms.values()),event['delay_increment_s'],'event_update_not_trace_derived')
    return terms

def analyze_report(report,case,initial,final):
    need(report['kind']=='axone_local_training_attempt' and case['method'] in ('physical_teacher','receiver_activity') and
        report['plasticity_enabled'] is case['plasticity_enabled'] and report['rule_input_policy']=='actual_terminal_and_delivered_feedback_edges_only' and
        report['trace_reset_policy']=='fresh_traces_per_reset_presentation_fractional_delay_retained','report_scope')
    learning=[r for r in report['journal'] if r['kind']=='presentation' and r['purpose']=='LocalPlasticity']
    edits=report['edit_journal'];rules=report['rules']
    need(len(rules)==4 and len(initial)==len(final)==4 and len(learning)==len(edits)==report['learning_presentations'] and learning,'learning_inventory')
    counts=[{'arrival_edges':0,'feedback_edges':0,'coincident_edges':0,'positive_event_updates':0,'negative_event_updates':0,
        'positive_event_sum_s':0.,'negative_event_sum_s':0.,
        'feedback_triggered_s':0.,'arrival_triggered_s':0.,'coincident_s':0.,'sum_event_updates_s':0.} for _ in range(4)]
    curves=[];last=list(initial);symmetry=initial[0]==initial[1]==initial[2]
    proposed_windows=changed_windows=clipped=0;feedback_free_windows=0
    for number,(entry,edit) in enumerate(zip(learning,edits),1):
        need(edit['learning_presentation']==number and edit['before_ticks']==last,'actual_edit_sequence')
        sums=[[] for _ in range(4)];path_feedback=[0]*4
        for event in entry['local_events']:
            path=event['path'];need(type(path) is int and 0<=path<4,'event_path')
            terms=event_terms(event,rules[path]);delta=event['delay_increment_s'];sums[path].append(delta);c=counts[path]
            c['arrival_edges']+=int(event['arrival_edge']);c['feedback_edges']+=int(event['feedback_edge'])
            c['coincident_edges']+=int(event['arrival_edge'] and event['feedback_edge']);path_feedback[path]+=int(event['feedback_edge'])
            c['positive_event_updates']+=int(delta>0);c['negative_event_updates']+=int(delta<0)
            if delta>0:c['positive_event_sum_s']+=delta
            if delta<0:c['negative_event_sum_s']+=delta
            for name,value in terms.items():c[name]+=value
            c['sum_event_updates_s']+=delta
        increments=[math.fsum(values) for values in sums]
        for actual,expected in zip(edit['increments_s'],increments):near(actual,expected,'batch_not_sum_of_events')
        if not any(path_feedback):
            feedback_free_windows+=1
            need(all(e['before']['feedback']==e['before']['feedback_age']==e['delay_increment_s']==0. for e in entry['local_events']),
                 'feedback_free_window_has_nonzero_feedback_trace_or_update')
        need(edit['after_ticks'][3]==initial[3],'reference_path_was_edited')
        if not case['plasticity_enabled']:need(edit['after_ticks']==last,'frozen_control_changed')
        symmetry=symmetry and increments[0]==increments[1]==increments[2] and edit['after_ticks'][0]==edit['after_ticks'][1]==edit['after_ticks'][2]
        proposed_windows+=int(edit['proposed_ticks']!=last);changed_windows+=int(edit['after_ticks']!=last);clipped+=len(edit['clipped_paths'])
        curves.append({'learning_presentation':number,'before_ticks':list(last),'proposed_ticks':edit['proposed_ticks'],
            'after_ticks':edit['after_ticks'],'increments_s':edit['increments_s'],'feedback_edges':path_feedback})
        last=list(edit['after_ticks'])
    need(last==final,'final_readback_changed')
    for c in counts:
        near(c['positive_event_sum_s']+c['negative_event_sum_s'],c['sum_event_updates_s'],'signed_event_totals')
        near(c['feedback_triggered_s']+c['arrival_triggered_s']+c['coincident_s'],c['sum_event_updates_s'],'three_term_totals')
    no_feedback=sum(c['feedback_edges'] for c in counts)==0
    zero_updates=all(c['positive_event_updates']==c['negative_event_updates']==0 for c in counts)
    if no_feedback:need(zero_updates and last==initial,'no_feedback_zero_update_invariant')
    return {'id':case['id'],'span_ms':case['span_ms'],'method':case['method'],'plasticity_enabled':case['plasticity_enabled'],
        'initial_ticks':initial,'final_ticks':final,'learning_presentations':len(learning),'state':report['state'],
        'paths':counts,'feedback_free_learning_windows':feedback_free_windows,'no_learning_feedback_edges':no_feedback,
        'all_event_updates_zero':zero_updates,'proposed_nonzero_update_windows':proposed_windows,'actual_delay_change_windows':changed_windows,
        'clipped_path_occurrences':clipped,'initial_first_three_spread_ticks':max(initial[:3])-min(initial[:3]),
        'final_first_three_spread_ticks':max(final[:3])-min(final[:3]),'three_path_update_symmetry_preserved':symmetry,
        'reference_path_increment_is_not_applied':True,'new_model_executed':False,'classification_evaluated':False},curves
