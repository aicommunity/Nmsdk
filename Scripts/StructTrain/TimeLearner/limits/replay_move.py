"""Cross the two frozen G09 contact positions and thresholds on the same physical inputs."""
import argparse
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.check_local_variation import signals, table, score, classify, YES, NO
from TimeLearner.limits.fixed_grid import verify, properties, sha, require, encode

SOURCES = ('G09DT3-base', 'G09DT3-structure')


def inspect(name):
    src = Path('models')/name
    m = Path('maps')/name
    fit = verify(src)
    model = json.loads(properties(src/'project')['PacketModel'])
    binding = json.loads((m/'source.json').read_bytes())
    require(fit['model'] == binding['model'] and binding['data'] == sha(m/'peaks.gz') and
            encode(fit, model) == (m/'model.txt').read_text(), 'graph or map changed')
    req = dict(model['request'])
    site = req.pop('site')
    require(fit['rule'] == 'tolerant' and site == (60 if name == SOURCES[0] else 59),
            'wrong contact')
    return fit, req, site


def compare(args):
    control, q, _ = inspect(SOURCES[0])
    candidates = [inspect(name) for name in SOURCES]
    levels = {site: f['threshold'] for f, _, site in candidates}
    selected = set()
    for f, other, site in candidates:
        require(other == q and f['target'] == control['target'], 'different circuit or assignment')
        summary = json.loads((Path('maps')/f['name']/'summary.json').read_bytes())
        for key in ('target', 'weakest_positive', 'strongest_negative', 'nearest_false'):
            if summary['chosen'].get(key):
                selected.add(tuple(summary['chosen'][key]['ticks']))
    for f, _, site in candidates:
        rows = []
        counts = {s: [0, 0] for s in levels}
        with gzip.open(Path('maps')/f['name']/'peaks.gz', 'rt') as source:
            for x, y, early, late, tail, _ in map(str.split, source):
                ticks = (20, int(x), int(y), 520)
                label = classify(f['target'], ticks, f['rule'])[1]
                for s, theta in levels.items():
                    early_hit = float(early) >= theta
                    positive = not early_hit and float(late) >= theta
                    negative = max(map(float, (early, late, tail))) < theta
                    counts[s][0] += int(label == YES and not positive)
                    counts[s][1] += int(label == NO and not negative)
                    if ticks in selected:
                        rows.append((s, ticks, label, not negative, early_hit, positive))
        tests = [('own' if s == site else 'other', f'p{t[1]}_{t[2]}', list(t), False)
                 for s, t, *_ in rows]
        measured = signals(args, f['name'], tests, dict(own=None, other=levels[119-site]))
        require(len(measured) == len(tests) == 2*len(selected), 'missing pair')
        for (s, ticks, label, response, early, positive), case in zip(rows, tests):
            _, r, _, _ = measured[case[0], case[1], False]
            spikes = r['events']
            first = spikes[0] if spikes else None
            require(bool(spikes) == response and (first is not None and first < 520) == early and
                    (first is not None and 520 <= first <= 1020) == positive, 'first response mismatch')
            yield dict(site=site, threshold_from=s, theta=levels[s], map_positive_errors=counts[s][0],
                       map_false=counts[s][1], ticks=list(ticks), label=label, events=spikes,
                       correct=score(label, 520, spikes)['correct'], recording=r['recording'],
                       model=f['model'], binary=f['binary'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe', type=Path)
    p.add_argument('--loader', nargs=2)
    p.add_argument('--jobs', type=int, default=1)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    if a.exe:
        Path('diagnosis').mkdir(exist_ok=True)
    table(a.output, list(compare(a)))
