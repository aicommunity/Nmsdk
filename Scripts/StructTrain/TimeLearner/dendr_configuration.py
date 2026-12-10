"""Complete cold Native declarations for the finite dendritic study.

This producer does not launch a process or admit a Train. Numerical admission,
source confirmation, resource pilots and final-verification capability remain
separate gates. The 60-presentation F reserve is outside the search actor.
"""
from copy import deepcopy

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import require
from .native_pipeline_worker import validate_job


def configuration(condition, corpus, kernel, run_id):
    require(condition['kind'] == 'dendr_timelearner2_method_condition' and condition['schema_version'] == 1 and
            condition['method'] in ('classic', 'branch') and condition['normalization'] in ('ns', 'rs') and
            condition['variant'] in ('B', 'F', 'F1', 'F5') and type(run_id) is str and bool(run_id),
            'dendr_native_condition_identity')
    frequency = corpus['frequency_hz']; capacity = condition['receiver_capacity_f']
    require(corpus['kind'] == 'dendr_timelearner2_measured_common_corpus' and
            corpus['nominal_span_ms'] == condition['nominal_span_ms'] and frequency in (2000, 20000),
            'dendr_native_corpus_identity')
    branch = condition['method'] == 'branch'; training = condition['training']; initial = condition['initial_state']
    profile = ('branch' if branch else 'independent')+('_c1000pf' if capacity == 1e-9 else '_c25pf')
    require(capacity in (1e-9, 25e-12) and kernel['id'] == profile and kernel['complete'] is True and
            kernel['branch'] == branch and kernel['receiver_capacity_f'] == capacity and
            training['synchronization_tolerance_s'] == kernel['soma_features'][0]['suggested_sync_tolerance_s'],
            'dendr_native_receiver_and_frozen_timing')
    target = corpus['patterns'][0]; require(target['id'] == 'matrix_0' and target['role'] == 'target',
                                         'dendr_native_target')
    attachments = initial['passive_attachments']; limit = training['physical_packet_limit']
    search_probes = training['maximum_search_logical_probes']; reserve = training['reserved_final_and_restore_presentations']
    require(len(attachments) == 4 and attachments[-1] == 1 and
            training['reference_logical_probes'] == 4 and training['packets_per_composite_group'] == 6 and
            limit in (128, 512, 2048) and reserve == (0 if condition['variant'] == 'B' else 60) and
            (4+search_probes)*6+reserve <= limit and limit-((4+search_probes)*6+reserve) < 6 and
            initial['physical_receiving_banks'] == (len(set(attachments)) if branch else 4) and
            initial['synapses_per_physical_bank'] == 1 and initial['resistance_ohm'] == 86e6,
            'dendr_native_physical_budget_and_initial_banks')
    maximum_length = training['maximum_passive_length']
    require(all(type(v) is int and 1 <= v <= maximum_length for v in attachments), 'dendr_native_initial_geometry')
    inputs = [dict(attachment=v, synapses=1, resistance=86e6) for v in attachments]
    bounds = []
    for i, value in enumerate(attachments):
        anchor = i == 3
        bounds.append(dict(minimum_length=value if anchor else 1, maximum_length=value if anchor else maximum_length,
            minimum_synapses=1, maximum_synapses=128 if condition['normalization'] == 'ns' and not anchor else 1,
            minimum_resistance=86e6 if anchor or condition['normalization'] == 'ns' else 8.6e6,
            maximum_resistance=86e6 if anchor or condition['normalization'] == 'ns' else 860e6))
    samples = frequency*3//2+1; groups = 4+search_probes
    model = dict(schema_version=2, branch=branch, frequency_hz=frequency,
        neuron_class=kernel['receiver_neuron_class'], dataset_class='NDatasetMatrix',
        generator_class='NPulseGeneratorTransit', neuron_structure_mode=2,
        normalization='N0' if condition['normalization'] == 'ns' else 'N1', inputs=inputs,
        initial_isi=deepcopy(target['isi_s']), allocated_cable_lengths=[max(attachments)] if branch else attachments[:],
        maximum_cable_length=maximum_length, preserve_allocated_cable=False,
        maximum_resistance_ratio=86., configured_minimum_resistance=8.6e6, inhibition=[],
        scale_inhibition_with_input=True, allow_muted_input_baseline=False, initial_threshold=1.)
    # This is the existing declared full-frame candidate policy. The original
    # per-input reference windows stay tied to measured physical source events.
    windows = [dict(begin=max(0., t/frequency-.001), end=t/frequency+.06)
               for t in target['expected_source_ticks']]
    context = dict(schema_version=1, comparison_radius_ticks=1, maximum_samples=samples,
        maximum_total_samples=samples*6, maximum_native_probes=6, time_comparison_tolerance=1e-10,
        baseline_absolute=1e-12, repeatability_absolute=1e-10, repeatability_relative=0.,
        influence_absolute=1e-6, influence_relative=0.)
    policy = dict(schema_version=2, policy_id='declared-native-envelope-window-v2',
        coordinate_mode='declared_native_frame_interval', seed_rule='immutable_reference_full_before',
        proposals_per_logical_request=1, maximum_feature_terms=4096,
        inputs=[dict(hard_first_frame=0, hard_last_frame=samples-1, maximum_window_frames=samples,
            base_left_guard_frames=0, base_right_guard_frames=0, delay_frames_per_segment=0,
            length_guard_frames=0, resistance_change_guard_frames=0, synapse_count_guard_frames=0,
            capacitance_change_guard_frames=0) for _ in range(4)])
    composite = dict(schema_version=2, method_id='declared-window-basin-necessity-v1',
        context_policy=context, geometry_policy=dict(schema_version=1, maximum_inputs=4,
            maximum_samples=samples, maximum_total_samples=samples*6, repeatability_absolute=1e-10),
        attempt_limits=dict(maximum_groups=groups, maximum_native_probes=groups*6,
            maximum_total_samples=groups*6*samples), maximum_group_model_seconds=20.,
        maximum_group_wall_seconds=1800., maximum_total_primary_bytes=32*1024**3,
        candidate_window_policy=policy)
    return dict(kind='timelearner_native_cold_configuration', schema_version=9,
        terminal_base_schema_version=8, base_schema_version=1,
        terminal_selection=dict(schema_version=1, maximum_wall_seconds=30.),
        invalid_measurement_recovery='advance_rejected_candidate_window', model=model,
        stimulus_profile=dict(generator_class='NPulseGeneratorTransit', amplitude=1., pulse_length=.001,
            frequency_hz=frequency, frequency_deviation=0., use_transit_signal=False, use_pattern_output=False),
        run_id=run_id, protocol_revision='dendr-timelearner2-declared-window-v1', sample_id='matrix_0',
        duration=1.5, maximum_sample_gap=1/frequency, minimum_amplitude=1e-6, maximum_samples=samples,
        record_spikes=False, peak_selection='isolated_window', windows=windows,
        search=dict(bounds=bounds, maximum_candidates_per_input=search_probes, maximum_edits=search_probes*8+2,
            maximum_invalid_observations=4, maximum_probes=search_probes, maximum_sweeps=search_probes,
            resistance_subdivision_depth=8, tolerances=dict(amplitude_absolute=training['amplitude_absolute_tolerance'],
                amplitude_relative=training['amplitude_relative_tolerance'], sync=training['synchronization_tolerance_s'])),
        maximum_reference_probes=4, maximum_invalid_reference_probes=0,
        maximum_model_seconds=float(limit*2), maximum_wall_seconds=86400., composite_measurement=composite)


def native_job(condition, corpus, kernel, archive, run_id):
    require(archive['kind'] == 'timelearner_model_archive' and archive['schema_version'] in (1, 2) and
            archive['metadata']['state_kind'] == 'model_spec' and archive['metadata']['training']['status'] == 'not_trained',
            'dendr_native_untrained_profile_archive')
    config = configuration(condition, corpus, kernel, run_id)
    job = dict(kind='timelearner_native_training_job', schema_version=1,
        owner_class='NNeuronTimeLearner'+('Branch' if config['model']['branch'] else ''),
        implementation_id='dendr-timelearner2-native-v1', configuration=config, profile_archives=[archive],
        optional_modes=dict(sync_capacitance_trim=0, post_train_tuning=False, auto_calibrate_threshold=False),
        calculate_mode=0, structure_build_mode=1,
        maximum_model_ticks=int((config['maximum_model_seconds']+30)*corpus['frequency_hz']))
    job['sha256'] = digest(job)
    validate_job('preflight', job)
    return job
