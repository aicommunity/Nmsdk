"""Fresh post-restoration measurements, independently replayed from all CSVs.

This study verdict does not mint a production TrainingCertificate or reuse old
residuals. A complete unchanged cold graph and original reference amplitudes
are checked separately from runtime execution and the historical source audit.
"""
import csv
import io
from pathlib import Path

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import load, require, count, number
from .sample_timing import compare_timing, grid_rule, relative_plateau


def signed(value):
    return dict(value, sha256=digest(value))


def validate_job(job):
    fields = {'kind', 'schema_version', 'implementation_id', 'source_model_data', 'run_id',
              'passes', 'restoration_pair', 'maximum_model_ticks', 'maximum_wall_seconds', 'sha256'}
    require(type(job) is dict and set(job) == fields and job['kind'] == 'timelearner_native_postrestore_probe_job' and
            type(job['schema_version']) is int and job['schema_version'] == 1 and
            job['sha256'] == digest({k:v for k,v in job.items() if k != 'sha256'}), 'postrestore_job_schema_or_digest')
    require(type(job['passes']) is int and type(job['restoration_pair']) is bool and
            (job['passes'], job['restoration_pair']) in ((1, False), (2, True)), 'postrestore_finite_study_schedule')
    from .physical_model_data_evidence import audit_physical_model_data
    source = job['source_model_data']; audit_physical_model_data(source)
    require(source['schema_version'] in (1, 4) and source['source_boundary']['kind'] in
            ('timelearner_stopped_state', 'timelearner_completed_state', 'timelearner_closed_physical_snapshot') and
            job['implementation_id'] == source['implementation_id'], 'postrestore_actual_solo_source_required')
    require(type(job['run_id']) is str and bool(job['run_id']) and len(source['parameters']) == 4 and
            0 < number(job['maximum_wall_seconds']) <= 21600 and 0 < count(job['maximum_model_ticks']) <= 1000000000,
            'postrestore_job_scope_or_budget')
    reference_amplitudes(source)
    return source


def make_job(source, run_id, *, passes=2):
    groups = 4 if passes == 1 else 10; config = source['configuration']; frequency = config['model']['frequency_hz']
    job = signed(dict(kind='timelearner_native_postrestore_probe_job', schema_version=1,
        implementation_id=source['implementation_id'], source_model_data=source, run_id=run_id,
        passes=passes, restoration_pair=passes == 2,
        maximum_model_ticks=int((config['duration']+.01)*frequency*6*groups+frequency),
        maximum_wall_seconds=21600.))
    validate_job(job); return job


def reference_amplitudes(source):
    """Original captured DATA only; the source-evidence join stays mandatory."""
    metadata = source['neuron']['metadata']['training']
    values = metadata['captured_per_input']
    require(type(values) is list and len(values) == 4 and all(number(v) > 0 for v in values),
            'postrestore_original_reference_amplitudes_missing')
    if source['schema_version'] == 4:
        capture = source['capture_record']; require(capture['reference_complete'], 'postrestore_incomplete_initial_capture')
        refs = capture['references']
        require([r['id'] for r in refs] == [p['id'] for p in source['protocol']['inputs']] and
                [r['raw_potential'] for r in refs] == values, 'postrestore_capture_metadata_mismatch')
    return [number(v) for v in values]


def _schedule(job):
    result = [('restore_before', 3)] if job['restoration_pair'] else []
    result += [('pass'+str(p+1), i) for p in range(job['passes']) for i in range(4)]
    if job['restoration_pair']:result.append(('restore_after', 3))
    return result


def assess_pass(targets, measurements, *, relative, sync, protocol=None):
    """Use each input's initial amplitude and this pass's measured last input."""
    require(relative in (0., .01, .05) and number(sync) > 0 and len(targets) == len(measurements) == 4,
            'postrestore_criterion_declaration')
    if any(v is None for v in measurements):
        return dict(status='invalid_observation', within_tolerance=False, residuals=[])
    anchor = measurements[-1]; rows = []
    for i, (target, measured) in enumerate(zip(targets, measurements)):
        amplitude = number(number(measured['raw_potential'])-number(target)); tolerance = 1e-5+relative*abs(target)
        low, high, within_timing = compare_timing(grid_rule(protocol, sync) if protocol else None,
            sync, measured, anchor, measured.get('grid'), anchor.get('grid'), self_reference=i==3)
        rows.append(dict(input_index=i, target_raw_potential=target, measured_raw_potential=measured['raw_potential'],
            amplitude_residual=amplitude, amplitude_tolerance=tolerance, timing_residual_low=low,
            timing_residual_high=high, within_amplitude=abs(amplitude) <= tolerance,
            within_timing=within_timing))
    within = all(r['within_amplitude'] and r['within_timing'] for r in rows)
    return dict(status='within_tolerance' if within else 'outside_tolerance', within_tolerance=within, residuals=rows)


def _read_group(directory, row, source, run_id, used, streamed):
    from .matched_omission_portable import audit_portable_matched_evidence, _relative_path
    from .matched_omission_evidence import _trace, POLICY_FIELDS
    from .declared_window_basin_evidence import recompute_declared_basin_geometry
    from .response_domain_evidence import _same
    name = _relative_path(row['evidence']); require('/' not in name and name not in used, 'postrestore_group_file_reused')
    used.add(name); document = load(directory/name); primary = {}; protocol = source['protocol']; n = 4
    assigned = count(row['input_index']); channel = 0 if source['configuration']['model']['branch'] else assigned
    spec = document['specification']; contract = protocol['composite_measurement']
    for key, expected in dict(run_id=run_id, sample_id=protocol['sample_id'], protocol_revision=protocol['revision'],
        pattern_hash=protocol['pattern_hash'], input_id=protocol['inputs'][assigned]['id'],
        base_model_revision=source['model_revision'], model_epoch=0, assigned_input=assigned, channel=channel,
        routing=protocol['routing'], stimulus_ids=protocol['stimulus_ids'], stimulus_profile=protocol['stimulus_profile'],
        duration=source['configuration']['duration'], minimum_amplitude=protocol['minimum_amplitude']).items():
        _same(spec[key], expected)
    _same(document['policy'], contract['context_policy']); _same(row['geometry_policy'], contract['geometry_policy'])
    group = dict(group_id=spec['group_id'], assigned_input=assigned, assigned_channel=channel,
        physical_channel_paths=spec['physical_channel_paths'], source_pattern_sha256=spec['pattern_hash'],
        reset_binding=spec['reset_binding'], model_instance_binding=spec['model_instance_binding'],
        policy={k:document['policy'][k] for k in POLICY_FIELDS.split()})
    traces = []
    for index, record in enumerate(document['traces']):
        path = _relative_path(record['relative_path']); require('/' not in path and path not in used, 'postrestore_primary_file_reused')
        used.add(path); primary[path] = raw = (directory/path).read_bytes()
        if streamed:
            packet_name = str(Path(path).with_suffix('.json'))
            require(packet_name not in used and load(directory/packet_name) == record['native_evidence'],
                    'postrestore_streamed_native_packet_changed')
            used.add(packet_name)
        traces.append(_trace(record['native_evidence'], dict(path=path, presented_ordinals=record['presented_ordinals'],
            sha256=record['sha256']), raw, group, index, expected_input_id=spec['input_id']))
    portable = audit_portable_matched_evidence(document, primary)
    method = row['method_specification']
    require(method['schema_version'] == 2 and method['method_id'] == 'declared-window-basin-necessity-v1' and
            all(method[k] == spec[k] for k in ('group_id', 'input_id', 'assigned_input', 'channel')), 'postrestore_method_context')
    before, after = traces[0], traces[-1]; times = before['times']
    if protocol['schema_version'] == 5:
        policy = contract['candidate_window_policy']; declared = policy['inputs'][assigned]
        require(policy['schema_version'] == 2 and policy['policy_id'] == 'declared-native-envelope-window-v2' and
                policy['coordinate_mode'] == 'declared_native_frame_interval' and
                all(declared[k] == 0 for k in ('delay_frames_per_segment', 'base_left_guard_frames', 'base_right_guard_frames',
                    'length_guard_frames', 'synapse_count_guard_frames', 'resistance_change_guard_frames', 'capacitance_change_guard_frames')),
                'postrestore_window_not_predeclared')
        expected = dict(first_frame=declared['hard_first_frame'], last_frame=declared['hard_last_frame'])
        require(method['coordinate_mode'] == 'candidate_frame' and method['reference_time'] is None and
                method['candidate_frame'] == expected and 0 <= expected['first_frame'] < expected['last_frame'] < len(times) and
                expected['last_frame']-expected['first_frame']+1 <= declared['maximum_window_frames'], 'postrestore_window_frame_binding')
        begin, end = times[expected['first_frame']], times[expected['last_frame']]
    else:
        require(protocol['schema_version'] == 4 and method['coordinate_mode'] == 'reference_time' and
                method['candidate_frame'] is None and method['reference_time'] == contract['input_windows'][assigned],
                'postrestore_fixed_window_binding')
        window = method['reference_time']; begin = before['spec']['begin']+window['begin_offset']; end = before['spec']['begin']+window['end_offset']
    # Native context repeatability is separate from the geometry tolerance.
    for av, bv, ab, bb in zip(before['raws'], after['raws'], before['baseline'], after['baseline']):
        for x,y in zip(av,bv):
            a,b = number(x-ab),number(y-bb); p=document['policy']
            require(abs(a-b) <= p['repeatability_absolute']+p['repeatability_relative']*max(abs(a),abs(b)),
                    'postrestore_full_response_not_repeatable')
    shape = lambda t:dict(baseline=t['baseline'][channel], raw=t['raws'][channel])
    geometry = recompute_declared_basin_geometry(dict(schema_version=1, input_count=n, assigned_input=assigned,
        window_begin=begin, window_end=end, minimum_amplitude=protocol['minimum_amplitude']),
        row['geometry_policy'], times, shape(before), shape(after), [(i,shape(t)) for i,t in enumerate(traces[1:-1])])
    onset = before['packet']['observation']['stimuli'][assigned]['time']; selected = row['selection']; maximum=geometry['measured_maximum']
    causal = geometry['validity'] == 'valid' and (maximum['first_sample'] < before['event_frames'][assigned] or maximum['time'] < onset)
    if causal:
        require(selected == dict(status='causality_rejected', reasons=['basin_native_selected_peak_precedes_actual_assigned_event'],
            actual_assigned_onset=None, geometry=None), 'postrestore_pre_event_peak_promoted')
        measurement = None
    else:
        _same(selected, dict(status='completed', reasons=[], actual_assigned_onset=onset, geometry=geometry))
        origin = next(e['time'] for e in before['packet']['observation']['stimuli'] if e['id'] == protocol['origin_stimulus_id'])
        measurement = None if maximum is None else dict(raw_potential=maximum['raw_potential'],
            arrival=number(maximum['time']-origin), plateau_end=number(maximum['plateau_end']-origin))
        if measurement is not None and grid_rule(protocol):
            ordinal = protocol['stimulus_ids'].index(protocol['origin_stimulus_id'])
            frame = before['event_frames'][ordinal]
            require(times[frame] == origin, 'postrestore_grid_origin_not_at_callback')
            measurement['grid'] = relative_plateau(protocol, maximum, frame, times)
    return dict(phase=row['phase'], input_index=assigned, group_id=spec['group_id'], physical_windows=6,
        fresh_trial_ids=[r['native_evidence']['requested_specification']['trial_id'] for r in document['traces']],
        geometry_validity=geometry['validity'], measurement=measurement, portable=portable)


def audit(directory, job):
    from .native_pipeline_worker import _artifact_records
    source = validate_job(job); directory = Path(directory).resolve(strict=True)
    execution = load(directory/'execution.json'); require(execution['sha256'] == digest({k:v for k,v in execution.items() if k != 'sha256'}),
                                                         'postrestore_execution_digest')
    require(execution['kind'] == 'timelearner_native_postrestore_probe_execution' and execution['schema_version'] in (1, 2) and
            execution['execution'] == 'completed' and execution['job_sha256'] == job['sha256'] and load(directory/'job.json') == job and
            execution['source_model_data_sha256'] == source['sha256'] and execution['source_boundary'] == source['source_boundary'] and
            execution['model_revision'] == source['model_revision'] and execution['training_started'] is False and
            execution['search_executed'] is False and execution['controller_created'] is False and execution['model_unchanged'] is True and
            execution['training_certificate_eligible'] is False and execution['scientific_verdict'] is None and
            0 < execution['model_ticks'] <= job['maximum_model_ticks'], 'postrestore_execution_scope')
    names = _artifact_records(directory, execution); identity = load(directory/'initial-identity.json')
    streamed = execution['schema_version'] == 2
    if streamed:require(execution['raw_packets_streamed'] is True and execution['partial_samples_retained_on_failure'] is True,
                        'postrestore_streamed_primary_scope')
    require(identity == source['neuron']['graph']['identity'], 'postrestore_cold_import_changed_graph')
    schedule = _schedule(job); require([(r['phase'],r['input_index']) for r in execution['groups']] == schedule,
                                     'postrestore_fresh_pass_inventory')
    used = {'job.json', 'initial-identity.json', 'mask-restorations.json'}
    groups = [_read_group(directory, row, source, job['run_id'], used, streamed) for row in execution['groups']]
    require(names == used, 'postrestore_unexpected_or_missing_artifact')
    trial_ids = [t for g in groups for t in g['fresh_trial_ids']]
    require(len(trial_ids) == len(set(trial_ids)) == execution['native_probes'] == len(schedule)*6,
            'postrestore_repeated_or_miscounted_physical_window')
    restorations = load(directory/'mask-restorations.json'); require(restorations['sha256'] == digest({k:v for k,v in restorations.items() if k != 'sha256'}),
                                                                  'postrestore_mask_readback_digest')
    require(restorations['restorations'] == [dict(trial_id=t, model_revision=source['model_revision'], full_nodes_and_bindings_equal=True)
        for t in trial_ids], 'postrestore_full_graph_restoration_missing')
    targets = reference_amplitudes(source); sync = source['configuration']['search']['tolerances']['sync']; criteria = {}
    for name, relative in [('F',0.), ('F1',.01), ('F5',.05)]:
        passes = [assess_pass(targets, [g['measurement'] for g in groups if g['phase'] == 'pass'+str(i+1)],
                             relative=relative, sync=sync, protocol=source['protocol']) for i in range(job['passes'])]
        criteria[name] = dict(passes=passes, all_declared_passes_within_tolerance=all(p['within_tolerance'] for p in passes),
            fresh_two_pass_convergence=job['passes'] == 2 and all(p['within_tolerance'] for p in passes))
    return dict(kind='dendr_timelearner2_postrestore_measurement_audit', schema_version=1, model_revision=source['model_revision'],
        source_boundary=source['source_boundary'], physical_windows=len(trial_ids), passes=job['passes'], criteria=criteria,
        original_reference_amplitudes=targets, synchronization_tolerance_s=sync, groups=groups,
        all_csvs_and_native_groups_independently_recomputed=True, full_graph_checked_after_every_window=True,
        source_evidence_join_still_required=True, native_execution_attestation_still_required=True,
        training_certificate_eligible=False, scientific_trains=0, scientific_verdict=None)
