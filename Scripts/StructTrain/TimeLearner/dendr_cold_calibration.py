"""Two cold Cal passes with one preselected threshold and independent trial clocks.

This is a measurement on physical DATA. It cannot grant a training certificate,
open Test, or manufacture a single continuous execution from parallel trials.
"""
from pathlib import Path

from . import dendr_evaluation as ev
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import after, equal, number, require


def _check_choice(model, high, proposal):
    """The proposal must be obtained by rereading the raw 1 + 16 observations."""
    screen = proposal['screen']
    require(high.get('threshold') == 100 and high.get('source_recognition_data')
            and high['source_recognition_data'] == model.get('source_recognition_data')
            and screen['source_model_revision'] == high['model_revision']
            and screen['status'] == 'requires_Cal_foils',
            'cold_Cal_other_source')
    expected = ev.threshold_from_peaks(proposal['rows'])
    target = next(row for row in proposal['rows'] if row['sample_id'] == 'matrix_0')
    require(all(target[k] == screen[k] for k in ('early_maximum','post_last_maximum')),
            'cold_Cal_other_target')
    require(expected['status'] == 'candidate' and
            all(proposal.get(k) == v for k,v in expected.items()) and
            number(model.get('threshold')) == expected['threshold'],
            'cold_Cal_requires_original_midpoint')


def single_jobs(model, corpus, phase, run_id):
    """Split only the two declared Cal passes. Every process starts with a fresh import."""
    require(phase in ('candidate','confirmation'), 'cold_Cal_unknown_pass')
    panel = ev.make_job(model,corpus,phase,run_id)
    tasks = {}
    for trial in panel['trials']:
        key = trial['sample_id']
        require(key not in tasks and trial['reset_policy'] == 'reset_per_trial',
                'cold_Cal_duplicate_or_continuous')
        job = dict(panel,trials=[trial],maximum_model_ticks=trial['maximum_samples']+3+corpus['frequency_hz'])
        del job['sha256']
        job['sha256'] = digest(job)
        tasks[key] = job
    require(set(tasks) == {'matrix_0'} | {f'cal_{n:03}' for n in range(16)}, 'cold_Cal_inventory')
    return tasks


def _response(observation):
    """A second target spike, even inside the response interval, fails the single-spike rule."""
    spikes = observation['spike_times']
    require(len(spikes) == observation['spike_count'], 'cold_Cal_spike_count')
    target = observation['label'] == 'target'
    if not target:
        return not spikes
    return len(spikes) == 1 and not after(observation['stimulus_times'][-1],spikes[0])


def audit_pass(model, corpus, phase, run_id, directories):
    jobs = single_jobs(model,corpus,phase,run_id)
    require(set(directories) == set(jobs) and len({Path(p).resolve() for p in directories.values()}) == 17,
            'cold_Cal_incomplete_pass')
    records = {}
    for pattern in ev.phase_patterns(corpus,phase):
        key = pattern['id']
        job = jobs[key]
        o = ev._audit_single(directories[key],job,pattern,corpus['frequency_hz'])
        require(equal(o['begin'],0.) and o['model_before'] == o['model_after'] == model['model_revision'],
                'cold_Cal_origin_or_revision')
        records[key] = dict(passed=_response(o),job=job['sha256'],signal=ev.replay_fingerprint(o)
                            if key == 'matrix_0' else digest(o['samples']),
                            spikes=o['spike_times'],last_input=o['stimulus_times'][-1])
    return dict(phase=phase,run_id=run_id,model=model['sha256'],threshold=model['threshold'],
                records=records,physical_windows=17,target_ok=records['matrix_0']['passed'],
                false_responses=sum(not r['passed'] for k,r in records.items() if k != 'matrix_0'),
                passed=all(r['passed'] for r in records.values()))


def audit_confirmation(model, high, proposal, corpus, run_prefix, directories):
    """Verify both inventories independently. Report trace equality apart from classification."""
    _check_choice(model,high,proposal)
    phases = ('candidate','confirmation')
    require(set(directories) == set(phases), 'cold_Cal_missing_pass')
    passes = [audit_pass(model,corpus,p,run_prefix+'/'+p,directories[p]) for p in phases]
    a,b = (p['records'] for p in passes)
    changed = sorted(k for k in a if a[k]['signal'] != b[k]['signal'])
    return dict(kind='dendr_two_cold_Cal_passes',schema_version=1,passes=passes,
                physical_windows=34,both_passed=all(p['passed'] for p in passes),
                unequal_signals=changed,training_certificate=False,Test_used=False,
                native_calibration_proof=False)
