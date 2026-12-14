"""Read every delivered feedback sample and actual local-rule edge of P8.

No simulation, ordinal routing or teacher inferred from target labels. The
teacher or receiver signal is a separate measured stream. Frozen plasticity
still has measured edges/increments; accepting or applying edits is separate.
"""
import csv
from collections import deque
import itertools
import math
from pathlib import Path
import re

from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
from p8_scientific_dense_reading import Events


def need(condition,reason):
    if not condition:raise ValueError('p8_local_feedback_'+reason)


def near(actual,expected,reason):
    need(type(actual) in (float,int) and math.isfinite(actual) and
        math.isclose(actual,expected,rel_tol=3e-11,abs_tol=2e-13),reason)


def parameters(rules):
    fields={'trace_time_constant_s','learning_rate_s','desired_lead_s','declared_feedback_latency_s'}
    need(type(rules) is list and len(rules)==4,'four_explicit_local_rules')
    for row in rules:
        need(type(row) is dict and set(row)==fields and all(type(v) in (int,float) and math.isfinite(v) for v in row.values()) and
            row['trace_time_constant_s']>0 and all(row[k]>=0 for k in fields-{'trace_time_constant_s'}) and
            math.isfinite((row['desired_lead_s']+row['declared_feedback_latency_s'])/row['trace_time_constant_s']),
            'finite_local_rule_parameters')


def read_feedback_window(root,reference,receiver_ids,actor_id,*,mode,teacher_events,rules,event_journal,
                         plastic_phase,feedback_delay_ticks=40,allow_unrecorded_terminal_events=False):
    need(type(receiver_ids) is list and 1<=len(receiver_ids)<=16 and len(set(receiver_ids))==len(receiver_ids) and
        all(type(r) is str and re.fullmatch('[A-Za-z0-9_]+',r) for r in receiver_ids) and actor_id in receiver_ids,'known_physical_actor')
    need(mode in ('physical_teacher','receiver_activity') and type(plastic_phase) is bool and
        type(feedback_delay_ticks) is int and 0<=feedback_delay_ticks<=30000,'declared_feedback_profile')
    need(type(allow_unrecorded_terminal_events) is bool and
        ((type(event_journal) is list and len(event_journal)<=4*30001 and (plastic_phase or event_journal==[]) and
          not allow_unrecorded_terminal_events) or
         (event_journal is None and plastic_phase and allow_unrecorded_terminal_events)),
        'bounded_phase_journal_or_explicit_unrecorded_terminal_events')
    need((mode=='receiver_activity' and teacher_events is None) or (mode=='physical_teacher' and type(teacher_events) is dict and
        set(teacher_events)=={'rising','falling'} and len(teacher_events['rising'])==len(teacher_events['falling'])==1 and
        all(type(v) is int for v in teacher_events['rising']+teacher_events['falling']) and
        0<teacher_events['rising'][0]<teacher_events['falling'][0]<=30000),'explicit_teacher_events_or_measured_self_feedback')
    parameters(rules);need(reference['samples']==30001 and set(reference)=={'samples','dense','feedback'},'complete_two_stream_window')
    header=['tick','time','source']
    for rid in receiver_ids:
        header += [rid+'_terminal'+str(i) for i in range(4)]+[rid+'_soma'+str(i) for i in range(4)]
        header += [rid+'_lt_input',rid+'_output',rid+'_lt_output',rid+'_lt_potential']
    feedback_header=['tick','time','feedback_origin','feedback0','feedback1','feedback2','feedback3']
    readers=[FramedArtifactReader(Path(root)/reference[key]['path'],reference[key]) for key in ('dense','feedback')]
    streams=[csv.reader(v.lines()) for v in readers]
    need([next(v,None) for v in streams]==[header,feedback_header],'exact_dense_and_feedback_headers')
    base=3+12*receiver_ids.index(actor_id);states=None;arrival_high=[False]*4;feedback_high=[False]*4
    increments=[0.]*4;history=deque(maxlen=feedback_delay_ticks+1);origin_events=Events();event_count=0;rows=0;first=None;last=None
    sentinel=object()
    for physical,feedback in itertools.zip_longest(*streams,fillvalue=sentinel):
        need(physical is not sentinel and feedback is not sentinel and rows<=30000 and
            len(physical)==len(header) and len(feedback)==7,'paired_full_shape')
        core=[float(v) for v in physical];back=[float(v) for v in feedback]
        need(all(math.isfinite(v) for v in core+back) and core[0]==back[0]==rows and core[1]==back[1],'paired_numeric_tick_and_exact_clock')
        time=core[1]
        if first is None:
            first=time;need(first>=0,'nonnegative_clock');states=[dict(time=time,arrival=0.,arrival_age=0.,feedback=0.,feedback_age=0.) for _ in range(4)]
        near(time,first+rows/20000,'complete_20kHz_clock');need(last is None or time>last,'strictly_increasing_time')
        need(all(v in (0.,1.) for v in back[2:]),'binary_physical_feedback_stream')
        if mode=='receiver_activity':need(back[2]==core[base+9],'origin_is_actual_receiver_output_each_tick')
        origin_events.observe(rows,back[2]);history.append(back[2]);expected=history[0] if rows>=feedback_delay_ticks else 0.
        need(all(v==expected for v in back[3:]),'every_delivered_sample_is_declared_delay_of_actual_origin')
        for i,p in enumerate(rules):
            a,b=core[base+i]>.5,back[3+i]>.5;arrival=a and not arrival_high[i];delivered=b and not feedback_high[i]
            arrival_high[i],feedback_high[i]=a,b
            if not plastic_phase or not (arrival or delivered):continue
            state=states[i];age=(time-state['time'])/p['trace_time_constant_s'];decay=math.exp(-age)
            if decay==0:before=dict(time=time,arrival=0.,arrival_age=0.,feedback=0.,feedback_age=0.)
            else:before=dict(time=time,arrival=state['arrival']*decay,arrival_age=(state['arrival_age']+state['arrival']*age)*decay,
                feedback=state['feedback']*decay,feedback_age=(state['feedback_age']+state['feedback']*age)*decay)
            lead=(p['desired_lead_s']+p['declared_feedback_latency_s'])/p['trace_time_constant_s']
            delta=p['learning_rate_s']*((before['arrival_age']-lead*before['arrival'] if delivered else 0.)-
                (before['feedback_age']+lead*before['feedback'] if arrival else 0.)-(lead if arrival and delivered else 0.))
            need(math.isfinite(delta),'finite_measured_local_increment');after=dict(before)
            after['arrival']+=int(arrival);after['feedback']+=int(delivered);states[i]=after;increments[i]+=delta
            event_count+=1
            if event_journal is None:continue
            need(event_count<=len(event_journal),'no_omitted_measured_event');saved=event_journal[event_count-1]
            need(set(saved)=={'tick','time','path','arrival_edge','feedback_edge','before','after','delay_increment_s'} and
                type(saved['tick']) is type(saved['path']) is int and saved['tick']==rows and saved['path']==i and
                saved['arrival_edge'] is arrival and saved['feedback_edge'] is delivered,'actual_local_edge_inventory')
            near(saved['time'],time,'local_event_time');near(saved['delay_increment_s'],delta,'local_increment_from_measured_edges')
            for label,wanted in (('before',before),('after',after)):
                need(set(saved[label])==set(wanted),'all_eligibility_state_fields')
                for key,value in wanted.items():near(saved[label][key],value,'eligibility_state_from_actual_history')
        rows+=1;last=time
    need(rows==30001 and (event_journal is None or event_count==len(event_journal)),'complete_window_and_no_invented_journal_events')
    observed=origin_events.finish(rows)
    if mode=='physical_teacher':
        need([v['onset_tick'] for v in observed]==teacher_events['rising'] and [v['end_tick'] for v in observed]==teacher_events['falling'] and
            all(v['peak']==1 and not v['right_censored'] for v in observed),'actual_declared_ordinary_teacher_pulse')
    else:need(all(not v['right_censored'] for v in observed),'uncensored_actual_receiver_feedback')
    return dict(complete=True,samples=rows,dense_scalars=rows*len(header),feedback_scalars=rows*7,
        receiver_id=actor_id,mode=mode,plastic_phase=plastic_phase,feedback_delay_ticks=feedback_delay_ticks,
        actual_origin_events=observed,local_events=event_count,increments_s=increments,
        recorded_local_journal_attested=event_journal is not None,unrecorded_native_event_lists_invented=False,
        every_feedback_sample_checked=True,every_actual_local_edge_and_trace_state_checked=True,
        sparse_event_recurrence=True,mathematical_relative_tolerance=3e-11,mathematical_absolute_tolerance=2e-13,
        cross_host_binary64_equivalence_attested=False,delay_edit_application_attested=False,
        full_typed_feedback_context_attested=False,framed_verification=[v.verification() for v in readers],
        models_executed=False,whole_P8_training_semantics_accepted=False,full_P8_accepted=False)
