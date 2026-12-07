"""Declare structural inhibition without changing the training objective.

Each rule owns its resistance explicitly. The extra cable is part of the mode,
so these jobs compare complete modes, not an isolated inhibitory current.
"""
from copy import deepcopy
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import number, require
from .native_model_spec import validate_model_spec


FACTOR_FIELDS = {'kind', 'schema_version', 'mode', 'branch_next_resistance',
                 'segment_delta', 'segment_alpha'}
MODES = ('off', 'next_segment', 'segment_ei', 'both')


def scientific_matrix(source_jobs, run_prefix):
    """Finite20-case block: Gen four modes plus PSI2.5 with both mechanisms.

    Four same-runtime Gen/Off controls are part of this comparison. Historical
    Gen/PSI data retain their own runtime and are not overwritten or re-labelled.
    """
    from .native_pipeline_worker import validate_job
    from .prepared_count_training import matched_count_job
    from .stock_gen_psi_matrix import CLASSES
    require(type(source_jobs) is dict and set(source_jobs) == {'Classic', 'Branch'} and
            type(run_prefix) is str and bool(run_prefix.strip()), 'inhibition_scientific_sources')
    common = None
    for topology, source in source_jobs.items():
        validate_job('train', source)
        c = source['configuration']; m = c['model']; s = c['search']
        require(m['branch'] is (topology == 'Branch') and m['neuron_class'] == CLASSES['Gen'] and
                m['schema_version'] == 2 and m['frequency_hz'] == 2000 and m['normalization'] == 'N1' and
                m['initial_isi'] == [.01, .08, .16, .24] and m['initial_threshold'] == 100. and
                m['inputs'] == [dict(attachment=1, synapses=1, resistance=86e6)]*4 and
                m['inhibition'] == [] and m['maximum_cable_length'] == 256 and
                m['allocated_cable_lengths'] == ([1] if m['branch'] else [1]*4) and
                source['profile_archives'] == [] and source['calculate_mode'] == 0 and
                source['structure_build_mode'] == 1, 'inhibition_scientific_initial_contract')
        require(c['duration'] == 1.8 and c['maximum_samples'] == 3605 and
                c['maximum_sample_gap'] == .0005 and c['minimum_amplitude'] == 1e-6 and
                c['maximum_model_seconds'] == 10000 and c['maximum_wall_seconds'] == 32400 and
                s['maximum_probes'] == 160 and s['maximum_edits'] == 1280 and
                s['maximum_candidates_per_input'] == 8 and s['maximum_sweeps'] == 1 and
                s['tolerances'] == dict(amplitude_absolute=1e-5, amplitude_relative=0., sync=.02) and
                not {'capacitance_search', 'capacitance_history'}.intersection(c),
                'inhibition_scientific_math_or_budget_changed')
        projection = deepcopy(source)
        projection.pop('sha256'); projection.pop('owner_class')
        projection['configuration'].pop('run_id')
        projection['configuration']['model'].pop('branch')
        projection['configuration']['model'].pop('allocated_cable_lengths')
        require(common is None or common == projection, 'inhibition_source_pair_other_factors')
        common = projection
    jobs, reports = {}, {}
    for topology in ('Classic', 'Branch'):
        for normalization in ('Ns', 'Rs'):
            for profile, mode in [('Gen', m) for m in MODES]+[('Preinh2_5', 'both')]:
                case_id = topology+'-'+normalization+'-'+profile+'-'+mode
                run_id = run_prefix+'/'+case_id
                source = (matched_count_job(source_jobs[topology], run_id) if normalization == 'Ns' else
                          deepcopy(source_jobs[topology]))
                source['configuration']['model']['neuron_class'] = CLASSES[profile]
                source['sha256'] = digest({k:v for k,v in source.items() if k != 'sha256'})
                branch = topology == 'Branch'; segment = mode in ('segment_ei', 'both')
                next_on = mode in ('next_segment', 'both')
                factor = dict(kind='timelearner_structural_inhibition_factor', schema_version=1,
                    mode=mode, branch_next_resistance=86e6 if branch and next_on else None,
                    segment_delta=8 if segment else None, segment_alpha=1. if segment else None)
                jobs[case_id], reports[case_id] = declare_job(source, run_id, factor)
    require(len(jobs) == 20, 'inhibition_scientific_case_inventory')
    return jobs, dict(kind='timelearner_finite_structural_inhibition_scientific_block', schema_version=1,
        source_job_sha256={k:v['sha256'] for k,v in source_jobs.items()}, cases=reports,
        expected_cases=list(jobs), native_preflight_required=True, native_Train_started=False,
        waveform_connection_controls_required=True, whole_scientific_matrix_complete=False,
        scientific_verdict=None)


def declare_job(original, run_id, factor):
    """Return a new signed cold job and the exact declared model intervention."""
    from .native_pipeline_worker import validate_job
    validate_job('train', original)
    require(type(run_id) is str and bool(run_id.strip()), 'inhibition_run_id_required')
    require(type(factor) is dict and set(factor) == FACTOR_FIELDS and
            factor['kind'] == 'timelearner_structural_inhibition_factor' and
            type(factor['schema_version']) is int and factor['schema_version'] == 1 and
            factor['mode'] in MODES, 'inhibition_factor_schema')
    model = original['configuration']['model']
    validate_model_spec(model)
    require(not model['inhibition'], 'inhibition_requires_unmodified_source')
    require(type(model['branch']) is bool and type(model['maximum_cable_length']) is int and
            1 <= model['maximum_cable_length'] <= 2**31-1, 'inhibition_source_model')
    next_on = factor['mode'] in ('next_segment', 'both')
    segment_on = factor['mode'] in ('segment_ei', 'both')
    delta, alpha = factor['segment_delta'], factor['segment_alpha']
    if segment_on:
        require(type(delta) is int and 1 <= delta <= 2**31-1 and number(alpha) > 0,
                'inhibition_segment_parameters')
    else:
        require(delta is None and alpha is None, 'inhibition_inert_segment_parameters')
    suppressed = next_on and segment_on and delta == 1
    fixed_next = model['branch'] and next_on and not suppressed
    if fixed_next:
        number(factor['branch_next_resistance'])
        require(factor['branch_next_resistance'] > 0, 'inhibition_branch_next_resistance')
    else:
        require(factor['branch_next_resistance'] is None, 'inhibition_inert_branch_next_resistance')
    job = deepcopy(original)
    job['configuration']['run_id'] = run_id
    target = job['configuration']['model']
    rules = []
    for index, value in enumerate(target['inputs']):
        resistance = number(value['resistance'])
        require(resistance > 0 and type(value['attachment']) is int and value['attachment'] >= 1,
                'inhibition_source_input')
        if next_on and not suppressed:
            rules.append(dict(input_index=index, offset=1,
                resistance=factor['branch_next_resistance'] if fixed_next else resistance,
                resistance_policy='fixed' if fixed_next else 'follow_input_ratio',
                input_resistance_ratio=None if fixed_next else 1.0))
        if segment_on:
            rules.append(dict(input_index=index, offset=delta, resistance=resistance/alpha,
                resistance_policy='follow_input_ratio', input_resistance_ratio=1.0/alpha))
    headroom = max((r['offset'] for r in rules), default=0)
    if rules:
        target['schema_version'] = 3
        target.setdefault('initial_threshold', None)
        target['inhibition'] = rules
        require(model['maximum_cable_length']+headroom <= 2**31-1,
                'inhibition_cable_capacity_overflow')
        target['maximum_cable_length'] += headroom
        required = ([max(v['attachment'] for v in target['inputs'])] if target['branch'] else
                    [v['attachment'] for v in target['inputs']])
        if target['allocated_cable_lengths']:
            require(len(target['allocated_cable_lengths']) == len(required),
                    'inhibition_source_allocation_dimension')
            required = [max(a, b) for a, b in zip(required, target['allocated_cable_lengths'])]
        for rule in rules:
            path = 0 if target['branch'] else rule['input_index']
            required[path] = max(required[path], target['inputs'][rule['input_index']]['attachment']+rule['offset'])
        if target['neuron_structure_mode'] == 1:
            required = [max(required)]*len(required)
        target['allocated_cable_lengths'] = required
    job['sha256'] = digest({k:v for k, v in job.items() if k != 'sha256'})
    validate_job('train', job)
    # Readback of effective banks/connections is mandatory before real Train.
    return job, dict(kind='timelearner_structural_inhibition_declaration', schema_version=1,
        source_job_sha256=original['sha256'], job_sha256=job['sha256'], factor=deepcopy(factor),
        next_segment_suppressed_by_segment_priority=suppressed, rules=deepcopy(rules),
        added_cable_capacity=headroom, initial_allocated_cable_lengths=target['allocated_cable_lengths'],
        search_bounds_unchanged=target['inputs'] == model['inputs'] and
            job['configuration']['search'] == original['configuration']['search'],
        interpretation='Complete structural mode including required cable headroom; not current-only causality',
        actual_graph_verified=False, scientific_verdict=None)


def unwired_control_job(job, run_id):
    """Keep the cable allocation, remove only the declared inhibitory inputs.

    A later effective-identity comparison must prove that parameters/classes
    actually stayed equal. This declaration alone is not that evidence.
    """
    from .native_pipeline_worker import validate_job
    validate_job('preflight', job)
    require(type(run_id) is str and bool(run_id.strip()) and
            bool(job['configuration']['model']['inhibition']), 'inhibition_control_source')
    control = deepcopy(job)
    control['configuration']['run_id'] = run_id
    control['configuration']['model']['inhibition'] = []
    control['sha256'] = digest({k:v for k, v in control.items() if k != 'sha256'})
    validate_job('preflight', control)
    return control


def audit_initial_state(job, state, variant):
    """Read the real M=4 stock graph, including every extra cable segment."""
    from .stock_gen_psi_matrix import _nodes, _scalar, CLASSES, COEFFICIENTS
    from .stock_gen_psi_matrix import BODY
    from .native_pipeline_worker import validate_job
    validate_job('preflight', job)
    m = job['configuration']['model']
    require(variant in ('Gen', 'Preinh2_5') and len(m['inputs']) == 4 and
            all(p == dict(attachment=1, synapses=1, resistance=86e6) for p in m['inputs']) and
            state['training_started'] is False and
            state['configuration_sha256'] == digest(job['configuration']), 'inhibition_stock_initial_state')
    identity = state['identity']; nodes = _nodes(identity)
    root = nodes['$']; suffix = '' if variant == 'Gen' else variant
    require(root['class'] == CLASSES[variant] and _scalar(root, 'UseElementDefaults') is False and
            _scalar(root, 'LTMembraneClassName') == '' and '$.LTMembrane' not in nodes and
            _scalar(nodes['$.LTZone'], 'Threshold') == 100., 'inhibition_stock_profile_or_threshold')
    allocations = m['allocated_cable_lengths']
    parts = {f'$.Soma{i+1}' for i in range(1 if m['branch'] else 4)}
    parts |= {f'$.Dendrite{i+1}_{j}' for i, size in enumerate(allocations) for j in range(1, size+1)}
    require({p for p in nodes if BODY.fullmatch(p)} == parts, 'inhibition_effective_cable_allocation')
    inhibitory = {}
    for rule in m['inhibition']:
        path = f"$.Dendrite{1 if m['branch'] else rule['input_index']+1}_{1+rule['offset']}.InhSynapse1"
        require(path not in inhibitory or inhibitory[path] == rule['resistance'],
                'inhibition_conflicting_initial_shared_bank')
        inhibitory[path] = rule['resistance']
    for node in nodes.values():
        require(node['frequency_hz'] == '2000' and _scalar(node, 'TimeStep') == 2000,
                'inhibition_effective_frequency')
    for path in parts:
        require(nodes[path]['class'] == 'NPMembraneBio'+suffix, 'inhibition_membrane_image')
        for role in ('Exc', 'Inh'):
            syn = nodes[path+'.'+role+'Synapse1']; channel = nodes[path+'.'+role+'Channel']
            require(syn['class'] == 'NPSynapseBio'+suffix and
                    _scalar(syn, 'UsePresynapticInhibition') is (variant != 'Gen') and
                    _scalar(syn, 'InhibitionCoeff') == COEFFICIENTS[variant], 'inhibition_effective_PSI')
            for key, value in dict(Resistance=inhibitory.get(syn['path'], 86e6), Type=-1. if role == 'Exc' else 1.,
                    SecretionTC=.001, DissociationTC=.005, TypicalPulseDuration=.001,
                    PulseAmplitude=1., UsePulseSignal=True).items():
                require(_scalar(syn, key) == value, 'inhibition_synapse_readback:'+key)
            for key, value in dict(Capacity=1e-9, Resistance=1e7, RestingResistance=1e7, FBResistance=1e7).items():
                require(_scalar(channel, key) == value, 'inhibition_channel_readback:'+key)
    excitation = {f"$.Dendrite{i+1 if not m['branch'] else 1}_1.ExcSynapse1:Input" for i in range(4)}
    expected = excitation | {p+':Input' for p in inhibitory}
    actual = [r for r in identity['model']['bindings'] if r['kind'] == 'stimulus_port']
    require(len(actual) == len(expected) and {r['target'] for r in actual} == expected and
            all(r['source'] == 'burst' and r['slot'] == '0' for r in actual), 'inhibition_stimulus_bindings')
    return dict(model_revision=identity['sha256'], membranes=len(parts),
                connected_inhibitory_banks=len(inhibitory), effective_graph_readback_verified=True,
                scientific_verdict=None)


def audit_binding_only_pair(job, enabled, unwired):
    """Only a real matched graph proves an input-connection intervention."""
    from .stock_gen_psi_matrix import _nodes
    for state in (enabled, unwired):
        _nodes(state['identity'])
        require(state['training_started'] is False, 'inhibition_pair_training_started')
    left = deepcopy(enabled['identity']['model']); right = deepcopy(unwired['identity']['model'])
    m = job['configuration']['model']
    targets = {f"$.Dendrite{1 if m['branch'] else r['input_index']+1}_{m['inputs'][r['input_index']]['attachment']+r['offset']}.InhSynapse1:Input"
               for r in m['inhibition']}
    removed = [r for r in left['bindings'] if r['kind'] == 'stimulus_port' and r['target'] in targets]
    require(len(removed) == len(targets) and all(r['source'] == 'burst' and r['slot'] == '0' for r in removed),
            'inhibition_pair_missing_active_connections')
    left['bindings'] = [r for r in left['bindings'] if r not in removed]
    require(left == right, 'inhibition_pair_other_effective_physics_changed')
    return dict(enabled_model=enabled['identity']['sha256'], unwired_model=unwired['identity']['sha256'],
                disabled_connections=len(removed), all_other_effective_graph_equal=True,
                scientific_verdict=None)
