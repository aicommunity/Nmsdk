"""A short causal control of a saved M4 recognizer, without new training.

Compare the original target with a delayed fourth impulse after a native reset
before each trial. Both full windows include at least two seconds after the
last input. The changed pattern is a foil, never a replacement training target.
"""
from copy import deepcopy
from pathlib import Path

from .model_identity import canonical_model_sha256 as sha
from .native_evidence import equal, load, number, require
from .native_pipeline_worker import audit_execution, validate_job
from .physical_model_data_evidence import audit_physical_model_data
from .runtime import file_record


PROTOCOL = 'frozen_M4_reset_original_vs_delayed_fourth_v1'


def declare_job(original, run_id, *, order='target_first'):
    """Declare one original positive and one late-fourth negative control."""
    model = original['source_model_data']
    validate_job('physical-model-evaluate', original, (model,))
    require(type(run_id) is str and bool(run_id.strip()), 'fourth_reset_run_id')
    require(order in ('target_first', 'foil_first'), 'fourth_reset_order')
    require(number(model['configuration']['model']['frequency_hz']) == 2000,
            'fourth_reset_unverified_frequency')
    targets = [t for t in original['trials'] if t['label'] == 'target']
    require(len(targets) == 1 and targets[0]['pattern_isi'] == [.01, .08, .16, .24]
            and model['configuration']['model']['initial_isi'] == [.01, .08, .16, .24],
            'fourth_reset_requires_original_M4_target')
    require(all(t['reset_policy'] == 'reset_per_trial' and
                t['record_threshold_potential'] is True for t in original['trials']),
            'fourth_reset_requires_audited_reset_source')
    threshold = audit_physical_model_data(model, frozen=True)['effective_threshold']
    target = deepcopy(targets[0])
    target.update(run_id=run_id, trial_id=run_id+'/original-target', duration=3.,
                  maximum_samples=6005, reset_policy='reset_per_trial',
                  record_threshold_potential=True)
    foil = deepcopy(target)
    pattern = [.01, .08, .16, .72]
    sample = 'fourth-reset-delayed-960ms'
    require(all(t['label'] == 'foil' and t['pattern_isi'] == pattern and
                t['pattern_hash'] == sha(pattern) for t in original['trials']
                if t['sample_id'] == sample),
            'fourth_reset_sample_identity_collision')
    foil.update(trial_id=run_id+'/delayed-fourth', sample_id=sample, label='foil',
                pattern_isi=pattern, pattern_hash=sha(pattern))
    job = deepcopy(original)
    job.pop('sha256')
    job.update(run_id=run_id, trials=([target, foil] if order == 'target_first' else [foil, target]),
               coverage_policy='per_trial_windows',
               maximum_model_ticks=12008)
    job['sha256'] = sha(job)
    validate_job('physical-model-evaluate', job, (model,))
    require(job['source_model_data'] == model, 'fourth_reset_changed_saved_model')
    design = dict(protocol_id=PROTOCOL, order=order, frequency_hz=2000, pulse_count=4,
        original_pattern_isi=target['pattern_isi'], foil_pattern_isi=foil['pattern_isi'],
        original_fourth_from_first_ticks=960, delayed_fourth_from_first_ticks=1920,
        observation_seconds_per_trial=3., quiet_tail_minimum_seconds=2.,
        reset_policy='reset_per_trial', fixed_threshold=threshold,
        source_model_revision=model['model_revision'],
        source_model_data_sha256=model['sha256'],
        original_first_three_inputs_must_match=True,
        compare_recorded_signals_before_first_differing_input=True,
        response_before_delayed_fourth_must_be_measured=True,
        initial_target_changed=False, training_performed=False,
        threshold_selected=False, independent_holdout=False,
        scientific_verdict=None)
    return job, design


def analyze(native_directory):
    """Read actual complete trials; a late target spike alone proves no cause."""
    from .frozen_fourth_pulse_analysis import compare_probe_prefix
    directory = Path(native_directory).resolve(strict=True)
    paths = [directory/n for n in
             ('job.json', 'execution.json', 'evaluation.json', 'trial-0.json', 'trial-1.json')]
    before = {p.name:file_record(p) for p in paths}
    job = load(directory/'job.json')
    model = job['source_model_data']
    order = 'target_first' if job['trials'][0]['label'] == 'target' else 'foil_first'
    expected, design = declare_job(job, job['run_id'], order=order)
    require(job == expected, 'fourth_reset_job_outside_declared_protocol')
    audit = audit_execution('physical-model-evaluate', directory, job, (model,))
    require(audit['frozen_model_verified'] and audit['metrics']['validity'] == 'valid'
            and len(audit['metrics']['trials']) == 2, 'fourth_reset_full_run_invalid')
    observations = [load(directory/f'trial-{i}.json') for i in range(2)]
    # A within-run comparison can expose retained event history even when the
    # physical subtree was reset. It is diagnostic only. Causal conclusions use
    # first trials of the two independently initialized, reversed-order jobs.
    prefix = compare_probe_prefix(*observations, model)
    rows = []
    for observation, metric in zip(observations, audit['metrics']['trials']):
        inputs = [number(t) for t in observation['stimulus_times']]
        require(len(inputs) == 4 and equal(inputs[-1]-inputs[0],
                .48 if metric['label'] == 'target' else .96),
                'fourth_reset_actual_input_interval_changed')
        quiet = number(observation['end'])-inputs[-1]
        require(quiet >= 2 or equal(quiet, 2), 'fourth_reset_final_quiet_tail_incomplete')
        spikes = [number(t) for t in observation['spike_times']]
        rows.append(dict(metrics=metric, stimulus_times=inputs, spike_times=spikes,
            quiet_tail_seconds=quiet, fourth_input=inputs[-1],
            recorded_spikes_before_fourth=[t for t in spikes if t < inputs[-1]
                and not equal(t, inputs[-1])]))
    require({p.name:file_record(p) for p in paths} == before,
            'fourth_reset_primary_changed_during_analysis')
    return dict(kind='timelearner_fourth_reset_causal_control', schema_version=1,
        design=design, primary_bindings=before, within_run_prefix_diagnostic=prefix,
        observed_trials=rows, counts=audit['metrics']['pooled_counts'],
        frozen_model_verified=True, training_certificate_inferred=False,
        independent_holdout=False, scientific_verdict=None)


def analyze_pair(target_first_native, foil_first_native):
    """Compare first trials with empty preceding native run history."""
    from .frozen_fourth_pulse_analysis import compare_probe_prefix
    paths = [Path(p).resolve(strict=True) for p in (target_first_native, foil_first_native)]
    results = [analyze(p) for p in paths]
    jobs = [load(p/'job.json') for p in paths]
    require([r['design']['order'] for r in results] == ['target_first', 'foil_first'] and
            jobs[0]['source_model_data'] == jobs[1]['source_model_data'] and
            jobs[0]['criterion'] == jobs[1]['criterion'], 'fourth_reset_pair_changed_model_or_protocol')
    observations = [load(p/'trial-0.json') for p in paths]
    prefix = compare_probe_prefix(*observations, jobs[0]['source_model_data'])
    positive = all(next(row['metrics']['classification'] for row in r['observed_trials']
                       if row['metrics']['label'] == 'target') == 'TP' for r in results)
    before_fourth = results[1]['observed_trials'][0]['recorded_spikes_before_fourth']
    comparable = prefix['recorded_signal_and_event_prefix_preserved']
    return dict(kind='timelearner_fourth_reset_first_trial_pair', schema_version=1,
        source_results=results, first_trial_prefix=prefix,
        all_original_target_positive_controls_passed=positive,
        first_trial_preintervention_response_preserved=comparable,
        foil_first_recorded_spikes_before_fourth=before_fourth,
        original_fourth_necessary_for_any_response_disproved=(positive and comparable and bool(before_fourth)),
        absence_of_early_response_does_not_prove_general_necessity=True,
        actual_full_windows_scored=True, new_training=False, threshold_selected=False,
        independent_holdout=False, scientific_verdict=None)


def condition(job, design, runtime):
    from .condition import ConditionSpec, artifact
    from .runtime import runtime_content_identity
    model = job['source_model_data']
    payloads = dict(
        algorithm=dict(protocol_id=PROTOCOL, implementation_id=job['implementation_id'],
            protocol_source_sha256=file_record(Path(__file__))['sha256'],
            native_runtime_content=runtime_content_identity(runtime)),
        model_spec=model['configuration']['model'],
        storage_profiles=dict(model_revision=model['model_revision'], model_data_sha256=model['sha256']),
        initial_state=dict(dynamic_checkpoint=False, every_trial_reset=True),
        training_plan=dict(performed=False),
        input_data=dict(trials=[{k:v for k,v in t.items() if k not in ('run_id', 'trial_id')}
                                for t in job['trials']]),
        presentation_protocol=design,
        calibration_spec=dict(performed=False, fixed_threshold=design['fixed_threshold']),
        evaluation_spec=dict(criterion=job['criterion'], coverage_policy=job['coverage_policy']),
        execution_policy=dict(maximum_model_ticks=job['maximum_model_ticks']),
        randomness_spec=dict(random_factors=[], independent_stochastic_repetitions=False))
    artifacts = {role:artifact(role, payload) for role, payload in payloads.items()}
    spec = ConditionSpec(controller_version=2, amplitude_goal='captured_per_input',
                         **{role:item['sha256'] for role,item in artifacts.items()})
    require(ConditionSpec.loads(spec.dumps()) == spec, 'fourth_reset_condition_roundtrip')
    spec.resolve({item['sha256']:item for item in artifacts.values()})
    return dict(condition=spec.to_object(), condition_fingerprint=spec.fingerprint,
                artifacts={item['sha256']:item for item in artifacts.values()},
                descriptor_integrity_only=True, scientific_verdict=None)
