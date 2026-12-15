"""One forward prediction from the input of an unidirectional Bio branch.

This reader accepts an exported high-threshold model and two raw stimulus
columns. No recorded potential, muted model or measured conductance is used.
"""
import math
import struct

from . import dendr_shared_step as step
from .native_evidence import number, require


def _value(node, key):
    p = node['parameters'][key]
    require(not p['binding'] and p['data']['type'] == 'binary64', 'branch_dynamic_parameter')
    return number(struct.unpack('>d', bytes.fromhex(p['data']['value']))[0])


def _flag(node, key):
    p = node['parameters'][key]
    require(not p['binding'] and p['data']['type'] == 'boolean' and
            type(p['data']['value']) is bool, 'branch_dynamic_flag')
    return p['data']['value']


def input_series(stimulus):
    require(set(stimulus) == {'frequency', 'samples'} and stimulus['frequency'] == 20000,
            'branch_input_format')
    f = stimulus['frequency']
    rows = stimulus['samples']
    require(len(rows) == 3*f//2+1, 'branch_input_length')
    signal, edges = [], []
    for k, row in enumerate(rows):
        require(len(row) == 2 and abs(number(row[0])-k/f) <= 1e-12 and
                number(row[1]) in (0., 1.), 'branch_input_clock')
        value = row[1]
        if value and (not k or not signal[-1]):
            edges.append(k)
        signal.append(value)
    require(len(edges) == 4 and edges[0] > 0 and
            [k for k,u in enumerate(signal) if u] == [t+j for t in edges for j in range(f//1000)],
            'branch_input_pulses')
    return signal, edges


def transmitter(signal, rise, decay, amplitude=1.):
    """Match NPulseSynapse::ACalculate2 with time constants in ticks."""
    require(1 <= number(rise) and 1 <= number(decay) and number(amplitude) > 0,
            'branch_synaptic_time_or_amplitude')
    value = 0.
    series = []
    for u in signal:
        require(0 <= number(u) <= amplitude, 'branch_input_outside_range')
        if u > 0:
            value += (u/amplitude-value)/rise
        else:
            value -= value/decay
        series.append(value)
    return series


def _contacts(model, f):
    require(model['threshold'] == 100 and model['configuration']['model']['branch'] and
            model['configuration']['model']['frequency_hz'] == f, 'branch_high_only')
    inputs = model['parameters']
    require(len(inputs) == 4 and inputs[0] == inputs[1] and
            [i['synapses'] for i in inputs] == [1,1,2,1], 'branch_shared_schema')
    length, middle, near = (inputs[i]['length'] for i in (0,2,3))
    require(type(length) is int and type(middle) is int and length > middle > near == 1,
            'branch_spatial_order')
    graph = model['neuron']['graph']['identity']['model']
    nodes = {n['path']:n for n in graph['nodes']}
    require(len(nodes) == len(graph['nodes']) and
            nodes['$']['child_order'] == [f'Dendrite1_{i}' for i in range(length,0,-1)] +
            ['Soma1','LTZone','PosGenerator','NegGenerator'], 'branch_component_order')
    edges = {}
    ports = []
    for link in graph['bindings']:
        edges.setdefault(link['target'], []).append(link['source'])
        if link['kind'] == 'stimulus_port':
            require(link['source'] == 'burst', 'branch_foreign_source')
            ports.append(link['target'])
    expected, banks, kinetics = [], [], set()
    for i in (0,2,3):
        p = inputs[i]
        resistance = []
        for j in range(1,p['synapses']+1):
            name = f"$.Dendrite1_{p['length']}.ExcSynapse{j}"
            s = nodes[name]
            require(_flag(s,'Activity') and _flag(s,'UsePulseSignal') and
                    not _flag(s,'UsePresynapticInhibition') and not _flag(s,'UseClippedInhibition')
                    and _value(s,'Weight') == 1 and _value(s,'InhibitionCoeff') == 0
                    and _value(s,'Type') == -1, 'branch_synapse_mode')
            r = _value(s,'Resistance')
            require(r > 0 and r == p['resistance'], 'branch_synapse_resistance')
            kinetics.add((_value(s,'SecretionTC')*f, _value(s,'DissociationTC')*f,
                          _value(s,'PulseAmplitude')))
            expected.append(name+':Input')
            resistance.append(r)
        banks.append(resistance)
    require(sorted(ports) == sorted(expected) and len(kinetics) == 1, 'branch_port_inventory')
    parts = [f'$.Dendrite1_{i}' for i in range(length,0,-1)]+['$.Soma1']
    for polarity, generator, sign in [('Exc','Neg',-1),('Inh','Pos',1)]:
        previous = '$.'+generator+'Generator:Output'
        require(_value(nodes['$.'+generator+'Generator'],'Amplitude') == sign,
                'branch_resting_drive')
        for part in parts:
            path = part+'.'+polarity+'Channel'
            node = nodes[path]
            require(int(node['frequency_hz']) == f and _flag(node,'Activity') and
                    _value(node,'Type') == sign and edges.get(path+':ChannelInputs') == [previous],
                    'branch_nonseries_channel')
            if polarity == 'Exc':
                require(_value(node,'Capacity') == 25e-12 and _value(node,'Resistance') ==
                        _value(node,'RestingResistance') == 1e7 and not _flag(node,'UseAverageSynapsis'),
                        'branch_nonuniform_passive_channel')
                connected = edges.get(path+':SynapticInputs',[])
                required = [u.split(':')[0]+':Output' for u in expected if u.startswith(part+'.')]
                require(all(s in connected for s in required), 'branch_missing_synaptic_contact')
            previous = path+':Output'
    require(sorted(edges['$.LTZone:Inputs']) == ['$.Soma1.ExcChannel:Output','$.Soma1.InhChannel:Output'],
            'branch_foreign_soma_input')
    return length, middle, banks, kinetics.pop()


def conductances(series, banks):
    """One trace per physical contact, including both synapses on the middle site."""
    return [[[v*(1./r) for v in series] for r in site] for site in banks]


def whole(groups, length, middle, alpha=.2, resistance=1e7):
    """Use deviations from the resting level. Each active site has its own drive."""
    distal, mid, near = groups
    x = step._gate([0.]*len(distal), distal, alpha, resistance, source=True)
    x = step._smooth(x, alpha, length-middle-1)
    x = step._gate(x, mid, alpha, resistance, source=True)
    x = step._smooth(x, alpha, middle-2)
    x = step._gate(x, near, alpha, resistance, source=True)
    return step._smooth(x, alpha, 1)


def isolated(g, length):
    return step._smooth(step._gate([0.]*len(g), g, .2, 1e7, source=True), .2, length)


def predict(model, stimulus):
    signal, edges = input_series(stimulus)
    length, middle, banks, kinetics = _contacts(model,stimulus['frequency'])
    contacts = conductances(transmitter(signal,*kinetics),banks)
    groups = [[sum(row) for row in zip(*site)] for site in contacts]
    split = edges[-1]
    anchor = step._peak(isolated(groups[2],1), split, len(signal))['tick']
    traces = []
    for omitted in (None,0,1,None):
        u = signal.copy()
        if omitted is not None:
            start = edges[omitted]
            u[start:start+20] = [0.]*20
        g = [v*(1./banks[0][0]) for v in transmitter(u,*kinetics)]
        traces.append(isolated(g,length))
    y = traces[0]
    valley = next((k for k in range(anchor+1,len(y)-1) if y[k-1] > y[k] <= y[k+1]),None)
    require(valley is not None, 'branch_unresolved_basin')
    contrast = step._contrasts(traces,valley,anchor,1.e-10)
    # This repeat is a deterministic check. Native anchors are audited separately.
    before = whole(groups,length,middle)
    after = whole(groups,length+1,middle)
    baseline, forecast = (step._profile(x,split) for x in (before,after))
    change = step._effect(baseline,forecast)
    tol = 4.e-10
    require(all(math.isfinite(x) and x < model['threshold'] for x in before+after),
            'branch_unexpected_feedback')
    accept = (change['early'] < -tol and change['late'] > tol and
              forecast['late']['value']-forecast['early']['value'] > tol)
    return dict(status='one_target' if accept else 'stop', windows=int(accept),
                old_length=length, new_length=length+1, split=split, contrast=contrast,
                baseline=baseline, forecast=forecast, change=change, tolerance=tol,
                samples=len(signal), training_certificate=False, test_used=False), contacts, before, after
