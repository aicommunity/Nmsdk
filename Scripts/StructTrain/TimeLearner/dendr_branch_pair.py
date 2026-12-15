"""Audit one pair of independent branch subset groups on a frozen development model.

Each group has one full burst, four matched omissions and one repeat.
One physical bank may represent more than one logical input. Only an
unambiguous assignment can yield a timing or amplitude pass.
"""
from pathlib import Path

from .declared_window_basin_evidence import recompute_declared_basin_geometry
from .model_identity import canonical_model_sha256 as digest
from .native_characterization import _diagnostic_revision, audit_execution
from .native_evidence import equal, load, number, require
from .stimulus_subset_evidence import read_console_subset_observation
from .sample_timing import compare_timing, grid_rule
from .trace_io import probe_trace_path


def _window(native, source, selector, omitted):
    job = load(native/'job.json')
    spec = job['probe']
    ordinals = [i for i in range(4) if i != omitted]
    require(job.get('schema_version') == 6 and job['source_stopped'] == source
        and job['presentation']['source_ordinals'] == ordinals and not job['resistance_intervention']
        and spec['input_index'] == selector, 'branch_pair_wrong_model_or_omission')
    audit = audit_execution(native)
    require(audit['primary_evidence_checked'] and audit['model_unchanged'] and
        audit['execution'] == 'completed' and audit['observation_complete'] and
        not audit['training_started'], 'branch_pair_incomplete_primary')
    config = source['configuration']
    declared = load(native/'probe-configuration.json')
    require(declared['search']['tolerances']['sync'] == config['search']['tolerances']['sync']
        and spec['protocol_revision'] == _diagnostic_revision(
            config['protocol_revision'],'stimulus-subset-characterization-v1')
        and declared['protocol_revision'] == spec['protocol_revision'], 'branch_pair_timing_changed')
    packet = native/'probe_trial_1.json'
    _, presented, samples, _ = read_console_subset_observation(
        load(packet),probe_trace_path(packet),config['model']['initial_isi'],
        expected_trial_id=spec['trial_id'])
    frequency = config['model']['frequency_hz']
    count = round(config['duration']*frequency)+1
    require(presented['baseline'] == [0] and len(samples) == count and all(len(s['soma']) == 1 and
        equal(s['time']-samples[0]['time'],k/frequency) for k,s in enumerate(samples)),
        'branch_pair_incomplete_or_irregular')
    expected = [round(frequency*sum(config['model']['initial_isi'][:i+1])) for i in ordinals]
    actual = [k for k,s in enumerate(samples) if s['stimulus'] > 0 and
              (k == 0 or samples[k-1]['stimulus'] <= 0)]
    require(actual == expected, 'branch_pair_source_ticks_changed')
    values = [number(s['soma'][0]) for s in samples]
    return dict(raw=values,baseline=0.),dict(trial_id=spec['trial_id'],input_ticks=actual,
        job_sha256=job['sha256'],signal_sha256=digest(values),count=count)


def assign_bank(series, config, logical):
    """Apply the existing basin rule on the full declared observation interval."""
    require(len(series) == 6, 'branch_pair_requires_six_windows')
    f = config['model']['frequency_hz']
    times = [k/f for k in range(len(series[0]['raw']))]
    spec = dict(schema_version=1,input_count=4,assigned_input=logical,window_begin=0.,
        window_end=config['duration'],minimum_amplitude=config['minimum_amplitude'])
    return recompute_declared_basin_geometry(spec,config['composite_measurement']['geometry_policy'],
        times,series[0],series[-1],list(enumerate(series[1:-1])))


def audit_branch_pair(directory, source, selector, references, *, inspect_ticks=()):
    """One anchor and one signal group. References come from the original capture."""
    directory = Path(directory)
    c = source['configuration']
    physical = source['trained_inputs']
    rule = grid_rule(source['protocol'],c['search']['tolerances']['sync'])
    require(rule and c['model']['branch'] and len(physical) == len(references) == 4 and
        source['protocol']['pattern_hash'] == digest(c['model']['initial_isi']) and
        len({r['run_id'] for r in references}) == 1 and
        selector in (0,1,2) and physical[selector]['length'] != physical[3]['length'] and
        [r['input_id'] for r in references] == [f'input{i}' for i in range(4)],
        'branch_pair_scope')
    records = {}
    traces = {}
    geometry = {}
    for bank in (3,selector):
        series,meta = [],[]
        for k,omitted in enumerate((None,0,1,2,3,None)):
            x,record = _window(directory/f'path-{bank}-trial-{k}'/'native',source,bank,omitted)
            series.append(x)
            meta.append(record)
        records[str(bank)] = meta
        for logical,p in enumerate(physical):
            if p['length'] == physical[bank]['length']:
                require(physical[bank] == p, 'branch_pair_inconsistent_shared_bank')
                geometry[str(logical)] = assign_bank(series,c,logical)
        traces[str(bank)] = {str(t):series[0]['raw'][t] for t in inspect_ticks
                             if 0 <= t < len(series[0]['raw'])}
    require(len({x['trial_id'] for group in records.values() for x in group}) == 12,
        'branch_pair_duplicate_trial')
    anchor = geometry['3']['measured_maximum']
    tolerance = c['search']['tolerances']
    scores = {}
    for i,measurement in geometry.items():
        require(measurement['validity'] in ('valid','ambiguous','missing'),
            'branch_pair_cannot_score_invalid_or_truncated_geometry')
        ref = number(references[int(i)]['raw_potential'])
        require(ref > 0, 'branch_pair_positive_reference_required')
        peak = measurement['measured_maximum']
        result = dict(reference=ref,assigned=peak is not None,amplitude_error=None,
                      amplitude_pass=None,offset_ticks=None,time_pass=None)
        if peak is not None:
            err = peak['amplitude']-ref
            result.update(amplitude_error=err, amplitude_relative=err/ref,
                amplitude_pass=abs(err) <= tolerance['amplitude_absolute']+abs(ref)*tolerance['amplitude_relative'])
            if anchor is not None:
                low = peak['first_sample']-anchor['last_sample']
                high = peak['last_sample']-anchor['first_sample']
                _,_,passed = compare_timing(rule,tolerance['sync'],None,None,
                    (peak['first_sample'],peak['last_sample']),(anchor['first_sample'],anchor['last_sample']),
                    self_reference=i == '3')
                result.update(offset_ticks=[low,high] if i != '3' else [0,0],time_pass=passed)
        scores[i] = result
    return dict(model_revision=source['model_revision'],physical_windows=12,records=records,
        levels=traces,geometry=geometry,scores=scores,reference_digest=digest(references),
        training_certificate=False,recognition_assessed=False)
