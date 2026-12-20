"""Audit the scope of C15 against the unchanged controls, C13 and C14R.

From the directory containing C13, C14R and C15, run with
python3 -B -m C15.reader_source.compare_packet_limits .
"""
import json
from pathlib import Path
from .common_temporal_comparison import require
from .common_temporal_allocation import verify_seal, contrast_group, middle_controls
from .packet_project_reader import read
from .packet_project_worker import sha


def compare_arm(folder, m, design):
    run = read(folder/'reader/comparison.json')[m]
    rows = read(folder/('reader/'+m+'-result.json'))['observed']
    require(len(rows) == 33 and run['cold_equal'], 'incomplete observations')
    trial = run['model']['request']
    threshold = run['threshold']
    groups = {}
    for group in ('second','third','both','other'):
        slots = [j for j, p in enumerate(design.test) if contrast_group(design.target, p) == group]
        require(slots == run['contrasts'][group]['slots'], 'stratum changed')
        slot = max(slots, key=lambda j: max(rows[j]['before'], rows[j]['after']))
        value = max(rows[slot]['before'], rows[slot]['after'])
        groups[group] = dict(n=len(slots), at=design.test[slot].ticks,
                             gap_percent=100*(threshold-value)/threshold,
                             errors=sum(bool(rows[j]['spikes']) for j in slots))
    require(sum(v['errors'] for v in groups.values()) == run['false_positives'], 'group count')
    a = run['model']['stability']
    evidence = dict(request=trial, onset=run['target']['spikes'],
                    early=run['target']['early'], cold=run['cold_equal'],
                    threshold=threshold, upper=run['upper'], lower=run['lower'],
                    train_percent_before=100*a['initial_margin'],
                    train_percent_after=100*a['margin'],
                    on_target_percent=run['relative_halfwidth_percent'],
                    gaps=groups, errors=run['false_positives'],
                    minimum_percent=min(v['gap_percent'] for v in groups.values()),
                    latency=run['latency_ms'], wall=run['costs']['train']['wall'], cpu=run['cpu'])
    if m == 'D':
        cue = run['prefix']
        evidence.update(guard_eligible=bool(middle_controls(design.target.ticks)),
                        isolated_offset=run['model']['isolated_offset_ticks'],
                        prefix={k:cue.get(k) for k in ('criterion_met','cue_false_positives',
                                'voltage_only_shift','lead_ms','higher_or_equal_at_510')})
    else:
        evidence.update(stem_changed=(trial['gain'],trial['turn_on']) !=
                        (2.1598832842500046, .019279869369902336))
    return evidence


def compare_control(root, case, m, family, design):
    base = root/'C15/controls'/case
    key = m+'-'+family
    fit = read(base/(key+'-fit.json'))['result']
    pred = read(base/(key+'-prediction.json'))
    out = dict(status=pred['status'], settings=fit.get('settings'), refusal=fit.get('refused'))
    if 'training' in fit:
        lo, hi, limiter = fit['training'].split()
        out.update(training_gap=float(hi)-float(lo), limiter=int(limiter))
    if pred['status'] != 'tested':
        require('accepted' not in fit and 'observations' not in pred, 'premature access')
        return out
    standard = read(root/case/('reader/'+m+'-result.json'))['observed']
    obs = pred['observations']
    require(len(standard) == len(obs) == 33 and
            [tuple(r['ticks']) for r in obs] == [p.ticks for p in design.test], 'unpaired rows')
    onsets = [r['spikes'][0] if r['spikes'] else -1 for r in standard]
    changed = [r['ticks'] for r, k in zip(obs,onsets) if k != r['onset']]
    errors = [r['ticks'] for r in obs if r['group'] != 'target' and r['onset'] >= 0]
    level = float(fit['accepted'])
    out.update(onset=pred['target_tick'], errors=len(errors), false_inputs=errors,
               different_first_onsets=changed, threshold=level,
               on_target_percent=100*(float(fit['calibration'].split()[1])-level)/level,
               minimum_percent=min(100*(level-r['maximum'])/level
                                   for r in obs if r['group'] != 'target'))
    require(len(errors) == pred['false_positives'], 'control decision')
    if m == 'A' and family == 'S':
        out['max_abs_difference_on_silent_negatives'] = max(
            (abs(max(s['before'],s['after'])-r['maximum']) for s,r in zip(standard,obs)
             if not s['spikes'] and r['onset'] < 0 and r['group'] != 'target'), default=None)
    return out


def series(root):
    results = {}
    for case in ('C13','C14R','C15'):
        archive = root/case
        seal = archive/'reader/sealed'
        commitment = read(seal/'commitment.json')
        d, h = verify_seal(seal, commitment)
        require(commitment['design'] == read(archive/'reader/comparison.json')['design'], 'design')
        result = dict(archive=sha(archive/'reader/comparison.json'), design=commitment['design'],
                      target=d.target.ticks, excluded=len(h), fit={}, controls={})
        for m in 'DA':
            result['fit'][m] = compare_arm(archive,m,d)
            for family in ('S','RC'):
                result['controls'][m+'-'+family] = compare_control(root,case,m,family,d)
        results[case] = result
    return results


if __name__ == '__main__':
    import sys
    print(json.dumps(series(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
