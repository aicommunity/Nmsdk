"""Descriptive saved-window features; never select a new threshold or run a model."""
import csv
import itertools
import math
from pathlib import Path
import struct
from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader

def need(condition,reason):
    if not condition:raise ValueError('p8_saved_FP_'+reason)

def intervals(trial):
    ticks=trial['source_ticks']
    need(len(ticks)==4 and all(type(t) is int for t in ticks) and ticks==sorted(set(ticks)),'M4_ticks')
    return [ticks[i]-ticks[i-1] for i in range(1,4)]

def selection(trials,rows):
    need(len(trials)==len(rows)==257 and [r['ordinal'] for r in rows]==list(range(257)),'full_ordered_panel')
    need([r['ordinal'] for r in rows if r['classification']=='FP']==[19,59] and rows[0]['classification']=='TP','accepted_labels')
    selected=[0,19,59];neighbors={}
    for ordinal in (19,59):
        anchor=intervals(trials[ordinal]);rank=[]
        for n,row in enumerate(rows):
            if row['classification']=='TN':
                delta=[a-b for a,b in zip(intervals(trials[n]),anchor)]
                rank.append((sum(abs(v) for v in delta),n,delta))
        rank.sort(key=lambda value:(value[0],value[1]));neighbors[str(ordinal)]=[
            dict(ordinal=n,l1_ISI_distance_ticks=d,signed_interval_difference_ticks=delta) for d,n,delta in rank[:3]]
        for _,n,_ in rank[:3]:
            if n not in selected:selected.append(n)
    need(3<=len(selected)<=9,'bounded_selection')
    groups={}
    for n,trial in enumerate(trials):groups.setdefault(tuple(trial['source_ticks']),[]).append(n)
    return dict(selected_ordinals=selected,neighbors=neighbors,
        rule='Target and both FP; three nearest TN to each FP by L1 of three source interspike intervals, ordinal tie break',
        source_tick_duplicate_groups=[v for v in groups.values() if len(v)>1],
        FP_source_ticks_equal_target={str(n):trials[n]['source_ticks']==trials[0]['source_ticks'] for n in (19,59)},
        selection_is_post_hoc=True,probability_or_causal_inference=False)

def typed(parameter):
    if not isinstance(parameter,dict) or parameter.get('binding') is not False:return None
    data=parameter.get('data',{});value=data.get('value')
    if data.get('type')=='binary64' and isinstance(value,str):
        result=struct.unpack('>d',bytes.fromhex(value))[0];need(math.isfinite(result),'finite_parameter');return result
    if type(value) is bool:return value
    return None

def features(root,entry,packet,threshold):
    image=packet[1]['physical']['model_before'];nodes=[v for v in image['model']['nodes'] if v['path']=='$.LTZone']
    need(len(nodes)==1,'one_actual_zone');parameters=nodes[0]['parameters']
    names=('Threshold','ThresholdOff','TimeConstant','UseLTZIntegtation','UseSpikeStabilizer')
    decoded={name:typed(parameters.get(name)) for name in names}
    need(decoded['Threshold']==threshold,'actual_frozen_threshold')
    reconstruct=(decoded.get('UseLTZIntegtation') is True and decoded.get('UseSpikeStabilizer') is True and
        isinstance(decoded.get('TimeConstant'),float) and decoded['TimeConstant']>0)
    reference=entry['traces']['dense'];reader=FramedArtifactReader(Path(root)/reference['path'],reference)
    stream=csv.reader(reader.lines());header=next(stream)
    need(header==['tick','time','source']+['R01_terminal'+str(i) for i in range(4)]+['R01_soma'+str(i) for i in range(4)]+
        ['R01_lt_input','R01_output','R01_lt_output','R01_lt_potential'],'exact_dense_columns')
    peak=-math.inf;peak_tick=None;first_cross=None;onsets=[];previous_output=0.;previous_zone_output=0.;previous_potential=0.
    residual=0.;residual_tick=None;simultaneous=0;rows=0;plot=[];first_response=None;pre_response_peak=-math.inf
    for cells in stream:
        need(len(cells)==15 and rows<30001,'bounded_complete_dense_shape')
        values=[float(v) for v in cells];tick=rows
        need(values[0]==tick and all(math.isfinite(v) for v in values),'finite_ordered_dense')
        incoming,output,zone_output,potential=values[11:15]
        if potential>peak:peak,peak_tick=potential,tick
        if first_cross is None and potential>=threshold:first_cross=tick
        if output>.5 and previous_output<=.5:
            onsets.append(tick)
            if first_response is None:first_response=tick
        if first_response is None or tick<=first_response:pre_response_peak=max(pre_response_peak,potential)
        simultaneous=max(simultaneous,sum(v>.5 for v in values[3:7]))
        if reconstruct:
            drive=-threshold if previous_zone_output>0 else incoming
            predicted=previous_potential+(drive-previous_potential)/(decoded['TimeConstant']*20000)
            error=abs(predicted-potential)
            if error>residual:residual,residual_tick=error,tick
        if tick<=1600:plot.append(dict(tick=tick,lt_input=incoming,lt_potential=potential))
        previous_output=output;previous_zone_output=zone_output;previous_potential=potential;rows+=1
    need(rows==30001,'whole_1_5s_window')
    verified=reader.verification();physical=packet[1]['physical'];events=physical['terminal_events']
    need(onsets==[e['onset_tick'] for e in physical['neuron_events']],'physical_output_onsets')
    need(len(events)==4 and all(0<len(v)<=16 for v in events),'bounded_all_terminal_events')
    combinations=itertools.product(*[[e['onset_tick'] for e in port] for port in events])
    quartet=min(combinations,key=lambda q:(max(q)-min(q),max(q),q))
    return dict(complete=True,samples=rows,scalars=rows*15,threshold=threshold,
        actual_zone_node=nodes[0],decoded_zone_parameters=decoded,peak_potential=peak,peak_tick=peak_tick,
        peak_minus_threshold=peak-threshold,first_threshold_crossing_tick=first_cross,
        native_neuron_onset_ticks=onsets,first_response_tick=first_response,
        pre_first_response_peak=pre_response_peak,max_simultaneous_high_terminal_paths=simultaneous,
        minimum_four_path_onset_span_ticks=max(quartet)-min(quartet),minimum_quartet_onset_ticks=list(quartet),
        quartet_is_post_hoc_descriptive_not_routing=True,terminal_events=events,source_events=packet[0]['source_events'],
        recurrence_checked=reconstruct,one_step_recurrence_max_abs_error=residual if reconstruct else None,
        one_step_recurrence_max_error_tick=residual_tick,framed_verification=verified,
        plot=plot,plot_time_range_ms=[0,80],all_events_preserved=True,model_executed=False)
