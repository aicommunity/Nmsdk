"""Audit one uncalibrated shared-branch intervention from native DATA only."""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from . import dendr_evaluation as ev
from . import dendr_shared_step as step
from .native_evidence import number, require


def _check_topology(original, changed, length):
    """The new distal section must be a copy, with both polarities rewired."""
    old, new = f'$.Dendrite1_{length}', f'$.Dendrite1_{length+1}'
    nodes = {t['path']:t for t in original['nodes']}
    require(len(nodes) == len(original['nodes']) and new not in nodes and
            nodes['$']['child_order'][0] == old[2:], 'shared_not_terminal')
    root = deepcopy(nodes['$'])
    root['child_order'].insert(0, new[2:])
    sizes = root['parameters']['NumDendriteMembranePartsVec']['data']
    require(sizes['value'] == [str(length)], 'shared_multiple_branches')
    sizes['value'] = [str(length+1)]
    nodes['$'] = root
    for suffix in ('','.ExcSynapse1','.InhSynapse1','.ExcChannel','.InhChannel'):
        nodes[new+suffix] = dict(nodes[old+suffix],path=new+suffix)
    require(len(nodes) == len(changed['nodes']) and
            nodes == {t['path']:t for t in changed['nodes']}, 'shared_other_component_changed')

    links = deepcopy(original['bindings'])
    extra = []
    for edge in links:
        dest = edge['target']
        if not dest.startswith(old+'.'):
            continue
        moved = new+dest[len(old):]
        if dest.endswith(':ChannelInputs'):
            extra.append(dict(edge,source=moved.split(':')[0]+':Output'))
            edge['target'] = moved
        elif dest.endswith(':SynapticInputs'):
            require(edge['source'].startswith(old+'.'), 'shared_foreign_synapse')
            extra.append(dict(edge,source=new+edge['source'][len(old):],target=moved))
        elif edge['kind'] == 'stimulus_port':
            edge['target'] = moved

    def inventory(edges):
        return Counter(tuple(sorted(e.items())) for e in edges)
    require(inventory(links+extra) == inventory(changed['bindings']) and
            original['stimulus_ports'] == changed['stimulus_ports'],
            'shared_other_connection_changed')


def check_intervention(original, changed, proposal):
    """Compare model parameters, physical inputs, classes and connection identities."""
    n = proposal['old_length']
    require(proposal['status'] == 'one_target' and proposal['windows'] == 1 and
            proposal['new_length'] == n+1 and original['threshold'] == changed['threshold'] == 100
            and original['model_revision'] != changed['model_revision'],
            'shared_wrong_intervention')
    cfg = deepcopy(original['configuration'])
    cfg['run_id'] = changed['configuration']['run_id']
    model = cfg['model']
    require(model['allocated_cable_lengths'] == [n] and len(model['inputs']) == 4 and
            len(original['parameters']) == 4, 'shared_wrong_parent')
    model['allocated_cable_lengths'] = [n+1]
    parameters = deepcopy(original['parameters'])
    for i in (0,1):
        require(parameters[i]['length'] == model['inputs'][i]['attachment'] == n,
                'shared_missing_alias')
        parameters[i]['length'] = model['inputs'][i]['attachment'] = n+1
    require(cfg == changed['configuration'] and parameters == changed['parameters'] and
            original['neuron']['class_definitions'] == changed['neuron']['class_definitions'],
            'shared_other_parameter_changed')
    _check_topology(original['neuron']['graph']['identity']['model'],
                    changed['neuron']['graph']['identity']['model'], n)


def audit_step(original, changed, proposal, forecast, directory, corpus, run_id):
    """Caller verifies the locked proposal and provenance of the parent model."""
    check_intervention(original, changed, proposal)
    job = ev.make_job(changed,corpus,'ColdTarget',run_id)
    observation = ev._audit_single(Path(directory),job,corpus['patterns'][0],corpus['frequency_hz'])
    screen = ev.screen_target(observation,job,corpus)
    samples = observation['samples']
    require(observation['begin'] == 0 and len(forecast) == len(samples) == proposal['samples']
            and observation['stimulus_times'] == [.001,.005,.0135,.026]
            and all(s['soma'] == [s['lt_potential']] for s in samples),
            'shared_signal_or_clock_changed')
    pointwise = max(abs(number(y)-number(s['lt_potential'])) for y,s in zip(forecast,samples))
    result = step.assess(proposal,screen)
    return dict(result, screen=screen, maximum_absolute_trace_error=pointwise,
                trace_within_tolerance=pointwise <= proposal['tolerance'],
                confirmed=result['matches'] and pointwise <= proposal['tolerance'],
                original_revision=original['model_revision'], measured_revision=changed['model_revision'],
                old_foil_reference_only=screen['post_last_maximum']-proposal['archived_foil_reference'])
