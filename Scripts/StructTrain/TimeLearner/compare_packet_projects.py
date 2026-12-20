"""Post-release comparison of two independently admitted Packet25 classifiers."""
from . import common_temporal_comparison as cm
from .common_temporal_allocation import verify_seal, contrast_group
from .packet_project_reader import read
from .packet_recheck import FROZEN_D, version_for, verify_declaration
from .packet_project_worker import write, sha
import csv
import json


def accumulated(values):
    # Reproduce the original ordered binary64 accumulation on Python 3.12+.
    total = 0.
    for value in values:
        total += value
    return total


def compare(reader, projects):
    sealed = reader / 'sealed'
    commitment = read(sealed / 'commitment.json')
    design, banned = verify_seal(sealed, commitment)
    declaration = read(reader/'declaration.json')
    results = {m: read(reader / (m+'-result.json')) for m in 'DA'}
    pairs = cm.compare(design, banned, results['D'], results['A'])
    table = []
    summary = dict(target=list(design.target.ticks), design=commitment['design'],
                   protocol=commitment['protocol'], negative_responses=pairs['negative_responses'])
    if declaration.get('name') == 'C8S':
        summary['versions'] = {m: version_for(declaration, m)['binary'] for m in 'DA'}
    for row in pairs['pairs']:
        slot = row['slot']
        p = design.test[slot]
        kind = 'target' if row['target'] else 'near' if cm.near_target(p, design.target) else 'other'
        line = dict(slot=slot, packet=row['packet'], group=kind, ticks=' '.join(map(str, p.ticks)))
        for m in 'DA':
            v = results[m]['observed'][slot]
            line[m+'_spikes'] = json.dumps(v['spikes'])
            line[m+'_peak'] = max(v['before'], v['after'])
        if declaration.get('name') in ('C12','C13', 'C14', 'C14R', 'C15'):
            cue = results['D']['prefix']
            line['D_prefix_tick'] = (cue['live_ticks'][slot//11][slot%11]
                                     if cue['available'] else None)
            line['D_prefix_distance'] = (cue['observed'][slot]['distance']
                                         if cue['available'] else None)
        if declaration.get('name') in ('C13', 'C14', 'C14R', 'C15'):
            line['contrast'] = contrast_group(design.target,p)
        table.append(line)
    with (reader/'pairs.csv').open('x', newline='', encoding='utf-8-sig') as f:
        out = csv.DictWriter(f, fieldnames=table[0], delimiter=';')
        out.writeheader()
        out.writerows(table)
    for m in 'DA':
        result = results[m]
        admission = read(reader / (m+'-admission.json'))
        proof = admission['proof']
        model = json.loads(admission['model'])
        cm.require(result['admission'] == cm.digest(proof) == admission['sha'], 'admission')
        cm.require(model['threshold'] == proof['threshold'], 'threshold')
        costs = {}
        for phase in ('train', 'part0', 'part1', 'part2', 'cold'):
            name = m+'-'+phase
            p = projects / name
            use = read(p/'usage.json')
            task = read(projects / (name+'.json'))
            cm.require(sha(projects / (name+'.json')) == use['task'] and use['code'] == 0
                       and use['binary'] == task['binary'] == version_for(declaration, m)['binary'],
                       'execution')
            if phase != 'train':
                cm.require(use['start'] >= admission['released']-10, 'premature test access')
            costs[phase] = {k: use[k] for k in ('cpu','wall','rss_kib','node','start')}
            costs[phase]['bytes'] = sum(x['bytes'] for x in use['raw'])
        neg = [x for x in table if x['group'] != 'target']
        worst = max(neg, key=lambda x: x[m+'_peak'])
        level = proof['threshold']
        raw = sum(v['bytes'] for v in costs.values())
        target = result['target']
        summary[m] = dict(lower=proof['lower'], upper=proof['upper'], threshold=level,
                          relative_halfwidth_percent=100*(proof['upper']-level)/level,
                          target=target, latency_ms=[(i-520)/20 for i in target['spikes'] if i>=520],
                          by_group=result['by_group'], negatives=result['negatives'],
                          false_positives=result['false_positives'], cold_equal=result['cold_equal'],
                          largest_negative_peak=worst[m+'_peak'], peak_slot=worst['slot'],
                          negative_gap=level-worst[m+'_peak'], model=model, costs=costs, bytes=raw,
                          peak_process_kib=max(v['rss_kib'] for v in costs.values()),
                          cpu=accumulated(v['cpu'] for v in costs.values()),
                          occupied_seconds=accumulated(v['wall'] for v in costs.values()),
                          test_block_wall_max=max(v['wall'] for k,v in costs.items() if k.startswith('part')))
    if declaration.get('name') in ('C12','C13', 'C14', 'C14R', 'C15'):
        summary['D']['prefix'] = {k:v for k,v in results['D']['prefix'].items()
                                  if k not in ('observed', 'live_ticks')}
    if declaration.get('name') in ('C13', 'C14', 'C14R', 'C15'):
        for method in 'DA':
            summary[method]['contrasts'] = results[method]['contrasts']
    write(reader/'comparison.json', summary)
    return summary


def verify_archive(root):
    """Reconstruct both admissions and all decisions solely from archived records."""
    import tempfile
    import shutil
    from pathlib import Path
    from .packet_project_allocation import admit, score, task
    original = root / 'reader'
    jobs = root / 'projects'
    with tempfile.TemporaryDirectory() as temp:
        reader = Path(temp)
        shutil.copytree(original / 'sealed', reader / 'sealed')
        shutil.copyfile(original / 'declaration.json', reader / 'declaration.json')
        declaration = read(reader / 'declaration.json')
        if declaration.get('robust'):
            shutil.copyfile(original / 'stability_prediction.json', reader / 'stability_prediction.json')
        if declaration.get('name') == 'C8S':
            for key, value in FROZEN_D.items():
                if key != 'declaration.json':
                    cm.require(sha(original/key) == value, 'changed '+key)
        verify_declaration(reader)
        for method in 'DA':
            name = method+'-train'
            train = read(jobs / (name+'.json'))
            cm.require(train['train'] and train['method'] == method and
                       train['node'] == declaration['train_host'], 'training task')
            if declaration.get('name') in ('C8R', 'C8S', 'C9', 'C9R', 'C10', 'C11', 'C12', 'C13', 'C14', 'C14R', 'C15'):
                version = version_for(declaration, method)
                cm.require(read(jobs / name / 'usage.json')['start'] >= version['time']
                           and train['binary'] == version['binary'], 'unfrozen training')
            if declaration.get('name') in ('C9','C9R','C10','C11', 'C12', 'C13', 'C14', 'C14R', 'C15'):
                task(reader, reader, method, 'train')
                cm.require(read(reader / (name+'.json')) == train, 'training mismatch')
            admit(reader, jobs, method)
            filename = method + '-admission.json'
            old = read(original / filename)
            current = read(reader / filename)
            current['released'] = old['released']
            cm.require(current == old, 'admission')
            (reader / filename).write_text(json.dumps(current))
            for phase in ('part0','part1','part2','cold'):
                if declaration.get('name') in ('C9','C9R','C10','C11', 'C12', 'C13', 'C14', 'C14R', 'C15'):
                    # Reconstruct the job from the original split and frozen model.
                    task(reader, reader, method, phase)
                    filename = method+'-'+phase+'.json'
                    cm.require(read(reader / filename) == read(jobs / filename), 'task mismatch')
                job = read(jobs / (method+'-'+phase+'.json'))
                cm.require(not job['train'] and job['method'] == method and job['phase'] == phase
                           and job['target'] == train['target'] and job['calibration'] == train['calibration'],
                           'test task')
            result = score(reader, jobs, method)
            cm.require(result == read(original / (method+'-result.json')), 'evaluation')
        summary = compare(reader, jobs)
        cm.require(summary == read(original / 'comparison.json') and
                   sha(reader / 'pairs.csv') == sha(original / 'pairs.csv'), 'pair table')
        return summary


if __name__ == '__main__':
    from argparse import ArgumentParser
    from pathlib import Path
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='Directory with reader/ and projects/')
    print(json.dumps(verify_archive(parser.parse_args().archive), indent=2))
