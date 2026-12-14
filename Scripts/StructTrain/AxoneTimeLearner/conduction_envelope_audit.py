"""Independent CSV events, optimal ordered associations and typed P1 physics."""
from __future__ import annotations
from collections import deque
from copy import deepcopy
import math
from . import main_evaluation_lineage as h

def association(inputs,outputs,maximum):
    """Explore the complete DAG of optimal ordered matchings, including skips.

    This implementation consumes CSV-derived onset ticks. No native assignment
    labels participate in computing the optimum or its possible/unmatched sets.
    """
    n,m=len(inputs),len(outputs)
    h.need(n>0 and (n+1)*(m+1)<=4*1024*1024 and type(maximum) is int and maximum>=0,
        'conduction_assignment_dimensions')
    for values in (inputs,outputs):
        h.need(all(type(v) is int and v>=0 for v in values) and all(a<b for a,b in zip(values,values[1:])),
            'conduction_assignment_order')
    edge=lambda i,j:0<=outputs[j]-inputs[i]<=maximum
    score=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n-1,-1,-1):
        for j in range(m-1,-1,-1):
            score[i][j]=max(score[i+1][j],score[i][j+1],1+score[i+1][j+1] if edge(i,j) else 0)
    possible_out=[set() for _ in inputs];possible_in=[set() for _ in outputs]
    unmatched_in=[False]*n;unmatched_out=[False]*m;queue=deque([(0,0)]);seen={(0,0)}
    while queue:
        i,j=queue.popleft();next_states=[]
        if i<n and score[i][j]==score[i+1][j]:unmatched_in[i]=True;next_states.append((i+1,j))
        if j<m and score[i][j]==score[i][j+1]:unmatched_out[j]=True;next_states.append((i,j+1))
        if i<n and j<m and edge(i,j) and score[i][j]==1+score[i+1][j+1]:
            possible_out[i].add(j);possible_in[j].add(i);next_states.append((i+1,j+1))
        for state in next_states:
            if state not in seen:seen.add(state);queue.append(state)
    pairs=[]
    for i,options in enumerate(possible_out):
        if len(options)==1 and not unmatched_in[i]:
            j=next(iter(options))
            if len(possible_in[j])==1 and not unmatched_out[j]:pairs.append(dict(input=i,output=j,lag_ticks=outputs[j]-inputs[i]))
    ambiguous=any(len(v)>1 or bool(v) and unmatched_in[i] for i,v in enumerate(possible_out)) or \
        any(len(v)>1 or bool(v) and unmatched_out[j] for j,v in enumerate(possible_in))
    return dict(maximum_matched=score[0][0],ambiguous=ambiguous,complete_one_to_one=score[0][0]==n==m and len(pairs)==n and not ambiguous,
        certain_pairs=pairs,possible_inputs=[sorted(v) for v in possible_in],possible_outputs=[sorted(v) for v in possible_out],
        input_can_be_unmatched=unmatched_in,output_can_be_unmatched=unmatched_out,minimum_lag_ticks=0,maximum_lag_ticks=maximum)

def assignment(declared,inputs,outputs,maximum,frequency):
    result=association([r['onset_tick'] for r in inputs],[r['onset_tick'] for r in outputs],maximum)
    h.need(set(declared)==set(result)|{'claim_scope'} and
        declared['claim_scope']=='Temporal association, not causal identification.' and
        result=={k:declared[k] for k in result},'conduction_native_assignment_disagrees_with_independent_csv_matching')
    return dict(result,certain_lags_s=[r['lag_ticks']/frequency for r in result['certain_pairs']],
        missing_event_count=len(inputs)-result['maximum_matched'],extra_event_count=len(outputs)-result['maximum_matched'])

def diagnostic(case,metadata,path,helper,events,canonical_model_sha256,profile,reference,node_physics):
    f=case['frequency_hz'];count=case['segments'];carrier=case['carrier'];delay=case.get('delay_s',.002 if carrier=='NAxoneChainAndDelay' else 0.)
    maximum=round(case.get('maximum_association_lag_s',.2)*f)
    h.need(metadata['kind']=='axone_burst_diagnostic' and metadata['id']==case['id'] and metadata['complete'] is True and
        metadata['error']=='' and metadata['frequency_hz']==f and metadata['segments']==count and metadata['carrier']==carrier and
        metadata['pattern']==case['pattern'] and metadata['source_isi_s']==case['source_isi_s'] and
        metadata['window_s']==case['window_s'] and metadata['before_children_playback'] is True,'conduction_capture_identity')
    identity=metadata['axon_identity_before']
    h.need(identity==metadata['axon_identity_after'] and identity['valid'] is True and identity['diagnostics']==[] and
        identity['sha256']==canonical_model_sha256(identity['model']),'conduction_model_identity')
    nodes={v['path']:v for v in identity['model']['nodes']}
    h.need(len(nodes)==len(identity['model']['nodes']) and all(int(v['frequency_hz'])==f for v in nodes.values()),'conduction_all_child_clocks')
    scalar=helper.scalar
    if carrier=='NAxoneDelay':
        h.need(count==0 and scalar(nodes['$'],'DelayTime','binary64')==delay,'conduction_ideal_delay_parameter')
    else:
        name='NumSegments' if carrier=='NAxoneChain' else 'NumNodes'
        h.need(scalar(nodes['$'],name,'signed_integer')==count,'conduction_segment_count')
        if carrier=='NAxoneChainAndDelay':
            h.need(scalar(nodes['$'],'InternodeDelayTime','binary64')==delay and
                all(scalar(nodes['$.Delay'+str(i)],'DelayTime','binary64')==delay for i in range(1,count)),
                'conduction_effective_internode_delay')
        desired=dict(Threshold=profile['threshold'],ThresholdOff=profile['threshold_off'],PulseAmplitude=profile['pulse_amplitude'],
            TimeConstant=profile['lt_time_constant_s'],UseLTZIntegtation=profile['UseLTZIntegtation'],UseSpikeStabilizer=profile['UseSpikeStabilizer'])
        for i in range(1,count+1):
            zone=nodes['$.Segment'+str(i)+'.LTZone']
            h.need({k:scalar(zone,k,'boolean' if type(v) is bool else 'binary64') for k,v in desired.items()}==desired,
                'conduction_effective_zone_profile')
        node_physics(identity,reference,count)
    columns=['tick','time','source','axon']+['segment'+str(i) for i in range(1,count+1)]
    data=helper.trace(path,f,case['window_s'],columns)
    inputs=helper.checked_events(data['source'],metadata['source_events'],f,events)
    outputs=helper.checked_events(data['axon'],metadata['axon_events'],f,events)
    expected=case.get('expected_source_ticks')
    if expected is not None:h.need([v['onset_tick'] for v in inputs]==expected,'conduction_actual_source_ticks')
    h.need(len(inputs)==len(case['source_isi_s'])==metadata['expected_source_events'] and
        all(not v['right_censored'] and v['width_ticks']==round(.001*f) and v['peak']==1. for v in inputs) and
        all(v in (0.,1.) for v in data['source']),'conduction_actual_source_count_width_amplitude')
    h.need(len(metadata['segment_events'])==count,'conduction_segment_capture_inventory')
    rows=[]
    for i,native in enumerate(metadata['segment_events'],1):
        h.need(native['segment']==i,'conduction_segment_event_order')
        current=helper.checked_events(data['segment'+str(i)],native['events'],f,events)
        rows.append(dict(segment=i,events=current,association=assignment(native['assignment'],inputs,current,maximum,f)))
    if count:h.need(data['axon']==data['segment'+str(count)],'conduction_output_last_segment')
    else:
        ticks=int(delay*f)
        h.need(all(v==(data['source'][i-ticks] if i>=ticks else 0.) for i,v in enumerate(data['axon'])),
            'conduction_ideal_fifo_full_waveform')
    result=assignment(metadata['assignment'],inputs,outputs,maximum,f)
    return dict(id=case['id'],capture_valid=True,carrier=carrier,frequency_hz=f,segments=count,delay_s=delay,
        input_count=len(inputs),output_count=len(outputs),source_events=inputs,output_events=outputs,segment_events=rows,
        association=result,axon_model_sha256=identity['sha256'],output_widths_s=[v['width_s'] for v in outputs],
        right_censored_output_count=sum(v['right_censored'] for v in outputs),all_node_physics_match_reference=True,
        physical_distance_or_velocity_assigned=False,learning_performed=False,classification_evaluated=False)

def repeat_summary(rows):
    groups={}
    for row in rows:
        group=row['cold_repeat_group'];groups.setdefault(group,[]).append(row)
    h.need(len(rows)==468 and len({r['id'] for r in rows})==468 and len(groups)==156,'conduction_repeat_full_inventory')
    results=[]
    for key,group in sorted(groups.items()):
        h.need(len(group)==3 and {v['cold_repeat_index'] for v in group}=={0,1,2},'conduction_repeat_indices')
        valid=all(v.get('capture_valid') is True for v in group)
        equal=valid and len({v['csv_sha256'] for v in group})==1
        results.append(dict(cold_repeat_group=key,all_captures_valid=valid,csv_exactly_equal=equal,
            complete_conduction_in_every_repeat=valid and all(v['association']['complete_one_to_one'] for v in group)))
    return dict(condition_count=468,cold_repeat_groups=156,groups=results,
        valid_captures=sum(v.get('capture_valid') is True for v in rows),
        complete_conduction_conditions=sum(v.get('capture_valid') is True and v['association']['complete_one_to_one'] for v in rows),
        deterministic_repeat_groups_equal=sum(v['csv_exactly_equal'] for v in results),inferential_pooling_performed=False)
