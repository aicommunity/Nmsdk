"""Audit the C14 training refusal and summarize a separately released D test.

Keep the sealed copies and all individual test records on the reader.
The public archive supports replay of training measurements, not test inputs.
This post-run check does not allocate, authorize, fit or dispatch a job.
"""
import json
from pathlib import Path
import tempfile
import shutil

from . import packet_project_allocation as p
from .common_temporal_allocation import verify_seal, contrast_group
from . import common_temporal_comparison as cm
from .common_temporal_comparison import require
from .packet_project_reader import observation, read
from .packet_project_worker import sha, properties


def check_train(reader, jobs, method, public=False):
    base = reader if public else reader/'sealed'
    decl, commit = read(reader/'declaration.json'), read(base/'commitment.json')
    require(cm.digest(decl) == commit['declaration'] and decl['name'] == 'C14' and
            decl['robust'] and commit['design'] ==
            '72606785865182d57a7fb8c5e09cfa34622077ac74d1debfd3a6dd3c4aa819db', 'wrong experiment')
    for key in ('train', 'calibration'):
        require(sha(base/(key+'.json')) == commit[key], 'training panel')
    target = read(base/'train.json')['expected_source_ticks']
    samples = [v['expected_source_ticks'] for v in read(base/'calibration.json')]
    project = jobs/(method+'-train')
    path = project.with_suffix('.json')
    job, use = read(path), read(project/'usage.json')
    require(len(samples) == 17 and target == samples[0] == job['target'] and
            samples[1:] == job['calibration'] and job['phase'] == 'train' and
            job['method'] == method and job['robust'] and job['train'] and
            job['model'] == '' and job['inputs'] == [] and use['code'] == 0 and
            use['task'] == sha(path) and use['binary'] == job['binary'] == decl['binary'] and
            use['node'] == job['node'] == decl['train_host'] and use['start'] >= decl['time'] and
            use['initial'] == sha(project/'initial.json') and
            use['parameters'] == sha(project/'Parameters_00.xml'), 'training run')
    forecast = read(reader/'stability_prediction.json')[method]
    before, after = read(project/'initial.json'), properties(project)
    result = dict(wall=use['wall'], cpu=use['cpu'], windows=int(after['PacketWindows']))
    if method == 'A':
        for prop in (before, after):
            require(prop['component'] == 'NNeuronAxoneTimeLearner' and
                    prop['PacketMode'] == prop['PacketRobustness'] == '1' and
                    prop['PacketModel'] == '' and json.loads(prop['PacketInputs']) == [] and
                    json.loads(prop['PacketTarget']) == target and
                    json.loads(prop['PacketCalibration']) == samples[1:], 'axon state')
        require(before['IsNeedToTrain'] == '1' and after['IsNeedToTrain'] == '0' and
                after['PacketPhase'] == 'Failed' and result['windows'] == 0 and
                forecast['error'] == after['PacketError'] == 'no admissible switch' and
                not use['raw'] and not after['PacketResponses'], 'axon refusal')
        require(not any(reader.glob('A-*.json')) and
                all(x.name.startswith('A-train') for x in jobs.glob('A-*')), 'axon release')
        return dict(result, error=after['PacketError'], admitted=False, tested=False,
                    false_positives=None, target_response=None)

    rows, fit, source, graph = observation(project, path)
    proof = read(reader/'D-admission.json')
    require(fit == read(reader/'D-model.json') == json.loads(proof['model']) and
            proof['model'] == after['PacketModel'] and proof['method'] == 'D' and
            proof['released'] >= decl['time'], 'model')
    for k in ('initial_low', 'initial_high', 'low', 'high'):
        require(abs(forecast[k]-fit['stability'][k]) < 1e-12, 'forecast')
    panel = [cm.packet(tuple(t)) for t in samples]
    silent = cm.read_panel(panel, rows[:17], source, .99)
    upper = silent[0]['after']
    lower = max([fit['stability']['low'], silent[0]['before']] +
                [max(r['before'], r['after']) for r in silent[1:]])
    level = (lower+upper)/2
    require(not any(r['spikes'] for r in silent) and lower < level < upper and
            level == fit['threshold'], 'calibration')
    first = cm.read_panel(panel, rows[17:34], graph, level)
    second = cm.read_panel(panel, rows[34:], graph, level)
    require(first == second and first[0]['spikes'] == [fit['confirmed_tick']] and
            first[0]['late'] == 1 and not any(r['spikes'] for r in first[1:]) and
            proof['details'] == silent + first + second, 'confirmation')
    audit = dict(protocol=commit['design'], trained=source, graph=graph, threshold=level,
                 lower=lower, upper=upper, calibration=cm.digest([silent, first, second]),
                 recordings=[row.recording for row in rows])
    require(len(set(audit['recordings'])) == 51 and audit == proof['proof'] and
            cm.digest(audit) == proof['sha'], 'admission')
    return dict(result, admitted=True, threshold=level, lower=lower, upper=upper,
                relative_percent=100*(upper-level)/level, confirmed_tick=fit['confirmed_tick'])


def summarize(reader, jobs):
    """Reader only. Reconstruct D admission and decisions from the recorded projects."""
    out = {m: check_train(reader, jobs, m) for m in 'AD'}
    sealed = reader/'sealed'
    commit = read(sealed/'commitment.json')
    design, banned = verify_seal(sealed, commit)
    decl = read(reader/'declaration.json')
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        shutil.copytree(sealed, tmp/'sealed')
        for name in ('declaration.json', 'stability_prediction.json'):
            shutil.copyfile(reader/name, tmp/name)
        p.admit(tmp, jobs, 'D')
        prev = read(reader/'D-admission.json')
        proof = read(tmp/'D-admission.json')
        proof['released'] = prev['released']
        require(proof == prev, 'admission replay')
        shutil.copyfile(reader/'D-admission.json', tmp/'D-admission.json')
        for phase in ('train', 'part0', 'part1', 'part2', 'cold'):
            p.task(tmp, tmp, 'D', phase)
            key = 'D-'+phase
            require(read(tmp/(key+'.json')) == read(jobs/(key+'.json')), 'changed task')
            if phase != 'train':
                require(read(jobs/key/'usage.json')['start'] >= prev['released']-10, 'early run')
        test = p.score(tmp, jobs, 'D')
        require(test == read(reader/'D-result.json') and test['complete'], 'score replay')
    level = out['D']['threshold']
    values = test['observed']
    groups = {}
    for key, group in test['contrasts'].items():
        peak = max(max(values[i]['before'], values[i]['after']) for i in group['slots'])
        groups[key] = dict(count=len(group['slots']), false_positives=group['false_positives'],
                           peak=peak, gap_percent=100*(level-peak)/level)
    cue = test['prefix']
    prefix = dict(available=cue['available'])
    if cue['available']:
        for k in ('criterion_met', 'cold_equal', 'lead_ms', 'cue_false_positives',
                  'higher_or_equal_at_510', 'native_early_spikes'):
            prefix[k] = cue[k]
        prefix['shifts'] = {k: dict(target=v['target'], negatives=len(v['negative_slots']))
                            for k, v in cue['voltage_only_shift'].items()}
    common = {}
    for dx, dy in decl['contrasts']['required_offsets']:
        _, x, y, _ = design.target.ticks
        i = design.test.index(cm.packet((20, x+dx, y+dy, 520)))
        peak = max(values[i]['before'], values[i]['after'])
        common[f'{dx},{dy}'] = dict(peak=peak, gap_percent=100*(level-peak)/level)
    cpu = sum(read(jobs/('D-'+k)/'usage.json')['cpu']
              for k in ('train','part0','part1','part2','cold'))
    # Additional read-only diagnostics. Use the crossing sample itself, not
    # a post-spike maximum. Publish no stimulus or slot from the sealed panel.
    front = {}
    later = {'count': 0, 'false_positives': 0}
    errors = []
    for phase in ('part0', 'part1', 'part2'):
        name = 'D-'+phase
        rows, _, _, _ = observation(jobs/name, jobs/(name+'.json'))
        for row in rows:
            i = row.slot
            ticks = design.test[i].ticks
            is_target = ticks == design.target.ticks
            shifted = all(ticks[j] > design.target.ticks[j] for j in (1, 2))
            if shifted and i in test['contrasts']['other']['slots']:
                later['count'] += 1
                later['false_positives'] += int(bool(values[i]['spikes']))
            if not values[i]['spikes']:
                continue
            tick = values[i]['spikes'][0]
            v = row.potential[tick]
            require(0 < tick and max(row.potential[:tick]) < level <= v, 'first crossing')
            data = dict(tick=tick, latency_ms=(tick-520)/20,
                        previous=row.potential[tick-1], potential=v,
                        peak=values[i]['after'], relative_percent=100*(v-level)/level,
                        cue=cue['observed'][i]['match'] if cue['available'] else None)
            if is_target:
                front['target'] = data
            else:
                errors.append(dict(data, group=contrast_group(design.target, design.test[i]),
                                   both_later=shifted))
    require(len(errors) == test['false_positives'], 'false response count')
    front['errors'] = sorted(errors, key=lambda a: a['tick'])
    front['other_both_later'] = later
    out['test_D'] = dict(target=test['target'], cold_equal=test['cold_equal'], cpu_total=cpu,
                         groups=groups, required=common, prefix=prefix, crossings=front,
                         false_positives=test['false_positives'], negatives=test['negatives'],
                         score_sha=sha(reader/'D-result.json'))
    return dict(design=commit['design'], sealed=commit['sealed'], excluded=len(banned),
                target=list(design.target.ticks), **out)


def verify_public(root):
    reader, jobs = root/'reader', root/'projects'
    require(not any(root.rglob('*.closed')) and not any(root.rglob('allocation.json')) and
            not any(reader.glob('*-result.json')) and
            {x.name for x in jobs.iterdir()} == {m+'-train'+s for m in 'DA' for s in ('','.json')},
            'private test data')
    for name, value in read(root/'manifest.json').items():
        require(sha(root/name) == value, 'manifest mismatch: '+name)
    for name, value in read(reader/'declaration.json')['reader_versions'].items():
        require(sha(root/'reader_source'/name) == value, 'reader change: '+name)
    audit = read(root/'audit.json')
    for m in 'AD':
        require(check_train(reader, jobs, m, public=True) == audit[m], 'training replay')
    return {m: audit[m] for m in 'AD'}


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    print(json.dumps(verify_public(parser.parse_args().archive), indent=2))
