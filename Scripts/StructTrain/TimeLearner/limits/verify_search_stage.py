"""Cross-check paired stage 22 readings, including the input and time contracts."""
import csv
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require


def read(name):
    with Path(name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def verify():
    standard, waveform, panel = [read(key+'.csv') for key in ('stem', 'width', 'panel')]
    require(len(standard) == len(waveform) == 6 and len(panel) == 30, 'sample size')
    for s, w in zip(standard, waveform):
        key = s['source'], s['row']
        duplicate, = (r for r in panel if (r['source'], r['row']) == key)
        require(all(s[k] == w[k] for k in ('input', 'label', 'stem', 'paths', 'original', 'binary')),
                'not the same stem, paths or source')
        require(all(duplicate[k] == w[k] for k in duplicate if k in w), 'repeat did not match')
        require(float(s['max_error']) <= 1e-12 and w['equal_contacts'] == '0', 'replay or waveform')
    for name in sorted({s['source'] for s in standard}):
        rows = [r for r in panel if r['source'] == name]
        require(len(rows) == 10 and len(set(r['row'] for r in rows)) == 10 and
                sum(r['role'] == 'train' for r in rows) == 9, 'wrong panel')
        upper = min(float(r['late']) for r in rows if r['label'] == 'accept')
        lower, cause = max((max(float(r[k]) for k in (['early'] if r['label'] == 'accept' else
                                                       ['early', 'late', 'tail'])), r['input']) for r in rows)
        print(name, 'waveform gap', upper-lower, 'limiting input', cause)
    moves = read('move.csv')
    keys = {(r['site'], r['threshold_from']) for r in moves}
    require(len(keys) == 4 and len(moves) == 20, 'uncrossed movement')
    samples = {r['ticks'] for r in moves}
    for key in sorted(keys):
        cells = [r for r in moves if (r['site'], r['threshold_from']) == key]
        require(len(samples) == 5 and {r['ticks'] for r in cells} == samples, 'unpaired samples')
        print(key, cells[0]['map_positive_errors'], cells[0]['map_false'])
    streams = [read('G02'+m+'T3-base.csv') for m in 'AD']
    for a,d in zip(*streams):
        require(all(a[k] == d[k] for k in ('quartet','insertion','predecessor','omitted','end','plan')),
                'different stream or edit')
        print(a['trial'], 'axon', a['events'], 'dendrite', d['events'])
    require(all(len(s) == 3 for s in streams), 'incomplete stream experiment')


if __name__ == '__main__':
    verify()
