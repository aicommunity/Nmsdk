"""Собрать параметры всех сохранённых моделей PacketMode и записанные отклики.

Источники только читаются: задания *-part0.json и исходные записи raw/*.raw.gz.
Результат: models.txt для exhaustive.cpp, models.json для повторных предъявлений,
recorded.csv со всеми записанными максимумами и разрядами.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv, gzip, json, struct, sys
import numpy as np

SAMPLES = 30001
PHASES = ('part0', 'part1', 'part2', 'cold')


def raw(path):
    """Прочитать запись: заголовок JSON, затем окна 40+40*SAMPLES+8 байт (big endian)."""
    data = gzip.open(path).read()
    pos = data.index(b'\n') + 1
    rows = []
    size = 8 + 8 + 32 + SAMPLES*40
    while pos + size <= len(data):
        phase, index, thr, *isi = struct.unpack('>iid4d', data[pos:pos+48])
        x = np.frombuffer(data, '>f8', SAMPLES*5, pos+48).reshape(SAMPLES, 5)
        stim, out, pot = x[:, 1] > 0, x[:, 2] > 0, x[:, 3]
        on = lambda y: (np.flatnonzero(y & ~np.r_[False, y[:-1]])).tolist()
        rows.append(dict(phase=phase, index=index, threshold=thr, ticks=on(stim), spikes=on(out),
                         peak=float(pot.max()), at=int(pot.argmax())))
        pos += size
    return dict(rows=rows, rest=len(data)-pos)


def contacts(q):
    """Контакты ветви (сечение, 1e7/R), множители ёмкости и последнее сечение."""
    s, n, unit = q.get('site'), q['length'], 1e7/344e6
    if 'branch_counts' in q:
        c = q['branch_counts']; tip = q.get('tip', n)
        v = [(j, k*1e7/344e6) for j, k in zip((tip, n, s, 1), c) if k]
        return max(tip, n), v, []
    if 'direction' in q:                       # перенос групп контактов
        d, r = q['direction'], q['resistance']; u = round(r/86e6); mid = q.get('middle_moved', u//4)
        v = [(1, u), (s, u-mid), (s+d, mid), (n, u-q['moved']), (n+d, q['moved'])]
        return n+(d > 0), [(j, k*1e7/r) for j, k in v if k], []
    if 'tip_quarters' in q or 'tip_eighths' in q:
        eight = 'tip_eighths' in q; u = 8 if eight else 4; r = q['resistance']; v = [(1, u)]
        for pos, k in ((n, q['tip_eighths' if eight else 'tip_quarters']), (s, q['middle_eighths' if eight else 'middle_quarters'])):
            if eight:
                a, b, m = pos, pos+(k > 0)-(k < 0), abs(k)
            else:
                whole = int(k/4); rem = k-4*whole; a = pos+whole; b = a+(rem > 0)-(rem < 0); m = abs(rem)
            v += [(a, u-m)] + ([(b, m)] if m else [])
        v = [x for x in v if x[1]]
        return max(j for j, _ in v), [(j, k*1e7/r) for j, k in v], []
    tip = q.get('tip', 0); end = tip or n
    v = [(s, q.get('middle_contacts', 2)*1e7/q['resistance']),
         (end, 1e7/(86e6 if tip else q['shared_resistance'])), (1, 1e7/86e6)]
    if tip:
        v.append((n, 1e7/86e6))
    return end, v, [(2, s, q['middle_scale']), (s+1, n, q['distal_scale'])]


def one(path):
    path = Path(path); job = json.loads(path.read_text('utf-8-sig')); name = path.name[:-len('-part0.json')]
    if not job.get('model'):
        return None
    fit = json.loads(job['model']); q = fit['request']; rec, broken = [], []
    for phase in PHASES:
        for f in (path.parent/f'{name}-{phase}'/'raw').glob('*.raw.gz'):
            try:
                r = raw(f)
            except Exception as e:
                broken.append(f'{phase}: {type(e).__name__}'); continue
            rec += [dict(x, part=phase) for x in r['rows']]
            if r['rest']:
                broken.append(f'{phase}: rest {r["rest"]}')
    return dict(path=str(path), name=name, method=job['method'], target=job['target'], baseline=job.get('baseline', 0),
                robust=job.get('robust', False), binary=job['binary'], calibration=job['calibration'],
                model=job['model'], threshold=fit['threshold'], request=q, records=rec, broken=broken,
                stability=fit.get('stability'))


def main(base, out):
    base, out = Path(base), Path(out); out.mkdir(parents=True, exist_ok=True)
    files = sorted(str(p) for p in base.rglob('*-part0.json') if p.parent.name != 'raw' and not p.with_suffix('').name.startswith('.'))
    with ProcessPoolExecutor(8) as pool:
        found = [x for x in pool.map(one, files, chunksize=2) if x]
    groups, table = {}, []
    for x in found:
        task = Path(x['path']).relative_to(base).parts
        x['series'] = task[0]; x['task'] = task[1] if task[0] in ('S25', 'S26', 'D341', 'D349', 'D430', 'D424', 'D421', 'D395') and len(task) > 3 else task[0]
        t = x['target']; thr = repr(x['threshold'])
        if x['method'] == 'A':
            q = x['request']; d = q.get('unit_links') or q['delays']
            body = ' '.join(map(repr, [*map(int, d), q['gain'], q['turn_on'], *map(float, q.get('synapse_ohms', [86e6]*4))]))
        else:
            end, c, s = contacts(x['request'])
            body = ' '.join(map(str, [end, len(c), *sum(([j, repr(g)] for j, g in c), []), len(s), *sum(([a, b, repr(float(k))] for a, b, k in s), [])]))
        key = (x['series'], x['method'], thr, tuple(t), body)
        groups.setdefault(key, []).append(x)
        for r in x['records']:
            table.append([x['series'], x['name'], r['part'], ' '.join(map(str, r['ticks'])), repr(r['peak']), r['at'], ' '.join(map(str, r['spikes'])), repr(r['threshold'])])
    lines, saved = [], []
    for i, ((series, kind, thr, t, body), xs) in enumerate(groups.items()):
        names = '+'.join(sorted({x['task']+':'+x['name'] if x['task'] != series else x['name'] for x in xs}))
        lines.append(f'M {series} {names} {kind} {thr} {t[1]} {t[2]} {body}')
        peaks = {tuple(r['ticks']): r['peak'] for x in xs for r in x['records'] if len(r['ticks']) == 4 and r['ticks'][0] == 20 and r['ticks'][3] == 520}
        lines += [f'R {k[1]} {k[2]} {v!r}' for k, v in sorted(peaks.items())]
        a = xs[0]
        saved.append(dict(series=series, names=names, method=kind, target=list(t), line=lines[-1-len(peaks)], sources=[x['path'] for x in xs],
                          **{k: a[k] for k in ('baseline', 'robust', 'binary', 'calibration', 'model', 'threshold', 'stability')},
                          broken=sum((x['broken'] for x in xs), [])))
    (out/'models.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8', newline='\n')
    (out/'models.json').write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding='utf-8')
    with (out/'recorded.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';'); w.writerow('series method part ticks peak peak_tick spikes threshold'.split()); w.writerows(table)
    print(len(files), 'jobs;', len(found), 'with a model;', len(groups), 'distinct models;', len(table), 'recorded windows;',
          'problems:', [(x['series'], x['name'], x['broken']) for x in found if x['broken']][:8])


if __name__ == '__main__':
    main(*sys.argv[1:])
