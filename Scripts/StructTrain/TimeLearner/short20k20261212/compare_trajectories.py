"""Compare *measured* candidates, preserving unequal lengths and partial groups."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path

from search_evidence import TOLERANCES, require


def read(path, sources):
    raw = path.read_bytes()
    sources[path.name] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw.decode('utf-8-sig'))


def summarize(run, history, job, variant):
    require(run['job'] == history['job'] == job and run['status'] == 'closed'
            and run['archive_verified'], 'source')
    detail = run['training_detail']
    require(history['tolerances'] == dict(amplitude_absolute=1e-5,
            amplitude_relative=TOLERANCES[variant], sync=.0001), 'tolerances')
    require(history['initial_revision'] == run['initial_revision']
            and history['actual_revision'] == run['final_revision']
            and history['transcript_revision'] == detail['transcript_revision'], 'model binding')
    require(len(history['candidates']) == detail['candidates_recomputed'], 'candidate count')
    candidates = []
    selected = None
    for i, c in enumerate(history['candidates'], 1):
        peak_error = max(abs(c['timing_low']), abs(c['timing_high']))
        require(c['reference_raw'] > 0 and c['timing_low'] <= c['timing_high']
                and c['within_timing'] is (peak_error <= .0001), 'timing')
        amplitude = {v: abs(c['amplitude_residual']) <= 1e-5 + fraction*c['reference_raw']
                     for v, fraction in TOLERANCES.items()}
        require(amplitude[variant] is c['within_amplitude'], 'amplitude')
        if history['selected'].get('trial_id') == c['trial_id']:
            require(selected is None and history['selected']['anchor_trial_id'] == c['anchor_trial_id']
                    and history['selected']['model_epoch'] == c['model_epoch'], 'selection')
            selected = i
        candidates.append(dict(action=dict(path=c['input_index']+1, epoch=c['model_epoch'],
            purpose=c.get('measurement_purpose'), parameters=c['full_parameters'],
            revision=c['model_revision'], capacitance=c.get('capacitance')),
            measurement=dict(low=c['timing_low'], high=c['timing_high'],
                             amplitude=c['amplitude_residual'], reference=c['reference_raw']),
            amplitude_pass=amplitude, timing_pass=c['within_timing']))
    require(not history['selected'] or selected is not None, 'selected measurement absent')
    return dict(job=job, initial=run['initial_revision'], restored=run['final_revision'],
                groups=detail['sequence'], train_windows=run['training_windows'],
                fresh_windows=run['fresh_windows'], scores=run['scores'], stop=run['reason'],
                measured=candidates, selected_ordinal=selected)


def prefix(a, b):
    for index, (left, right) in enumerate(zip(a, b)):
        if left != right:
            return dict(equal_count=index, first_difference=index+1, shorter_exhausted=False)
    return dict(equal_count=min(len(a), len(b)), first_difference=None,
                shorter_exhausted=len(a) != len(b))


def compare(a, b):
    require(a['initial'] == b['initial'], 'different initial graphs')
    x, y = a['measured'], b['measured']
    fields = ('action', 'measurement')
    fresh = None
    if a['scores'] and b['scores']:
        p, q = [[r['paths'] for r in run['scores']['passes']] for run in (a, b)]
        if len(p) == len(q) == 2 and all(p+q):
            fresh = p == q
    return dict(group_prefix=prefix(a['groups'], b['groups']),
                candidate_action_prefix=prefix([c['action'] for c in x], [c['action'] for c in y]),
                candidate_and_residual_prefix=prefix(*[[[c[k] for k in fields] for c in z] for z in (x, y)]),
                same_final_revision=a['restored'] == b['restored'], both_fresh_passes_equal=fresh)


def build(folder, topology, variants):
    sources, runs = {}, {}
    for variant in variants:
        stem = 'Short'+topology.title()+variant
        run = read(folder/(stem+'-20261212-a1.json'), sources)
        history = read(folder/(stem+'Trajectory-20261212-a1.json'), sources)
        job = f'short20k-search-{topology}-{variant.lower()}-20261212-a1'
        runs[variant] = summarize(run, history, job, variant)
    return dict(topology=topology, sources=sources, variants=runs,
                comparisons={a+'_'+b: compare(runs[a], runs[b]) for a,b in combinations(runs, 2)},
                missing=[v for v in TOLERANCES if v not in runs], controller_replayed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    parser.add_argument('topology', choices=['classic', 'branch'])
    parser.add_argument('output', type=Path)
    parser.add_argument('variants', nargs='+', choices=list(TOLERANCES))
    args = parser.parse_args()
    require(len(set(args.variants)) == len(args.variants), 'duplicate variant')
    report = build(args.folder, args.topology, args.variants)
    with args.output.open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(json.dumps(report['comparisons']))
