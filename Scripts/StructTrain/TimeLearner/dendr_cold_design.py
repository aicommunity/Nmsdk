"""First structural design from an untrained, one-section shared branch.

This restricted predictor has no access to the Cal panel or to any fitted
model. It produces one proposal or a diagnostic stop, never a certificate.
"""
from math import floor

from . import dendr_amplitude_step as amplitude
from . import dendr_initial_placement as placement
from . import dendr_input_prediction as inp
from . import dendr_shared_step as step
from .native_evidence import require


def _initial_parameters(initial, f):
    require(initial['kind'] == 'native_training_initial_state' and
            initial['training_started'] is False and initial['identity']['valid'],
            'design_requires_initial_state')
    p = initial['parameters']
    require(len(p) == 4 and all(v == dict(length=1, synapses=1, resistance=86e6)
                                 for v in p), 'design_requires_equal_inputs')
    graph = initial['identity']['model']
    nodes = {n['path']: n for n in graph['nodes']}
    require(len(nodes) == len(graph['nodes']) and
            nodes['$']['class'] == 'AxoneReceiverKernel_branch_c25pf_Neuron' and
            nodes['$']['child_order'] == ['Dendrite1_1', 'Soma1', 'LTZone',
                                          'PosGenerator', 'NegGenerator'] and
            all(int(node['frequency_hz']) == f for node in nodes.values()),
            'design_wrong_model')
    edges = {}
    ports = []
    for link in graph['bindings']:
        edges.setdefault(link['target'], []).append(link['source'])
        if link['kind'] == 'stimulus_port':
            ports.append((link['source'], link['target']))
    contact = '$.Dendrite1_1.ExcSynapse1'
    require(ports == [('burst', contact+':Input')] and edges[contact+':Input'] == ['burst'],
            'design_wrong_port')
    v, flag = inp._value, inp._flag
    s = nodes[contact]
    require(flag(s,'Activity') and flag(s,'UsePulseSignal') and not flag(s,'UsePresynapticInhibition')
            and not flag(s,'UseClippedInhibition') and v(s,'Weight') == 1 and
            v(s,'Type') == -1 and v(s,'InhibitionCoeff') == 0 and
            v(s,'Resistance') == p[0]['resistance'], 'design_wrong_synapse')
    for polarity, generator, sign in [('Exc','Neg',-1),('Inh','Pos',1)]:
        previous = '$.'+generator+'Generator:Output'
        require(v(nodes['$.'+generator+'Generator'],'Amplitude') == sign, 'design_resting_drive')
        for part in ('$.Dendrite1_1', '$.Soma1'):
            path = part+'.'+polarity+'Channel'
            node = nodes[path]
            src = part+'.'+polarity+'Synapse1'
            require(flag(node,'Activity') and v(node,'Type') == sign and
                    edges.get(path+':ChannelInputs') == [previous] and
                    edges.get(path+':SynapticInputs') == [src+':Output'] and
                    (src == contact or not edges.get(src+':Input')),
                    'design_channel_wiring')
            if polarity == 'Exc':
                require(v(node,'Capacity') == 25e-12 and
                        v(node,'Resistance') == v(node,'RestingResistance') == 1e7 and
                        not flag(node,'UseAverageSynapsis'), 'design_channel_parameters')
            previous = path+':Output'
    require(sorted(edges['$.LTZone:Inputs']) == ['$.Soma1.ExcChannel:Output',
            '$.Soma1.InhChannel:Output'], 'design_soma_inputs')
    return v(s,'Resistance'), (v(s,'SecretionTC')*f, v(s,'DissociationTC')*f,
                               v(s,'PulseAmplitude'))


def references(trace, edges):
    """The four proximal maxima must be distinct and inside their intervals."""
    require(len(edges) == 4 and all(type(k) is int and 0 < k < len(trace) for k in edges)
            and all(a < b for a,b in zip(edges, edges[1:])), 'design_clock')
    peaks = []
    for begin, end in zip(edges, [*edges[1:],len(trace)]):
        p = step._peak(trace, begin, end)
        k = p['tick']
        require(begin < k < end-1 and trace[k] > max(0., trace[k-1], trace[k+1]) and
                sum(trace[j-1] < trace[j] > trace[j+1] for j in range(begin+1,end-1)) == 1,
                'design_unresolved_reference')
        peaks.append(p)
    return peaks


def section_count(interval, mean_ticks):
    """Nearest number of sections. Exact half steps use the shorter path."""
    require(type(interval) is int and type(mean_ticks) is int and interval > 0 and
            mean_ticks > 0, 'design_delay_domain')
    quotient, remainder = divmod(interval, mean_ticks)
    return quotient + int(2*remainder > mean_ticks)


def _third_peak(trace, anchor):
    # Search for a *local* maximum. A slope at the edge cannot be scored.
    require(3 <= anchor < len(trace)-3, 'design_anchor_range')
    peaks = [k for k in range(anchor-2,anchor+3) if trace[k-1] < trace[k] > trace[k+1]]
    require(len(peaks) == 1, 'design_unresolved_third_peak')
    return peaks[0]


def _correct_one_section(one, response, middle, anchor, max_length):
    """Correct a missed peak once, using the causal passive section equation."""
    require(len(one) == len(response) and 7 <= anchor < len(response)-7,
            'design_correction_clock')
    peaks = [k for k in range(anchor-6,anchor+7)
             if response[k] > max(0., response[k-1], response[k+1])]
    require(len(peaks) == 1 and 2 < abs(peaks[0]-anchor) <= 6,
            'design_correction_ambiguous')
    tick = peaks[0]
    new = middle-1 if tick > anchor else middle+1
    require(1 < new < max_length-1, 'design_correction_bounds')
    if new < middle:
        projected = [(y-.8*(response[k-1] if k else 0.))/.2
                     for k,y in enumerate(response)]
    else:
        projected = step._smooth(response,.2,1)
    expected = _third_peak(projected,anchor)
    direct = inp.isolated(one,new)
    error = max(abs(a-b) for a,b in zip(projected,direct))
    require(len(direct) == len(projected) and error <= 4.e-10
            and expected == _third_peak(direct,anchor), 'design_correction_prediction')
    return new, direct, dict(before_length=middle, before_tick=tick, after_length=new,
                             after_tick=expected, max_error=error)


def propose(initial, stimulus, *, min_resistance, max_length, max_contacts, tolerance,
            correct_timing=False):
    """Estimate the middle site, its contacts, and then the shared distal site."""
    signal, edges = inp.input_series(stimulus)
    resistance, kinetics = _initial_parameters(initial, stimulus['frequency'])
    require(0 < min_resistance <= resistance and 0 < tolerance <= 1.e-5 and
            type(max_length) is int and type(max_contacts) is int and
            3 <= max_length <= 512 and 1 <= max_contacts <= 128, 'design_limits')
    series = inp.transmitter(signal, *kinetics)
    one = [v*(1./resistance) for v in series]
    refs = references(inp.isolated(one,1), edges)
    anchor = refs[3]['tick']
    middle = 1 + section_count(anchor - refs[2]['tick'], 4)
    require(1 < middle < max_length-1, 'design_middle_length')
    result = dict(references=refs, initial_length=1, middle=middle, anchor=anchor,
                  status='stop', test_used=False, calibrated=False, training_certificate=False,
                  proposals=0, new_trials=0)
    # Isolate a single contact to estimate an integer count from the reference.
    single = inp.isolated(one, middle)
    k = step._peak(single,anchor-2,anchor+3)['tick']
    require(type(correct_timing) is bool, 'design_correction_mode')
    if correct_timing and not single[k] > max(single[k-1],single[k+1]):
        middle, single, move = _correct_one_section(one, single, middle, anchor, max_length)
        k = move['after_tick']
        result.update(middle=middle, timing_correction=move)
    require(single[k] > max(single[k-1],single[k+1]), 'design_one_contact_out_of_time')
    reference = refs[2]['value']
    count = floor(reference/single[k])
    require(1 <= count <= max_contacts, 'design_contact_count')
    nominal = [v*count for v in one]
    result.update(single_contact=dict(tick=k,value=single[k]),count=count)
    try:
        scale, history = amplitude.solve(nominal[:anchor+4], middle, anchor,
                                          reference, tolerance, resistance/min_resistance)
    except ValueError as exc:
        return dict(result, reason=str(exc)), None
    r = round(resistance/scale)
    require(min_resistance <= r <= resistance, 'design_resistance')
    mid = [count*(v*(1./r)) for v in series]
    third = inp.isolated(mid,middle)
    result.update(resistance=r,history=history)
    try:
        t = _third_peak(third,anchor)
    except ValueError as exc:
        return dict(result, reason=str(exc)), None
    result.update(third=dict(tick=t, amplitude=third[t], offset=t-anchor,
                             amplitude_error=third[t]-reference))
    if abs(third[t]-reference) > tolerance:
        return dict(result, reason='design_amplitude'), None
    groups = [one,mid,one]
    length = middle+1
    drive = placement.shared_drive(groups,length,middle)
    plan = placement.estimate(drive,anchor,edges[-1],length,max_length,.2)
    y = inp.whole(groups,plan['new_length'],middle)
    profile = step._profile(y,edges[-1])
    gap = profile['late']['value']-profile['early']['value']
    parameters = [dict(length=l, resistance=rs, synapses=c) for l,rs,c in
                  [(plan['new_length'], resistance,1)]*2+[(middle,r,count),(1,resistance,1)]]
    result.update(proposals=1, placement=plan, parameters=parameters, forecast=profile, gap=gap,
                  status='check' if gap > 4.e-10 and max(y) < 100 else 'stop')
    return result,y
