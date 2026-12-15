"""Finite Cal/Test design and primary-data readers for DendrTimeLearner-2.

Calibration uses exactly the target and sixteen declared Cal foils. Test and
the historical eight never enter threshold selection. Process/runtime ownership
and the full training-source join remain obligations of the caller.
"""
import math
from pathlib import Path

from .model_identity import canonical_model_sha256 as digest
from .native_evidence import after, equal, load, number, require

CRITERION = dict(id='post_anchor_target_whole_window_foil_v1', anchor='last_stimulus',
    begin_offset=0., end_offset=None, reject_target_outside_window=True)
THRESHOLD_RULE = 'strict_midgap_above_all_Cal_foils_and_early_target_below_post_last_target_v1'
PHASES = {'characterisation':17, 'candidate':17, 'confirmation':17, 'Test':257, 'Historical':8, 'ColdTarget':1}


def phase_patterns(corpus, phase):
    require(corpus['kind'] == 'dendr_timelearner2_measured_common_corpus' and corpus['M'] == 4 and
        corpus['frequency_hz'] in (2000,20000) and phase in PHASES and len(corpus['patterns']) == 280,
        'dendr_evaluation_corpus_or_phase')
    rows = corpus['patterns']; target = rows[0]
    require(target['id'] == 'matrix_0' and target['role'] == 'target' and
        len({r['id'] for r in rows}) == 280, 'dendr_evaluation_corpus_identity')
    if phase in ('characterisation','candidate','confirmation'):
        selected = [target]+[r for r in rows if r['group'] == 'Cal']
    elif phase == 'Test':selected = [target]+[r for r in rows if r['group'] == 'Test']
    elif phase == 'Historical':selected = [r for r in rows if r['group'] == 'Historical']
    else:selected = [target]
    require(len(selected) == PHASES[phase] and sum(r['role'] == 'target' for r in selected) == 1,
        'dendr_evaluation_partition_cardinality')
    return selected


def make_job(model, corpus, phase, run_id):
    from .physical_model_data_evidence import audit_physical_model_data
    from .native_pipeline_worker import validate_job
    audit_physical_model_data(model, frozen=True)
    frequency = corpus['frequency_hz']; selected = phase_patterns(corpus, phase)
    require(type(run_id) is str and bool(run_id) and
        model['configuration']['model']['frequency_hz'] == frequency and
        model['configuration']['model']['initial_isi'] == corpus['patterns'][0]['isi_s'],
        'dendr_evaluation_frozen_clock_or_target')
    samples = frequency*3//2+1
    trials = [dict(run_id=run_id, trial_id=run_id+'/'+r['id'], sample_id=r['id'],
        label='target' if r['role'] == 'target' else 'foil', pattern_hash=digest(r['isi_s']),
        pattern_isi=r['isi_s'], duration=1.5, maximum_samples=samples,
        reset_policy='reset_per_trial', record_threshold_potential=True) for r in selected]
    job = dict(kind='timelearner_native_physical_model_evaluation_job', schema_version=1,
        owner_class='NNeuronTimeLearner'+('Branch' if model['configuration']['model']['branch'] else ''),
        implementation_id=model['implementation_id'], source_model_data=model, run_id=run_id,
        maximum_model_ticks=len(trials)*(samples+3)+frequency,
        coverage_policy='per_trial_windows', criterion=dict(CRITERION), trials=trials)
    job['sha256'] = digest(job)
    # A one-window cold control has its own strict reader below. The existing
    # multi-label production validator is deliberately left unchanged.
    if phase != 'ColdTarget':validate_job('physical-model-evaluate',job,(model,))
    return job


def _check_observation(observation, trial, pattern, frequency):
    require(observation['complete'] and observation['valid'] and not observation['censored'] and
        observation['frequency_hz'] == frequency and observation['reset_policy'] == 'reset_per_trial' and
        len(observation['samples']) == frequency*3//2+1 and all(observation[k] == trial[k] for k in
        ('run_id','trial_id','sample_id','label','pattern_hash','pattern_isi')),
        'dendr_evaluation_incomplete_or_foreign_window')
    # Recognition records all four generator events. Adjacent historical
    # pulses can share a continuous high interval with only three rising edges.
    events = observation['stimulus_times']; ticks = pattern['expected_source_ticks']
    require(len(events) == len(ticks) == 4 and all(equal(events[i]-events[0],(ticks[i]-ticks[0])/frequency)
        for i in range(4)), 'dendr_evaluation_actual_source_intervals_changed')


def audit_batch(directory, job, corpus, phase):
    from .native_pipeline_worker import audit_execution
    from .recognition_metrics import load_physical_model_data_evaluation
    require(phase != 'ColdTarget', 'dendr_evaluation_single_control_has_separate_reader')
    selected = phase_patterns(corpus,phase); model = job['source_model_data']
    require(job == make_job(model,corpus,phase,job['run_id']), 'dendr_evaluation_job_not_declared')
    result = audit_execution('physical-model-evaluate', directory, job, (model,))
    require(result['frozen_model_verified'] and result['metrics']['validity'] == 'valid',
        'dendr_evaluation_primary_not_complete')
    _,observations = load_physical_model_data_evaluation(Path(directory)/'evaluation.json')
    require(len(observations) == len(selected), 'dendr_evaluation_window_inventory')
    for observation,trial,pattern in zip(observations,job['trials'],selected):
        _check_observation(observation,trial,pattern,corpus['frequency_hz'])
    return dict(kind='dendr_timelearner2_independent_evaluation', schema_version=1, phase=phase,
        physical_windows=len(observations), metrics=result['metrics'], full_primary_checked=True,
        actual_source_intervals_checked=True, source_training_evidence_checked=False,
        native_process_attested=False, scientific_verdict=None)


def target_peak_gap(observation):
    """Compare disjoint intervals on a complete target trace, including a spiking control.

    Only the nonspiking high-threshold gate below can stop a calibration.
    """
    o = observation
    require(o.get('complete') is True and o.get('valid') is True and o.get('censored') is False
        and o.get('label') == 'target' and o.get('reset_policy') == 'reset_per_trial'
        and o.get('model_before') and o.get('model_before') == o.get('model_after')
        and (o.get('threshold_potential_source') or {}).get('path') == '$.LTZone.Potential',
        'dendr_target_trace_invalid')
    f = number(o.get('frequency_hz'))
    start = number(o.get('begin'))
    samples = o.get('samples')
    events = o.get('stimulus_times')
    require(f in (2000,20000) and isinstance(samples,list) and len(samples) >= 2
        and equal(number(o.get('end')) - start, (len(samples)-1)/f)
        and isinstance(events,list) and len(events) == 4, 'dendr_target_trace_incomplete')
    ticks = []
    for event in events:
        dt = number(event) - start
        k = round(dt*f)
        require(0 <= k < len(samples) and (not ticks or k > ticks[-1]) and equal(dt,k/f),
            'dendr_target_event_off_grid')
        ticks.append(k)
    split = ticks[-1]
    values = []
    for k,s in enumerate(samples):
        require(equal(number(s.get('time')) - start,k/f), 'dendr_target_sample_off_grid')
        values.append(number(s.get('lt_potential')))
    early = max(range(split), key=values.__getitem__)
    late = max(range(split,len(values)), key=values.__getitem__)
    return dict(early_maximum=values[early],post_last_maximum=values[late],
        early_tick=early,post_last_tick=late,last_stimulus_tick=split,
        target_gap=values[late]-values[early])


def screen_target(observation,job,corpus):
    """Necessary condition on the first target only. Never proposes a threshold."""
    model = job['source_model_data']
    require(model.get('threshold') == 100 and observation.get('spike_count') == 0
        and observation.get('spike_times') == [] and observation.get('model_before') == model['model_revision']
        and observation.get('sample_id') == 'matrix_0', 'dendr_target_high_threshold_required')
    peaks = target_peak_gap(observation)
    _check_observation(observation,job['trials'][0],corpus['patterns'][0],corpus['frequency_hz'])
    require(all(s.get('lt_output') == 0 for s in observation['samples']), 'dendr_target_output_detected')
    stop = peaks['early_maximum'] >= peaks['post_last_maximum']
    return dict(kind='dendr_timelearner2_target_screen',schema_version=1,**peaks,
        source_job_sha256=job['sha256'],source_model_revision=model['model_revision'],
        status='nonseparable' if stop else 'requires_Cal_foils',threshold=None,
        calibration_complete=False,Test_used=False,classification_assessed=False)


def threshold_from_peaks(rows):
    """One predeclared candidate, including the target's early LT maximum."""
    require(len(rows) == 17 and sum(r['label'] == 'target' for r in rows) == 1 and
        sum(r['label'] == 'foil' for r in rows) == 16 and
        {r['sample_id'] for r in rows if r['label'] == 'target'} == {'matrix_0'} and
        {r['sample_id'] for r in rows if r['label'] == 'foil'} == {f'cal_{i:03}' for i in range(16)},
        'dendr_threshold_Cal_only')
    target = next(r for r in rows if r['label'] == 'target')
    upper = number(target['post_last_maximum'])
    lower = max([number(r['whole_maximum']) for r in rows if r['label'] == 'foil']+
        [number(target['early_maximum'])])
    threshold = lower+(upper-lower)/2
    status = ('candidate' if lower < upper and math.isfinite(threshold) and lower < threshold < upper
        else 'nonseparable' if lower >= upper else 'unresolved')
    return dict(rule=THRESHOLD_RULE,status=status,threshold=threshold if status == 'candidate' else None,
        lower_peak=lower,upper_peak=upper,Cal_peak_gap=upper-lower,maximum_candidates=1,
        Test_used=False,classification_assessed=False,actual_native_candidate_and_confirmation_required=True)


def propose_threshold(directory, job, corpus):
    from .recognition_metrics import load_physical_model_data_evaluation
    result = audit_batch(directory,job,corpus,'characterisation')
    require(result['metrics']['effective_threshold'] == 100. and
        all(r['spike_count'] == 0 for r in result['metrics']['trials']),
        'dendr_threshold_complete_nonspiking_characterisation_required')
    _,observations = load_physical_model_data_evaluation(Path(directory)/'evaluation.json'); rows=[]
    for o in observations:
        samples=o['samples']
        whole = max(number(s['lt_potential']) for s in samples)
        row=dict(sample_id=o['sample_id'],label=o['label'],whole_maximum=whole)
        if o['label'] == 'target':
            peaks = target_peak_gap(o)
            row.update(early_maximum=peaks['early_maximum'],post_last_maximum=peaks['post_last_maximum'])
        rows.append(row)
    return dict(kind='dendr_timelearner2_Cal_threshold_proposal',schema_version=1,rows=rows,
        source_job_sha256=job['sha256'],source_model_revision=job['source_model_data']['model_revision'],
        **threshold_from_peaks(rows),scientific_verdict=None)


def Cal_passed(result):
    require(result['phase'] in ('candidate','confirmation'), 'dendr_Cal_confirmation_phase')
    counts=result['metrics']['pooled_counts']
    return (counts['targets'] == 1 and counts['foils'] == 16 and counts['TP'] == 1 and
        counts['FN'] == counts['FP'] == counts['target_trials_with_outside_spikes'] == 0)


def audit_cold_target(directory,job,corpus):
    """Audit one true cold import without weakening the two-label scorer."""
    model=job['source_model_data']
    require(job == make_job(model,corpus,'ColdTarget',job['run_id']), 'dendr_cold_target_job_changed')
    observation=_audit_single(directory,job,corpus['patterns'][0],corpus['frequency_hz'])
    last=observation['stimulus_times'][-1];early=[t for t in observation['spike_times'] if after(last,t)]
    hits=[t for t in observation['spike_times'] if not after(last,t)]
    return dict(kind='dendr_timelearner2_single_cold_target_control',schema_version=1,physical_windows=1,
        model_revision=model['model_revision'],classification='TP' if hits else 'FN',early_spikes=early,
        window_spikes=hits,full_primary_checked=True,multilabel_criterion_assessed=False,
        native_process_attested=False,scientific_verdict=None)


def _audit_single(directory,job,pattern,frequency):
    """Caller supplies the expected job rebuilt from the declaration."""
    from .native_pipeline_worker import COMMON_EXECUTION,EXECUTION_FIELDS,_artifact_records
    from .recognition_trial_evidence import _recognition_trial_batch
    directory=Path(directory);model=job['source_model_data']
    execution=load(directory/'execution.json'); ticks=execution['model_ticks']
    require(execution['sha256'] == digest({k:v for k,v in execution.items() if k != 'sha256'}) and
        set(execution) == COMMON_EXECUTION|EXECUTION_FIELDS['physical-model-evaluate'] and
        execution['kind'] == 'timelearner_native_physical_model_evaluation_execution' and
        execution['schema_version'] == 1 and execution['execution'] == 'completed' and
        execution['job_sha256'] == job['sha256'] and load(directory/'job.json') == job and
        execution['evaluation_verdict'] is None and execution['expected_trials'] == execution['observed_trials'] == 1 and
        0 < ticks <= job['maximum_model_ticks'] and execution['frequency_hz'] == frequency and
        equal(execution['model_time_end']-execution['model_time_begin'],ticks/frequency),
        'dendr_cold_target_native_execution_scope')
    require(_artifact_records(directory,execution) == {'job.json','model.json','model-after.json','evaluation.json','trial-0.json'} and
        load(directory/'model.json') == load(directory/'model-after.json') == model and
        execution['model_sha256'] == model['sha256'] and execution['model_revision'] == model['model_revision'] and
        execution['source_boundary'] == model['source_boundary'] and execution['run_id'] == job['run_id'] and
        execution['data_only'] is True and all(execution[k] is False for k in
            ('training_certificate_transferred','calibration_confirmed','controller_checkpoint_restored')),
        'dendr_cold_target_frozen_model_or_authority_changed')
    trial=job['trials'][0];design={k:v for k,v in trial.items() if k not in
        ('run_id','pattern_isi','maximum_samples','record_threshold_potential')}
    design.update(presentation_index=0,observation='trial-0.json')
    require(load(directory/'evaluation.json') == dict(kind='timelearner_physical_model_data_evaluation_spec',
        schema_version=1,run_id=job['run_id'],model_revision=model['model_revision'],coverage_policy='per_trial_windows',
        criterion=CRITERION,trials=[design],data_only=True,source_boundary=model['source_boundary']),
        'dendr_cold_target_design_changed')
    observation=load(directory/'trial-0.json')
    with _recognition_trial_batch(model,physical_data=True) as audit_trial:
        require(audit_trial(observation)['valid_observation'], 'dendr_cold_target_incomplete_window')
    _check_observation(observation,trial,pattern,frequency)
    return observation


def calibration_queue(target_directory, model, corpus, run_id):
    """After one ColdTarget at threshold 100, release either zero or exactly 16 jobs."""
    require(model.get('threshold') == 100, 'dendr_target_high_threshold_required')
    first = make_job(model,corpus,'ColdTarget',run_id)
    observed = _audit_single(target_directory,first,corpus['patterns'][0],corpus['frequency_hz'])
    result = screen_target(observed,first,corpus)
    if result['status'] == 'nonseparable':
        return result, []
    panel = make_job(model,corpus,'characterisation',run_id)
    require(panel['trials'][0] == first['trials'][0] and
        {t['sample_id'] for t in panel['trials'][1:]} == {f'cal_{i:03}' for i in range(16)},
        'dendr_threshold_Cal_only')
    jobs = []
    for trial in panel['trials'][1:]:
        one = dict(first,trials=[trial])
        del one['sha256']
        one['sha256'] = digest(one)
        jobs.append(one)
    return result,jobs


def collect_calibration(target_directory,foil_directories,model,corpus,run_id):
    """Rebuild the queue and join independent cold trials. Confirmation remains separate."""
    screen,jobs = calibration_queue(target_directory,model,corpus,run_id)
    require(jobs and set(foil_directories) == {x['trials'][0]['sample_id'] for x in jobs},
        'dendr_threshold_complete_Cal_required')
    rows = [dict(sample_id='matrix_0',label='target',early_maximum=screen['early_maximum'],
        post_last_maximum=screen['post_last_maximum'],whole_maximum=screen['post_last_maximum'])]
    for job,pattern in zip(jobs,phase_patterns(corpus,'characterisation')[1:]):
        o = _audit_single(foil_directories[pattern['id']],job,pattern,corpus['frequency_hz'])
        require(o['spike_count'] == 0 and all(s['lt_output'] == 0 for s in o['samples']),
            'dendr_threshold_complete_nonspiking_characterisation_required')
        rows.append(dict(sample_id=o['sample_id'],label=o['label'],
            whole_maximum=max(number(s['lt_potential']) for s in o['samples'])))
    return dict(rows=rows,screen=screen,**threshold_from_peaks(rows),scientific_verdict=None)


def replay_fingerprint(observation):
    """Time-origin-independent full target trace, after its strict raw audit."""
    o=observation;f=o['frequency_hz'];origin=number(o['begin'])
    require(o['complete'] and o['valid'] and not o['censored'] and o['sample_id']=='matrix_0' and
        o['label']=='target' and o['reset_policy']=='reset_per_trial' and f in (2000,20000),
        'dendr_cold_replay_requires_complete_target')
    def tick(value):
        offset=number(value)-origin;n=round(offset*f)
        require(equal(offset,n/f),'dendr_cold_replay_off_grid');return n
    samples=[]
    for sample in o['samples']:
        row=dict(sample);row['time']=tick(row['time'])
        for field in ('stimulus_history','spike_history'):row[field]=[tick(t) for t in row[field]]
        samples.append(row)
    return digest(dict(frequency_hz=f,samples=samples,duration_ticks=tick(o['end']),
        stimulus_times=[tick(t) for t in o['stimulus_times']],spike_times=[tick(t) for t in o['spike_times']]))


def compare_cold_replay(Test_directory,cold_directory):
    first=replay_fingerprint(load(Path(Test_directory)/'trial-0.json'))
    cold=replay_fingerprint(load(Path(cold_directory)/'trial-0.json'))
    return dict(kind='dendr_timelearner2_cold_target_trace_comparison',schema_version=1,
        Test_target_trace_fingerprint=first,cold_target_trace_fingerprint=cold,
        identical_complete_target_trace=first==cold,extra_model_windows=0,scientific_verdict=None)
