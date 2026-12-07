"""Measured-reference stock N4 cold7 pilot, with original mathematical tolerances.

Cold characterization supplies window proposals and physical readback only.
New Train captures its own references; no learned model or certificate is seeded.
"""
from copy import deepcopy
from pathlib import Path
import os

from .candidate_window_contract import GRID_TAGS, POLICY_ID, calculate_window
from .candidate_window_package_evidence import audit_candidate_window_package
from .collector_provenance import frozen_digest
from .composite_configuration import METHOD
from .composite_primary import filesystem_primary_resolver
from .contained_process import inspect
from .native_calibration_worker import _signed, _write
from .native_characterization import audit_execution
from .native_evidence import count, equal, load, number, require
from .native_pipeline_worker import audit_run_manifest, run_job, validate_job
from .native_process_policy import policy_for_reservation
from .model_identity import canonical_model_sha256 as digest
from .n1_protocol_robustness import _signed as _resign
from .process_runner import verify_runtime
from .resource_reservations import Reservations
from .stock_cold_characterization import jobs as characterization_jobs
from .stock_phasea_preflight import audit_stock_profile
from .stock_threshold_study import _condition, audit_final_stock

ALGORITHMS = {
    1: 'stock-measured-reference-cold7-N4-N1-pilot-v1',
    2: 'stock-measured-reference-cold8-N4-N1-pilot-v1',
    3: 'stock-observation-domain-cold8-N4-N1-pilot-v1',
    4: 'stock-observation-domain-cold8-N4-N0-control-v1',
}


def _frame(time, frequency):
    value = number(time);frame = round(value*frequency)
    require(frame >= 0 and equal(value, frame/frequency), 'stock_cold7_reference_not_on_native_grid')
    return frame


def training_execution_limits(configuration, finalization_seconds=0.):
    """Bound process lifetime separately from the unchanged native search budget.

Zero preserves historical equal-deadline execution. A positive, explicitly
    declared allowance covers process startup and native stop/export of diagnostic
    DATA; it never changes the configuration passed to the learner.
"""
    native = number(configuration['maximum_wall_seconds'])
    allowance = number(finalization_seconds)
    require(native > 0. and allowance >= 0., 'stock_cold7_invalid_execution_limits')
    timeout = number(native+allowance)
    return dict(kind='timelearner_stock_training_execution_limits', schema_version=1,
        native_search_wall_seconds=native, process_finalization_seconds=allowance,
        process_maximum_wall_seconds=timeout)


def validate_candidate_envelopes(config, origins, *, full_observation=False):
    """Arithmetic admission on diagnostic coordinates, not a measurement proof.

The native reference seed is the measured peak/plateau, not the configured
reference window. A singleton maximum therefore needs nonzero proposal guards.
New Train still obtains every authoritative grid/reference itself.
"""
    model = config['model']
    initial = [dict(length=p['attachment'], synapses=p['synapses'], resistance=p['resistance'])
        for p in model['inputs']]
    grid = dict(frequency_hz=model['frequency_hz'],
        source_origin='diagnostic-coordinate-admission-only',
        source_pattern_binding=digest(model['initial_isi']),
        source_profile_binding=digest(config['stimulus_profile']), **GRID_TAGS)
    extremes = [initial]
    for length in ('minimum_length', 'maximum_length'):
        for resistance in ('minimum_resistance', 'maximum_resistance'):
            extremes.append([dict(length=b[length], synapses=1, resistance=b[resistance])
                for b in config['search']['bounds']])
    for origin in origins:
        seed = dict(input_index=origin['input_index'], first_frame=origin['assigned_peak_frame'],
            last_frame=origin['assigned_plateau_last_frame'], frame_count=origin['sample_count'],
            grid=grid, initial_parameters=initial, initial_capacitance=None)
        for parameters in extremes:
            facts = dict(grid=grid, declared_maximum_samples=config['maximum_samples'],
                parameters=parameters, capacitance=None)
            result = calculate_window(config['composite_measurement']['candidate_window_policy'], seed, facts)
            if full_observation:
                require(result['first_frame'] == 0 and result['last_frame'] == origin['sample_count']-1,
                    'stock_observation_domain_must_not_shift_with_candidate')


def prepare(source, runtime_path, output):
    source = Path(source).resolve(strict=True);output = Path(output)
    require(not output.exists(), 'stock_cold7_preparation_exists')
    runtime = load(Path(runtime_path));verify_runtime(runtime)
    index = load(source/'index.json');expected = characterization_jobs()
    require(index['kind'] == 'timelearner_stock_cold_characterization_result' and
        index['schema_version'] == 1 and index['training_started'] is False and
        {r['name'] for r in index['rows']} == set(expected) and len(index['rows']) == 8,
        'stock_cold7_requires_complete_cold_characterization')
    declarations, origins, identities = {}, {}, {}
    for topology in ('Classic', 'Branch'):
        windows, policies, origin = [], [], []
        for i in range(4):
            name = topology+'-cold-stock-input'+str(i);folder = source/'runs'/name
            job = load(folder/'input/job.json')
            require(job == expected[name], 'stock_cold7_characterization_declaration_changed')
            manifest = audit_run_manifest(folder/'run-manifest.json')
            require(manifest['run_evidence_consistent'], 'stock_cold7_characterization_run_invalid')
            probe = audit_execution(folder/'native')
            require(probe['observation_valid'] and probe['observation_complete'],
                'stock_cold7_characterization_peak_invalid')
            recorded_runtime = load(folder/'process/runtime.json')
            require(recorded_runtime['source_closure'] == runtime['source_closure'] and
                recorded_runtime['executable']['sha256'] == runtime['executable']['sha256'],
                'stock_cold7_characterization_runtime_changed')
            identity = load(folder/'native/initial-state.json')['identity']
            audit_stock_profile(identity, branch=topology == 'Branch')
            require(identity == identities.setdefault(topology, identity),
                'stock_cold7_characterization_initial_graph_changed')
            packet_path = folder/'native/probe_trial_1.json';packet = load(packet_path)
            observation = packet['observation']
            require(len(observation['peaks']) == 1, 'stock_cold7_assigned_peak_count')
            peak = observation['peaks'][0]
            require(peak['input_id'] == 'input'+str(i) and peak['stimulus_id'] == 'pulse'+str(i)
                and peak['validity'] == 'valid', 'stock_cold7_assigned_peak_changed')
            events = [e for e in observation['stimuli'] if e['id'] == peak['stimulus_id']]
            require(len(events) == 1, 'stock_cold7_actual_onset_missing')
            onset = _frame(events[0]['time'], 2000);vertex = _frame(peak['time'], 2000)
            delay = vertex-onset
            require(delay > 0 and onset >= 2 and equal(peak['delay_from_stimulus'], delay/2000),
                'stock_cold7_reference_latency_invalid')
            # Source samples define the initial interval, not a learned target.
            windows.append(dict(begin=(onset-2)/2000, end=(vertex+51)/2000))
            # Total L=1 latency is only an initial linear proposal hypothesis.
            # No derivative/monotonicity or measured-candidate claim follows.
            policies.append(dict(delay_frames_per_segment=delay,
                base_left_guard_frames=40, base_right_guard_frames=40,
                length_guard_frames=0, synapse_count_guard_frames=0,
                # Keep every declared unchanged/min/max corner above frame1.
                # This bounds a proposal, not the physical timing uncertainty.
                resistance_change_guard_frames=min(5, max(0, (vertex-1-40)//4)),
                capacitance_change_guard_frames=0,
                hard_first_frame=1, hard_last_frame=3600, maximum_window_frames=160))
            origin.append(dict(input_index=i, actual_onset_frame=onset, assigned_peak_frame=vertex,
                assigned_plateau_last_frame=_frame(peak['plateau_end'], 2000),
                sample_count=observation['sample_count'],
                captured_characterization_amplitude=peak['amplitude'],
                packet=frozen_digest(packet_path, 256*1024**2),
                trace=frozen_digest(packet_path.with_suffix('.csv'), 256*1024**2)))
        name = topology+'-stock-cold7-N1'
        config = dict(kind='timelearner_native_cold_configuration', schema_version=7, base_schema_version=1,
            model=deepcopy(expected[topology+'-cold-stock-input0']['model']),
            stimulus_profile=deepcopy(expected[topology+'-cold-stock-input0']['stimulus_profile']),
            run_id=name, protocol_revision='stock-measured-reference-cold7-pilot-v1', sample_id='phasea-target',
            duration=1.8, maximum_sample_gap=.0005, minimum_amplitude=1e-6,
            maximum_samples=3605, record_spikes=False, peak_selection='isolated_window', windows=windows,
            maximum_reference_probes=8, maximum_invalid_reference_probes=0,
            maximum_model_seconds=7200., maximum_wall_seconds=1800.,
            search=dict(maximum_probes=128, maximum_edits=1280, maximum_candidates_per_input=128,
                maximum_sweeps=4, maximum_invalid_observations=4, resistance_subdivision_depth=8,
                bounds=[dict(minimum_length=1, maximum_length=100 if i < 3 else 1,
                    minimum_synapses=1, maximum_synapses=1,
                    minimum_resistance=1e6 if i < 3 else 86e6, maximum_resistance=86e6) for i in range(4)],
                tolerances=dict(amplitude_absolute=1e-5, amplitude_relative=0., sync=.02)),
            composite_measurement=dict(schema_version=2, method_id=METHOD,
                context_policy=dict(schema_version=1, comparison_radius_ticks=1, maximum_samples=3605,
                    maximum_total_samples=21630, maximum_native_probes=6, time_comparison_tolerance=1e-10,
                    baseline_absolute=1e-12, repeatability_absolute=1e-10, repeatability_relative=0.,
                    influence_absolute=1e-6, influence_relative=0.),
                geometry_policy=dict(schema_version=1, maximum_inputs=4, maximum_samples=3605,
                    maximum_total_samples=21630, repeatability_absolute=1e-10),
                attempt_limits=dict(maximum_groups=512, maximum_native_probes=3072, maximum_total_samples=11074560),
                maximum_group_model_seconds=20., maximum_group_wall_seconds=300.,
                maximum_total_primary_bytes=512*1024**2,
                candidate_window_policy=dict(schema_version=1, policy_id=POLICY_ID,
                    seed_rule='immutable_reference_full_before', coordinate_mode='relative_native_frame_interval',
                    proposals_per_logical_request=1, maximum_feature_terms=4096, inputs=policies)))
        validate_candidate_envelopes(config, origin)
        job = _signed(dict(kind='timelearner_native_training_job', schema_version=1,
            owner_class='NNeuronTimeLearner'+('Branch' if topology == 'Branch' else ''),
            implementation_id='stock-measured-reference-cold7-N4-N1-pilot-v1', configuration=config,
            profile_archives=[], optional_modes=dict(sync_capacitance_trim=0, post_train_tuning=False,
                auto_calibrate_threshold=False), calculate_mode=0, structure_build_mode=1,
            maximum_model_ticks=14400000))
        validate_job('preflight', job);validate_job('train', job)
        declarations[name] = job;origins[name] = origin
    output.mkdir(parents=True)
    for directory in ('jobs', 'conditions', 'initial'):(output/directory).mkdir()
    code = dict(pulse_core=runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head'],
        rdk_core=runtime['source_closure']['Rdk']['head'], console_driver=runtime['source_closure']['root']['head'])
    for name, job in declarations.items():
        topology = name.split('-')[0]
        _write(output/'jobs'/(name+'.json'), job)
        _write(output/'initial'/(name+'.json'), identities[topology])
        _write(output/'conditions'/(name+'.json'), _condition(job, identities[topology], code, runtime,
            algorithm_id='stock-measured-reference-cold7-N4-N1-pilot-v1'))
    _write(output/'runtime.json', runtime)
    _write(output/'reference-origin.json', dict(characterization=origins,
        references_recaptured_by_new_train=True, learned_state_imported=False,
        delay_model_is_initial_total_latency_hypothesis=True, scientific_verdict=None))
    result = dict(kind='timelearner_stock_candidate_window_plan', schema_version=1,
        jobs={name:job['sha256'] for name,job in declarations.items()}, scientific_verdict=None)
    _write(output/'index.json', result)
    return result


def recovery_declaration(job, name):
    """Upgrade only the explicit rejection policy; retain the measured objective."""
    validate_job('train', job)
    require(job == _resign(job), 'stock_cold8_source_job_digest')
    config = job['configuration']
    require(config['schema_version'] == 7 and len(config['model']['inputs']) == 4 and
        config['model']['normalization'] == 'N1' and
        config['search']['tolerances'] == dict(amplitude_absolute=1e-5, amplitude_relative=0., sync=.02) and
        config['minimum_amplitude'] == 1e-6 and config['search']['maximum_invalid_observations'] > 0 and
        job['profile_archives'] == [], 'stock_cold8_requires_original_strict_N4')
    changed = deepcopy(job)
    changed['configuration'].update(schema_version=8, run_id=name,
        invalid_measurement_recovery='advance_rejected_candidate_window')
    changed = _resign(changed)
    validate_job('preflight', changed);validate_job('train', changed)
    return changed


def observation_domain_declaration(job, origins):
    """Measure assigned basins over the recorded domain, never the global max.

    Reference amplitudes, reference capture windows and all model/search values
    stay unchanged. The existing native recipe encodes a zero-shift, full-domain
    proposal; every candidate still needs the native full/omission proof.
    """
    validate_job('train', job)
    require(job == _resign(job) and job['configuration']['schema_version'] == 8,
        'stock_observation_domain_requires_signed_cold8')
    changed = deepcopy(job);config = changed['configuration']
    require(type(origins) is list and len(origins) == len(config['model']['inputs']),
        'stock_observation_domain_reference_dimensions')
    rows = config['composite_measurement']['candidate_window_policy']['inputs']
    for index, (origin, row) in enumerate(zip(origins, rows)):
        first = count(origin['assigned_peak_frame']);last = count(origin['assigned_plateau_last_frame'])
        size = count(origin['sample_count'])
        require(count(origin['input_index']) == index and 0 < first <= last < size-1 and
            size <= config['maximum_samples'], 'stock_observation_domain_reference_frame_bounds')
        row.update(delay_frames_per_segment=0, length_guard_frames=0, synapse_count_guard_frames=0,
            resistance_change_guard_frames=0, capacitance_change_guard_frames=0,
            hard_first_frame=0, hard_last_frame=size-1, maximum_window_frames=size,
            base_left_guard_frames=first, base_right_guard_frames=size-1-last)
    config['run_id'] += '/recorded-observation-domain'
    changed = _resign(changed)
    validate_job('train', changed);validate_job('preflight', changed)
    validate_candidate_envelopes(config, origins, full_observation=True)
    return changed


def prepare_recovery(source, runtime_path, output, *, full_observation=False):
    """Rebind an audited cold7 declaration, never an old learned state.

    Earlier measured coordinates are proposal hypotheses only. The new native
    preflight must reproduce the complete cold identity; Train recaptures every
    reference. Cross-runtime reuse does not attest new measurement validity.
    """
    source = Path(source).resolve(strict=True);output = Path(output)
    require(type(full_observation) is bool, 'stock_observation_domain_flag')
    plan_version = 3 if full_observation else 2
    require(not output.exists(), 'stock_cold8_preparation_exists')
    index = load(source/'index.json');old_runtime = load(source/'runtime.json')
    require(index['kind'] == 'timelearner_stock_candidate_window_plan' and index['schema_version'] == 1 and
        set(index['jobs']) == {'Classic-stock-cold7-N1', 'Branch-stock-cold7-N1'},
        'stock_cold8_original_plan_inventory')
    runtime = load(Path(runtime_path));verify_runtime(runtime)
    def code(r):
        return dict(pulse_core=r['source_closure']['Libraries/Nmsdk-PulseLib']['head'],
            rdk_core=r['source_closure']['Rdk']['head'], console_driver=r['source_closure']['root']['head'])
    origins = load(source/'reference-origin.json')
    require(origins['references_recaptured_by_new_train'] is True and origins['learned_state_imported'] is False,
        'stock_cold8_original_reference_scope')
    prepared = []
    before = {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}
    for old_name, expected_hash in index['jobs'].items():
        old = load(source/'jobs'/(old_name+'.json'))
        require(old['sha256'] == expected_hash, 'stock_cold8_original_job_changed')
        identity = load(source/'initial'/(old_name+'.json'))
        audit_stock_profile(identity, branch=old['configuration']['model']['branch'])
        require(load(source/'conditions'/(old_name+'.json')) ==
            _condition(old, identity, code(old_runtime), old_runtime,
                       algorithm_id='stock-measured-reference-cold7-N4-N1-pilot-v1'),
            'stock_cold8_original_condition_changed')
        validate_candidate_envelopes(old['configuration'], origins['characterization'][old_name])
        name = old_name.replace('-cold7-', '-cold8-')
        job = recovery_declaration(old, name)
        if full_observation:
            job = observation_domain_declaration(job, origins['characterization'][old_name])
        prepared.append((old_name, name, job, identity))
    require(before == {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}, 'stock_cold8_original_plan_changed_during_read')
    output.mkdir(parents=True)
    for directory in ('jobs', 'conditions', 'initial'):(output/directory).mkdir()
    for _, name, job, identity in prepared:
        _write(output/'jobs'/(name+'.json'), job)
        _write(output/'initial'/(name+'.json'), identity)
        _write(output/'conditions'/(name+'.json'), _condition(job, identity, code(runtime), runtime,
            algorithm_id=ALGORITHMS[plan_version]))
    _write(output/'runtime.json', runtime)
    _write(output/'reference-origin.json', dict(
        characterization={name:origins['characterization'][old_name] for old_name,name,_,_ in prepared},
        references_recaptured_by_new_train=True, learned_state_imported=False,
        delay_model_is_initial_total_latency_hypothesis=not full_observation, scientific_verdict=None))
    _write(output/'source-plan.json', dict(path=str(source), files=before,
        source_runtime=old_runtime, measured_coordinate_role='diagnostic_proposal_only',
        effective_native_preflight_required=True, scientific_verdict=None))
    result = dict(kind='timelearner_stock_candidate_window_plan', schema_version=plan_version,
        jobs={name:job['sha256'] for _,name,job,_ in prepared}, scientific_verdict=None)
    _write(output/'index.json', result)
    return result


def normalization_declaration(job, name):
    """Declare N0's integer search; preserve the cold physics and probe policy.

    This is a new condition, not an overlay on a learned N1 state. Resistance
    stays at each input's initial value; only non-anchor synapse counts may
    range from 1 to 128. Global budgets and all measurement tolerances remain
    those of the original N1 declaration.
    """
    validate_job('train', job)
    require(job == _resign(job), 'stock_n0_source_job_digest')
    config = job['configuration'];model = config['model'];bounds = config['search']['bounds']
    require(config['schema_version'] == 8 and model['normalization'] == 'N1' and
        len(model['inputs']) == len(bounds) == 4 and job['profile_archives'] == [] and
        config['invalid_measurement_recovery'] == 'advance_rejected_candidate_window' and
        config['search']['tolerances'] == dict(amplitude_absolute=1e-5, amplitude_relative=0., sync=.02) and
        config['minimum_amplitude'] == 1e-6 and
        all(p['synapses'] == 1 and b['minimum_synapses'] == b['maximum_synapses'] == 1
            for p, b in zip(model['inputs'], bounds)), 'stock_n0_requires_strict_cold_N1')
    require(bounds[-1]['minimum_length'] == bounds[-1]['maximum_length'] == model['inputs'][-1]['attachment'],
        'stock_n0_anchor_length_not_fixed')
    rows = config['composite_measurement']['candidate_window_policy']['inputs']
    require(len(rows) == 4 and all(r['hard_first_frame'] == 0 and
        r['maximum_window_frames'] == r['hard_last_frame']+1 and
        all(r[k] == 0 for k in ('delay_frames_per_segment', 'length_guard_frames',
            'synapse_count_guard_frames', 'resistance_change_guard_frames', 'capacitance_change_guard_frames'))
        for r in rows), 'stock_n0_requires_full_observation_domain')
    changed = deepcopy(job);c = changed['configuration']
    changed['implementation_id'] = ALGORITHMS[4]
    c.update(run_id=name, protocol_revision=ALGORITHMS[4])
    c['model']['normalization'] = 'N0'
    for i, (p, b) in enumerate(zip(c['model']['inputs'], c['search']['bounds'])):
        b.update(minimum_resistance=p['resistance'], maximum_resistance=p['resistance'],
            minimum_synapses=1, maximum_synapses=1 if i == 3 else 128)
    changed = _resign(changed)
    validate_job('preflight', changed);validate_job('train', changed)
    return changed


def prepare_normalization(source, runtime_path, output):
    """Derive a separately fingerprinted N0 cohort from a frozen N1 plan."""
    source = Path(source).resolve(strict=True);output = Path(output)
    require(not output.exists(), 'stock_n0_preparation_exists')
    index = load(source/'index.json');runtime = load(Path(runtime_path));verify_runtime(runtime)
    require(index['kind'] == 'timelearner_stock_candidate_window_plan' and index['schema_version'] == 3 and
        set(index['jobs']) == {'Classic-stock-cold8-N1', 'Branch-stock-cold8-N1'}, 'stock_n0_source_inventory')
    require(runtime == load(source/'runtime.json'), 'stock_n0_source_runtime_changed')
    code = dict(pulse_core=runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head'],
        rdk_core=runtime['source_closure']['Rdk']['head'], console_driver=runtime['source_closure']['root']['head'])
    origins = load(source/'reference-origin.json')
    require(origins['references_recaptured_by_new_train'] is True and origins['learned_state_imported'] is False,
        'stock_n0_original_reference_scope')
    before = {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}
    prepared = []
    for old_name, expected_hash in index['jobs'].items():
        old = load(source/'jobs'/(old_name+'.json'))
        require(old['sha256'] == expected_hash, 'stock_n0_original_job_changed')
        identity = load(source/'initial'/(old_name+'.json'))
        audit_stock_profile(identity, branch=old['configuration']['model']['branch'])
        require(load(source/'conditions'/(old_name+'.json')) ==
            _condition(old, identity, code, runtime, algorithm_id=ALGORITHMS[3]), 'stock_n0_original_condition_changed')
        name = old_name.removesuffix('-N1')+'-N0'
        job = normalization_declaration(old, name)
        validate_candidate_envelopes(job['configuration'], origins['characterization'][old_name], full_observation=True)
        prepared.append((old_name, name, job, identity))
    require(before == {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}, 'stock_n0_source_changed_during_read')
    output.mkdir(parents=True)
    for directory in ('jobs', 'conditions', 'initial'):(output/directory).mkdir()
    for _, name, job, identity in prepared:
        _write(output/'jobs'/(name+'.json'), job)
        _write(output/'initial'/(name+'.json'), identity)
        _write(output/'conditions'/(name+'.json'), _condition(job, identity, code, runtime, algorithm_id=ALGORITHMS[4]))
    _write(output/'runtime.json', runtime)
    _write(output/'reference-origin.json', dict(
        characterization={name:origins['characterization'][old_name] for old_name,name,_,_ in prepared},
        references_recaptured_by_new_train=True, learned_state_imported=False,
        delay_model_is_initial_total_latency_hypothesis=False, scientific_verdict=None))
    _write(output/'source-plan.json', dict(path=str(source), files=before, source_runtime=runtime,
        measured_coordinate_role='diagnostic_proposal_only', effective_native_preflight_required=True,
        changed_factor='normalization_search_actuator', native_search_budgets_unchanged=True, scientific_verdict=None))
    result = dict(kind='timelearner_stock_candidate_window_plan', schema_version=4,
        jobs={name:job['sha256'] for _,name,job,_ in prepared}, scientific_verdict=None)
    _write(output/'index.json', result)
    return result


def run(source, runtime_path, controller, case, output, *, preflight_only=False, finalization_seconds=0.):
    finalization_seconds = number(finalization_seconds)
    require(finalization_seconds >= 0., 'stock_cold7_invalid_execution_limits')
    require(not preflight_only or finalization_seconds == 0.,
        'stock_cold7_finalization_allowance_requires_train')
    source = Path(source).resolve(strict=True);output = Path(output).resolve()
    require(not output.exists(), 'stock_cold7_result_exists')
    require(not source.is_relative_to(output) and not output.is_relative_to(source),
        'stock_cold7_output_overlaps_preparation')
    index = load(source/'index.json')
    require(index['kind'] == 'timelearner_stock_candidate_window_plan' and count(index['schema_version']) in ALGORITHMS
        and case in index['jobs'], 'stock_cold7_unknown_plan_or_case')
    recovery = index['schema_version'] in (2, 3, 4)
    runtime = load(Path(runtime_path));verify_runtime(runtime)
    require(runtime == load(source/'runtime.json'), 'stock_cold7_runtime_changed')
    job_path = source/'jobs'/(case+'.json');job = load(job_path)
    validate_job('train', job)
    require(job['configuration']['schema_version'] == (8 if recovery else 7),
        'stock_candidate_plan_configuration_version_mismatch')
    execution_limits = training_execution_limits(job['configuration'], finalization_seconds)
    require(job['sha256'] == index['jobs'][case], 'stock_cold7_job_changed')
    expected_initial = load(source/'initial'/(case+'.json'))
    code = dict(pulse_core=runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head'],
        rdk_core=runtime['source_closure']['Rdk']['head'], console_driver=runtime['source_closure']['root']['head'])
    condition = load(source/'conditions'/(case+'.json'))
    require(condition == _condition(job, expected_initial, code, runtime,
        algorithm_id=ALGORITHMS[index['schema_version']]), 'stock_cold7_condition_changed')
    before = {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}
    output.mkdir(parents=True)
    _write(output/'condition.json', condition)
    controller_state = inspect(controller)
    require(controller_state['execution'] == 'running' and not controller_state['all_processes_closed']
        and controller_state['binding']['initial_main_pid'] == os.getpid(), 'stock_cold7_controller_not_owner')
    controller_memory = controller_state['memory_max']
    _write(output/'controller-limits-readback.json', controller_state)
    registry = Reservations(output/'leases.sqlite3', managed_units=True,
        capacity=dict(slots=1, memory_bytes=controller_memory+6*1024**3, disk_bytes=4*1024**3, tasks=512))
    lease = registry.reserve('stock-cold7-'+case, [dict(path=str(output/'runs'), access='write')],
        demands=dict(slots=1, memory_bytes=controller_memory+4*1024**3, disk_bytes=2*1024**3, tasks=256),
        controller_directory=str(controller), ttl_seconds=3600)
    policy = policy_for_reservation(registry, lease['token'], memory_bytes=4*1024**3, tasks=64)
    initial = run_job('preflight', job_path, None, runtime_path, output/'runs/preflight', 180., process_policy=policy)
    require(initial['execution'] == 'completed' and initial['validity'] == 'valid', 'stock_cold7_preflight_invalid')
    identity = load(output/'runs/preflight/native/initial-state.json')['identity']
    audit_stock_profile(identity, branch=job['configuration']['model']['branch'])
    require(identity == expected_initial, 'stock_cold7_initial_graph_changed')
    if preflight_only:
        require(inspect(output/'runs/preflight/process/contained')['all_processes_closed'],
            'stock_cold7_preflight_group_live')
        require(before == {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
            for p in sorted(source.rglob('*.json'))}, 'stock_cold7_preparation_changed')
        registry.release(lease['token'], note='Declared stock cold7 preflight closed; Train not started.')
        record = dict(kind='timelearner_stock_candidate_window_preflight_result', schema_version=1,
            case=case, execution=initial['execution'], validity=initial['validity'],
            initial_model_revision=identity['sha256'], condition_fingerprint=digest(condition['condition']),
            training_started=False, scientific_verdict=None)
        _write(output/'index.json', record)
        return record
    _write(output/'execution-limits.json', execution_limits)
    result = run_job('train', job_path, None, runtime_path, output/'runs/train',
        execution_limits['process_maximum_wall_seconds'], process_policy=policy)
    require(inspect(output/'runs/train/process/contained')['all_processes_closed'], 'stock_cold7_train_group_live')
    package_audit = None;package_path = None;physical_audit = None
    if result['validity'] == 'valid':
        audit_run_manifest(output/'runs/train/run-manifest.json')
        root = output/'runs/train/native'
        packages = [p for p in (root/'train_learned_state.json', root/'train_stopped_state.json') if p.is_file()]
        require(len(packages) == 1, 'stock_cold7_actual_terminal_package_required')
        package_path = packages[0]
        summary = load(package_path.with_name(package_path.name.replace('_state.json', '_summary.json')))
        package = load(package_path)
        physical_audit = audit_final_stock(expected_initial, package['neuron']['graph']['identity'])
        if recovery:
            from .candidate_window_package_evidence import audit_candidate_window_recovery_package
            package_reader = audit_candidate_window_recovery_package
        else:
            package_reader = audit_candidate_window_package
        package_audit = package_reader(package, summary=summary,
            external_resolver=filesystem_primary_resolver(root))
    registry.release(lease['token'], note='Cold Train native groups closed; execution and convergence remain distinct.')
    require(before == {p.relative_to(source).as_posix(): frozen_digest(p, 256*1024**2)
        for p in sorted(source.rglob('*.json'))}, 'stock_cold7_preparation_changed')
    record = dict(kind='timelearner_stock_candidate_window_training_result', schema_version=1,
        case=case, condition_fingerprint=digest(condition['condition']), execution=result['execution'],
        validity=result['validity'], package_audit=package_audit, physical_audit=physical_audit,
        package_path=None if package_path is None else package_path.relative_to(output).as_posix(),
        classification_assessed=False, scientific_verdict=None)
    _write(output/'index.json', record)
    return record
