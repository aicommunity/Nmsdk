"""Aggregate completed U04 trials on user-X99 without fitting to the controls."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from measure import N, cases, ids, labels, need


def main(root):
    data = json.loads((root / 'summary.json').read_text())
    models = data['models']
    need(len(models) == 4, 'model count')
    report = {}
    for i, m in enumerate(models, 1):
        need(m['admitted'], 'threshold missing')
        name = f'm{i:02d}'
        # Compare *all* recorded columns of the initial and reconstructed example.
        with (root / f'{name}.tsv').open('rb') as f:
            next(f)
            cold = b''.join(next(f) for _ in range(N))
        reload = (root / f'{name}.reload').read_bytes()
        replay = root.parent / 'replay01' / (name+'.replay')
        # The first M40 build wrote the auxiliary file with six significant
        # digits. Do not waive equality: require a full independent replay.
        if cold != reload:
            need(replay.is_file(), 'full precision replay required')
            short = []
            for line in cold.decode('ascii').splitlines():
                row = line.split('\t')
                short.append('\t'.join(row[:2]+[format(float(v), '.6g') for v in row[2:]]))
            need(('\n'.join(short)+'\n').encode('ascii') == reload, 'auxiliary file mismatch')
        if replay.is_file():
            need(cold == replay.read_bytes(), 'cold response mismatch')
            need(replay.with_suffix('.design').read_bytes() == (root / f'{name}.design').read_bytes(),
                 'different replay design')
        need((root / f'{name}.design').read_text().startswith('U04D1 '), 'design')
    report['reloads'] = len(models)
    report['traces_sha256'] = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.glob('m??.tsv'))}
    cables = [c for m in models for c in m['cables']]
    report['max_centroid_error'] = max(abs(c['centroid_error']) for c in cables)
    report['peak_error_range'] = [min(c['peak_error'] for c in cables), max(c['peak_error'] for c in cables)]
    report['max_spatial'] = max(m['spatial'] for m in models)
    report['temporal_range'] = [fn(y for m in models for y in m['temporal'].values()) for fn in (min, max)]
    report['max_shift_potential'] = max(y for m in models for y in m['shifts'].values())
    report['shifted_spike_mismatches'] = sum(
        [t + 37 for t in m['outputs']['ref'+c]['fronts']] != m['outputs']['shift'+c]['fronts']
        for m in models for c in cases)
    report['first_disagreements'] = sum(not m['outputs'][k]['first_agrees'] for m in models for k in labels)
    report['lengths'] = {
        c['length']: [c['lag'], c['peak_delay'], c['centroid_delay'], c['peak'], c['ratio']]
        for c in sorted(cables, key=lambda a: a['length'])}
    for prefix in ('ref', 'shift'):
        own = [m['outputs'][f'{prefix}P{i}'] for i, m in enumerate(models, 1)]
        others = [m['outputs'][f'{prefix}P{j}'] for i, m in enumerate(models, 1) for j in ids if i != j]
        neg = [m['outputs'][f'{prefix}N{j}'] for m in models for j in ids]
        all_trials = own+others+neg
        union = [data['combined'][prefix+c] for c in cases]
        report[prefix] = dict(
            own_edges=[t['fronts'] for t in own],
            own_reactions=sum(bool(t['in_window']) for t in own),
            other_reactions=sum(bool(t['fronts']) for t in others),
            foil_reactions=sum(bool(t['fronts']) for t in neg),
            repeats=sum(t['repeats'] for t in all_trials),
            early=sum(t['before'] for t in all_trials),
            late=sum(t['after'] for t in all_trials),
            high_at_end=sum(t['high_at_end'] for t in all_trials),
            union_hits=sum(bool(t['in_window']) for t in union[::2]),
            union_exact=sum(t['in_window']==1 and len(t['fronts'])==1 for t in union[::2]),
            union_false=sum(bool(t['fronts']) for t in union[1::2]))
    with (root / 'audit.json').open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps({k:v for k,v in report.items() if not k.endswith('sha256')}, allow_nan=False))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
