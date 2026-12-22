"""One-time allocation and gated task release. Run only on the independent reader."""
from pathlib import Path
import os
import time

from . import common_temporal_allocation as al
from . import common_temporal_comparison as cm
from .packet_project_reader import read
from .packet_recheck import verify_declaration
from .packet_project_worker import sha, write


def controls(ticks):
    return al.training_controls(ticks)[:6]


def physical_request(windows):
    """Input-only contract. A window may contain a labelled episode on the reader."""
    from .limits.protocol import validate_times
    rows = [list(validate_times(row, cm.WIDTH+1)) for row in windows]
    cm.require(1 <= len(rows) <= 1024 and all(len(r) <= 256 and r[-1] <= cm.END-cm.WIDTH
                                              for r in rows), 'physical input bounds')
    return dict(version=2, windows=rows)


# C1 through C6, in order. The C4 training failure is still a prior target.
PRIOR_TARGETS = ((20, 257, 371, 520), (20, 79, 354, 520), (20, 97, 302, 520),
                 (20, 418, 472, 520), (20, 191, 435, 520), (20, 195, 434, 520))


def allocate(reader, previous, binary, commits, *, name='C6'):
    cm.require(name in ('C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'), 'unknown experiment')
    centers = PRIOR_TARGETS
    if name in ('C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        centers += ((20, 139, 287, 520),)
    if name in ('C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        centers += ((20, 332, 375, 520),)
    if name in ('C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        centers += ((20, 108, 204, 520),)
    if name == 'C10':
        cm.require(read(previous / 'commitment.json')['design'] ==
                   '397c424f2534e1255150bfdfbd21bb4ded3b49a7f342f59f75fb35053fe1f0d2',
                   'original C9 allocation required')
    if name in ('C11', 'C12', 'C13', 'C14', 'C15'):
        centers += ((20, 180, 226, 520),)
    if name in ('C13', 'C14', 'C15'):
        centers += ((20, 152, 236, 520), (20, 138, 425, 520))
    if name == 'C15':
        from .packet_recheck import C14_DESIGN, C14_SEALED
        previous_id = read(previous / 'commitment.json')
        cm.require(previous_id['design'] == C14_DESIGN and previous_id['sealed'] == C14_SEALED,
                   'original C14 allocation required')
        centers += ((20, 162, 258, 520), (20, 62, 394, 520))
    if name == 'C14':
        centers += ((20, 162, 258, 520),)
        previous_id = read(previous / 'commitment.json')
        cm.require(previous_id['design'] ==
                   '5b80754b2c9d2df41a2303ce747ffa7f4c9bf0f1a7726f832794f4c83581abbf' and
                   previous_id['sealed'] ==
                   'f1d7268c5e2ef2932108789188b2e76ff4d9b0e598b545e7f76af188b330c70a',
                   'original C13 allocation required')
    if name == 'C13':
        cm.require(read(previous / 'commitment.json')['design'] ==
                   '6cef6e6ad638e835c01aa11b75878ea39d716d9d81818d776bc3f20ba54ebbb7',
                   'original C12 allocation required')
    if name == 'C12':
        centers += ((20, 152, 236, 520),)
        cm.require(read(previous / 'commitment.json')['design'] ==
                   '8d240b2b2da631d2a8f192e02a1e6b6aab2eb3bdfcf1535dfa28e1ed455fb0d1',
                   'original C11 allocation required')
    if name == 'C11':
        cm.require(read(previous / 'commitment.json')['design'] ==
                   '9e6882277dadda326f30b50625cd12ba737b6c15fa099bc6c27c283ff682b0b9',
                   'original C10 allocation required')
    reader.mkdir(mode=0o700)
    prior, history = al.verify_seal(previous, read(previous / 'commitment.json'))
    banned = list(history)
    for p in (*prior.calibration, *prior.test):
        if p not in banned:
            banned.append(p)
    # D303-A248, D305-D309, C3 and C5 regression projects.
    for x, y in [(210, 461), (178, 432), (182, 439), (97, 302), (191, 435)]:
        t = cm.packet((20, x, y, 520))
        for p in [t, *controls(t.ticks)]:
            if p not in banned:
                banned.append(p)
    if name in ('C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        cm.require(prior.target.ticks == centers[-1], 'previous seal required')
        for ticks in centers:
            cm.require(cm.packet(ticks) in banned, 'incomplete prior history')
        for p in controls(prior.target.ticks):
            if p not in banned:
                banned.append(p)
    if name in ('C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        for x, y in ((211,462), (179,433), (183,440)):
            p = cm.packet((20, x, y, 520))
            if p not in banned:
                banned.append(p)
    if name in ('C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        # Include the joint training foil for C8 and the development runs.
        additional = [cm.packet((20, 333, 376, 520))]
        for x, y in ((300, 343), (316, 359), (354, 398)):
            t = cm.packet((20, x, y, 520))
            additional.extend([t, *controls(t.ticks), cm.packet((20, x+1, y+1, 520))])
        for x, y in ((205,400), (317,442), (213,415), (187,430), (212,435), (184,444),
                     (215,431), (68,302), (201,420), (191,400), (222,478), (162,274),
                     (188,419), (213,441), (236,351), (262,307)):
            additional.append(cm.packet((20, x, y, 520)))
        for p in additional:
            if p not in banned:
                banned.append(p)
    if name in ('C10','C11', 'C12', 'C13', 'C14', 'C15'):
        # The C9R recheck reused C9. Add its joint foil, both development
        # panels and the support of the adaptive early maximum probes.
        development = ((20,104,200,520), (20,112,208,520))
        for ticks in (*centers, *development, (20,300,343,520), (20,316,359,520),
                      (20,354,398,520), (20,210,461,520), (20,178,432,520), (20,182,439,520)):
            for p in (cm.packet(ticks), *al.training_controls(ticks), *al.early_probes(ticks)):
                if p not in banned:
                    banned.append(p)
    if name == 'C15':
        # Include C12 and C14 controls evaluated during D322, even on a reused target.
        for center in centers:
            for probe in al.middle_controls(center):
                if probe not in banned:
                    banned.append(probe)
    declaration = dict(
        name=name, protocol=cm.VERSION, time=time.time(), commits=commits, binary=binary,
        history=cm.digest([p.identities(historical=True) for p in banned]),
        allocation='one os.urandom(32) draw, no reselection or parameter changes',
        start='PacketMode=1, IsNeedToTrain=1, 25pF initial profiles, no model, no test inputs',
        control='abort on training-control overlap with calibration or test negatives',
        gate='one automatic fit, 17 at .99, midpoint, two 17-window confirmations. '
             'Isolated timing +/-2 and amplitude residuals reported separately. '
             'No test for a failed method. Preserve its sealed copy.',
        test='33 unlabelled rows in sealed order, three blocks of 11 then one cold target. '
             'Frozen parameters. Any negative onset is a false positive, target onset >=520. '
             'Report early and multiple responses. Incomplete windows unscored. No refit.',
        train_host=17, test_hosts=[17, 11, 4], cold_host=17,
        budget_seconds=dict(D=3600, A=2100, block=1800, cold=600),
        reader_versions={p.name: sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    if name in ('C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        declaration.update(robust=True, start=declaration['start'] + ', PacketRobustness=1',
                           gate=declaration['gate'] + ' Lower bound includes the predicted training floor.'
                           f' Confirm the measured late peak within 1e-10. No parameter tuning on {name}.')
    if name in ('C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        declaration.update(distant_from=[list(t) for t in centers],
                           distance='max(abs(dx),abs(dy)) > 20 for each prior common target')
    if name in ('C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        declaration.update(reserve_controls=True, known_target=False,
                           support='seven distinct valid training controls reserved before panel draws',
                           distant_from=declaration['distant_from'] +
                           [[20, x, y, 520] for x, y in ((300,343),(316,359),(354,398),
                                                         (210,461),(178,432),(182,439))])
    if name in ('C10','C11', 'C12', 'C13', 'C14', 'C15'):
        declaration.update(reserve_early=True, previous_design=read(previous / 'commitment.json')['design'])
        declaration['distant_from'].extend(list(t) for t in development)
        declaration['support'] += ', including all possible early-peak probes'
    if name in ('C11', 'C12', 'C13', 'C14', 'C15'):
        declaration.update(prefix=dict(ticks=[490,510], metric='euclidean', role='diagnostic only',
            radius='half nearest training distance, zero disables, strict comparison',
            omitted='model-only removal of pulse four, identical history through tick 519',
            baseline='target rank by potential at tick 510, no adjusted decision',
            criterion='one target cue, no cue on 32 held-out negatives, no early output, repeat equal'))
    if name in ('C12','C13', 'C14', 'C15'):
        # D319 used C11 and a C11 foil. Shifted copies have the same relative
        # identity. Three-pulse and delayed completions are off the 25 ms grid.
        cm.require(cm.packet((20,138,235,520)) in banned, 'D319 foil not excluded')
        declaration['prefix'].update(
            origin='first observed source onset', offsets=[470,490],
            verification='match PacketPrefixTicks in all blocks and cold replay; [] if disabled',
            sensitivity='secondary: shift voltage taps only by -1 or +1, unchanged reference',
            unavailable='radius zero: report unavailable; do not score as negative')
    if name in ('C13', 'C14', 'C15'):
        declaration['contrasts'] = dict(second=4, third=4, both=8, other=16,
            required_offsets=[[-2,0],[2,0],[0,-2],[0,2],[1,-1],[-1,1]],
            rule='reserve contrasts before calibration; first admissible target by geometry and history')
    if name == 'C15':
        declaration.update(reserve_middle=True, comparisons='packet_baselines.cpp',
            training_rules='fixed C14R executable; one fit per arm; no fit on test rows',
            support=declaration['support'] + ', and the possible D322 middle pair')
    write(reader / 'declaration.json', declaration)
    commitment = al.seal(reader / 'sealed', os.urandom(32), banned, declaration)
    d, _ = al.verify_seal(reader / 'sealed', commitment)
    neighbours = controls(d.target.ticks)
    if name in ('C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15'):
        _, x, y, _ = d.target.ticks
        neighbours.append(cm.packet((20, x+1, y+1, 520)))
    if name in ('C10','C11', 'C12', 'C13', 'C14', 'C15'):
        cm.require(set(al.early_probes(d.target.ticks)).isdisjoint(d.calibration+d.test),
                   'adaptive control overlap')
    for p in neighbours:
        p.identities()
    cm.require(len(set(neighbours)) == (7 if name in ('C8', 'C9', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15') else 6) and
               not set(neighbours).intersection((*d.calibration, *d.test)), 'control overlap')
    write(reader / 'controls.json', [al.stimulus(p) for p in neighbours])
    return commitment


def task(reader, folder, method, phase):
    desc = read(reader / 'declaration.json')
    design, _ = al.verify_seal(reader / 'sealed', read(reader / 'sealed' / 'commitment.json'))
    base = dict(method=method, binary=desc['binary'], target=design.target.ticks,
                calibration=[p.ticks for p in design.calibration[1:]], phase=phase)
    if desc.get('robust'):
        base['robust'] = True
    limit = desc['budget_seconds']
    if phase == 'train':
        base.update(train=True, model='', inputs=[], node=desc['train_host'], limit=limit[method])
    else:
        admission = read(reader / (method+'-admission.json'))
        cm.require(admission['method'] == method and
                   cm.digest(admission['proof']) == admission['sha'], 'missing admission')
        base.update(train=False, model=admission['model'])
        if phase == 'cold':
            base.update(inputs=[design.target.ticks], node=desc['cold_host'],
                        start=design.test.index(design.target), limit=limit['cold'])
        else:
            index = ('part0', 'part1', 'part2').index(phase)
            first = index*11
            base.update(inputs=[p.ticks for p in design.test[first:first+11]],
                        start=first, node=desc['test_hosts'][index], limit=limit['block'])
    if desc.get('name') in ('C9', 'C9R', 'C10', 'C11', 'C12', 'C13', 'C14', 'C14R', 'C15'):
        # Bind release to the specific sealed split, executable and component.
        cm.require(method in ('D','A') and phase in ('train','part0','part1','part2','cold'),
                   'unsupported task')
        verify_declaration(reader)
        if phase != 'train':
            proof = admission['proof']
            cm.require(proof['protocol'] == read(reader / 'sealed/commitment.json')['design'] and
                       admission['released'] >= desc['time'] and admission['model'], 'wrong admission')
    write(folder / (method+'-'+phase+'.json'), base)

def admit(reader, folder, method):
    from .packet_project_reader import observation
    from .packet_project_worker import properties
    r = reader / 'sealed'
    commitment = read(r / 'commitment.json')
    design, banned = al.verify_seal(r, commitment)
    prefix = method + '-train'
    desc = read(reader / 'declaration.json')
    if desc.get('name') in ('C9', 'C9R', 'C10', 'C11', 'C12', 'C13', 'C14', 'C14R', 'C15'):
        job = read(folder / (prefix+'.json'))
        verify_declaration(reader)
        cm.require(job['method'] == method and job['train'] and job['phase'] == 'train' and
                   job['binary'] == desc['binary'] and job['node'] == desc['train_host'] and
                   job['target'] == list(design.target.ticks) and
                   job['calibration'] == [list(p.ticks) for p in design.calibration[1:]] and
                   read(folder / prefix / 'usage.json')['start'] >= desc['time'], 'unfrozen training')
    rows, model, source, graph = observation(folder / prefix, folder / (prefix+'.json'))
    floor = None
    if read(reader / 'declaration.json').get('robust'):
        cm.require(read(folder / (prefix+'.json')).get('robust') is True, 'training mode')
        q = model['stability']
        # Independent binary on the reader replays the isolated training forecast.
        prediction = read(reader / 'stability_prediction.json')[method]
        cm.require(all(abs(q[key] - prediction[key]) < 1e-12
                       for key in ('low', 'high', 'initial_low', 'initial_high')) and
                   q['limiter'] == prediction['limiter'], 'training forecast mismatch')
        floor = q['low']
        cm.require(0 < floor < q['high'] and abs(q['high'] - model['late_max']) < 1e-10 and
                   q['margin'] == (q['high']-floor)/(q['high']+floor) and
                   q['margin'] >= q['initial_margin'], 'invalid training margin')
    proof = cm.calibrate(design, commitment['design'], banned, source, graph,
                         rows[:17], rows[17:34], rows[34:], reference_threshold=.99, training_floor=floor)
    cm.require(proof['threshold'] == model['threshold'] and
               proof['lower'] == max(model['early_max'], model['foil_max'], floor or 0.) and
               proof['upper'] == model['late_max'], 'calibration mismatch')
    details = []
    for i, t in enumerate(rows):
        ref = design.calibration[i % 17]
        details.append(cm.measure(t, ref, graph if i >= 17 else source,
                                  proof['threshold'] if i >= 17 else .99))
    cm.require(details[17]['spikes'] == [model['confirmed_tick']], 'confirmation onset')
    result = dict(method=method, model=properties(folder / prefix)['PacketModel'], proof=proof,
                  sha=cm.digest(proof), details=details, released=time.time())
    write(reader / (method+'-admission.json'), result)
    return proof['lower'], proof['upper'], proof['threshold']


def prefix_observation(row, cue):
    """Use only the two predeclared somatic samples, no future input or label."""
    import math
    cm.require(cue['ticks'] == [490,510] and 0 <= cue['radius'] < 1, 'prefix format')
    v1, v2 = row.potential[490], row.potential[510]
    dist = math.hypot(v1-cue['v1'], v2-cue['v2'])
    cm.require(math.isfinite(dist), 'prefix distance')
    return dict(v1=v1, v2=v2, distance=dist, match=dist < cue['radius'])


def prefix_summary(rows, cold, design, admission, result):
    """Separate an early, provisional cue from spikes of the native receiver."""
    import json
    fit = json.loads(admission['model'])
    cue = fit['prefix']
    cm.require(cue['omitted_peak'] < fit['threshold'] and
               0 <= cue['omitted_tick'] <= cm.END, 'omission guard')
    values = [prefix_observation(row, cue) for row in rows]
    target = design.test.index(design.target)
    cm.require([row.slot for row in rows] == list(range(33)) and cold.slot == target,
               'prefix slot order')
    other = [v for i,v in enumerate(values) if i != target]
    repeat = prefix_observation(cold, cue)
    early = sum(item['early'] for item in result['observed'])
    stronger = sum(v['v2'] >= values[target]['v2'] for v in other)
    fp = sum(v['match'] for v in other)
    return dict(observed=values, target_slot=target, target=values[target],
                cold_equal=repeat == values[target], cue_false_positives=fp,
                higher_or_equal_at_510=stronger, native_early_spikes=early,
                nearest_negative=min(v['distance'] for v in other),
                criterion_met=values[target]['match'] and not fp and not early and
                              repeat == values[target],
                identical_prefix_if_omitted=True, predicted_omission_peak=cue['omitted_peak'])


def check_live_prefix(rows, cue, recorded):
    """Reconstruct a causal readout from the source and voltage tracks alone."""
    import math
    expected = []
    cm.require(type(recorded) is list and all(type(k) is int for k in recorded),
               'prefix tick format')
    cm.require(cue['ticks'] == [490,510] and 0 <= cue['radius'] < 1, 'prefix format')
    if cue['radius']:
        for row in rows:
            origin = next((i for i, v in enumerate(row.source) if v > 0), None)
            cm.require(origin is not None and origin+490 < len(row.potential), 'prefix origin')
            distance = math.hypot(row.potential[origin+470]-cue['v1'],
                                  row.potential[origin+490]-cue['v2'])
            cm.require(math.isfinite(distance), 'prefix distance')
            expected.append(origin+490 if distance < cue['radius'] else -1)
    cm.require(expected == recorded, 'live prefix mismatch')
    return expected


def live_summary(rows, cold, design, admission, result, recorded):
    import json
    import math
    cue = json.loads(admission['model'])['prefix']
    if not cue['radius']:
        return dict(available=False, criterion_met=None, live_ticks=recorded)
    summary = prefix_summary(rows, cold, design, admission, result)
    slot = summary['target_slot']
    cm.require(all(r.source.index(1.) == 20 for r in [*rows, cold]), 'C12 source origin')
    ticks = sum(recorded[:3], [])
    cm.require(ticks == [510 if v['match'] else -1 for v in summary['observed']]
               and recorded[3] == [510 if prefix_observation(cold, cue)['match'] else -1],
               'C12 prefix summary mismatch')
    shifts = {}
    for delta in (-1, 1):
        hits = [i for i,r in enumerate(rows)
                if math.hypot(r.potential[490+delta]-cue['v1'],
                              r.potential[510+delta]-cue['v2']) < cue['radius']]
        shifts[str(delta)] = dict(target=slot in hits, negative_slots=[i for i in hits if i != slot])
    summary.update(available=True, live_ticks=recorded, radius=cue['radius'],
                   lead_ms=(520-ticks[slot])/20 if ticks[slot] >= 0 else None,
                   negative_slots=[i for i,k in enumerate(ticks) if k >= 0 and i != slot],
                   voltage_only_shift=shifts)
    return summary


def score(reader, folder, method):
    import json
    from .packet_project_reader import observation
    from .packet_project_worker import properties
    r = reader / 'sealed'
    design, banned = al.verify_seal(r, read(r / 'commitment.json'))
    admission = read(reader / (method+'-admission.json'))
    rows = []
    experiment = read(reader/'declaration.json').get('name')
    recorded = []
    for part in ('part0', 'part1', 'part2', 'cold'):
        name = method+'-'+part
        task_file = folder / (name+'.json')
        cm.require(read(task_file)['model'] == admission['model'], 'model changed')
        block, _, _, graph = observation(folder / name, task_file)
        cm.require(graph == admission['proof']['graph'], 'graph changed')
        if experiment in ('C12','C13', 'C14', 'C14R', 'C15'):
            ticks = json.loads(properties(folder / name)['PacketPrefixTicks'])
            if method == 'D':
                cue = json.loads(admission['model'])['prefix']
                recorded.append(check_live_prefix(block, cue, ticks))
            else:
                cm.require(ticks == [], 'axon prefix')
        if part == 'cold':
            cold, = block
        else:
            rows.extend(block)
    result = cm.evaluate(design, design.verify(banned), banned, admission['proof'],
                         admission['sha'], rows, cold)
    if method == 'D' and experiment == 'C11':
        result['prefix'] = prefix_summary(rows, cold, design, admission, result)
    if method == 'D' and experiment in ('C12','C13', 'C14', 'C14R', 'C15'):
        result['prefix'] = live_summary(rows, cold, design, admission, result, recorded)
    if experiment in ('C13', 'C14', 'C14R', 'C15'):
        al.check_contrasts(design)
        groups = {}
        for group in ('second','third','both','other'):
            slots = [i for i,p in enumerate(design.test) if al.contrast_group(design.target,p)==group]
            groups[group] = dict(slots=slots, false_positives=sum(
                bool(result['observed'][i]['spikes']) for i in slots))
        cm.require(sum(g['false_positives'] for g in groups.values()) ==
                   result['false_positives'], 'inconsistent contrast totals')
        result['contrasts'] = groups
    write(reader / (method+'-result.json'), result)
    return result
