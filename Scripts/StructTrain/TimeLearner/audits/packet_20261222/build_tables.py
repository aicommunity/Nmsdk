"""Собрать таблицы аудита из рабочих результатов: build_tables.py <рабочий каталог> <tables> <данные C*>."""
from collections import defaultdict
from pathlib import Path
import csv, json, re, statistics as st, sys

W, OUT, DATA = map(Path, sys.argv[1:4]); OUT.mkdir(parents=True, exist_ok=True)
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig'), delimiter=';'))


def wr(name, head, rows):
    with open(OUT/name, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(head); w.writerows(rows)
    print(name, len(rows))


def split(ms):  # 'C15:A-RC+C15:A-S' -> [(задача, метод)]
    return [tuple(m.split(':')) if ':' in m else (None, m) for m in ms.split('+')]


# 1. Полный перебор по моделям и подтверждение NeuroModeler
models = {(m['series'], m['names']): m for m in json.load(open(W/'models.json', encoding='utf-8'))}
native = rd(W/'native_rows.csv'); conf = defaultdict(lambda: [0, 0, 0])
for r in native:
    c = conf[r['series'], r['methods']]
    if r['role'] == 'помеха':
        c[0] += r['predicted_fire'] == '1'; c[1] += r['predicted_fire'] == r['native_fire'] == '1'; c[2] += r['predicted_fire'] == '0' and r['native_fire'] == '0'
full, rows = {}, []
miss = {(r[0], r[1]): r[3] for r in csv.reader(open(W/'miss.csv'), delimiter=';')}
for d in ('exA', 'exD0', 'exD1', 'exE'):
    for r in rd(W/d/'stdout.csv'):
        k = (r['task'], r['methods'])
        if k == ('C24', 'A-RC') and d != 'exE':
            continue
        full[k] = r
for k, r in sorted(full.items(), key=lambda x: (x[0][0][0], int(re.search(r'\d+', x[0][0])[0]), x[0])):
    m = models[k]; c = conf[k]
    rows.append([k[0], k[1], m['method'], m['target'][1], m['target'][2], r['records'], r['margin_ppm'], r['false'], r['excess_ppm'] if int(r['false']) else '', r['nearest'],
                 r['d1'], r['d2'], r['d3_5'], r['d6_20'], r['d21'], miss.get(k, ''), c[1] if c[0] else '', c[0] if c[0] else ''])
wr('01_полный_перебор.csv', ['серия', 'режимы', 'метод', 't2', 't3', 'сверено записей', 'запас на цели, млн-1', 'ложных ответов', 'превышение порога ложным ответом, млн-1', 'ближайшая ложная (dt2,dt3)',
   'на 1 такт', 'на 2', '3-5', '6-20', 'более 20', 'вероятность пропуска проверкой на 32 помехах', 'подтверждено NeuroModeler', 'предъявлено NeuroModeler'], rows)
exact = {(t or s, m): r for (s, ms), r in full.items() for t, m in split(ms)}

# 2. Таблица первых попыток
fa = rd(DATA/'C35/first_attempts.csv'); per, res, good = [], defaultdict(lambda: [0, 0, 0, 0]), defaultdict(set)
for r in fa:
    a = res[r['method']]; a[0] += 1; f = exact.get((r['task'], r['method'])); done = not r['error'] and r['target'] == '1'
    if done:
        a[1] += 1; a[2] += r['fp'] == '0'; ok = int(f['false']) == 0; a[3] += ok
        if ok: good[r['method']].add(r['task'])
    per.append([r['task'], r['method'], 'допущена' if done else 'отказ', r['error'], r['training_windows'], r['fp'] if done else '', f['false'] if done else ''])
wr('02_первые_попытки.csv', ['задача', 'метод', 'обучение', 'причина отказа', 'учебных окон', 'ложных из 32', 'ложных из 72770'], per)
from math import comb


def cp(k, n):
    cdf = lambda k, p: sum(comb(n, i)*p**i*(1-p)**(n-i) for i in range(k+1))

    def solve(f):
        a, c = 0., 1.
        for _ in range(60):
            m = (a+c)/2; a, c = (m, c) if f(m) else (a, m)
        return a
    return (0. if not k else solve(lambda p: 1-cdf(k-1, p) < .025), 1. if k == n else solve(lambda p: cdf(k, p) > .025))


wr('03_сводка_18_задач.csv', ['метод', 'задач', 'допущено', 'верно в отчёте', 'верно при полном переборе', 'доля', 'нижняя граница 95%', 'верхняя граница 95%'],
   [[m, *a, round(a[3]/a[0], 3), *(round(x, 3) for x in cp(a[3], a[0]))] for m, a in res.items()])
pairs = []
for a, b in (('A-full', 'D-full'), ('D-full', 'D-RC'), ('A-full', 'A-S'), ('A-S', 'D-S')):
    x, y = len(good[a]-good[b]), len(good[b]-good[a]); n = x+y; p = min(1, 2*sum(comb(n, i) for i in range(min(x, y)+1))/2**n) if n else 1
    pairs.append([a, b, x, y, round(p, 4)])
wr('04_парные_сравнения.csv', ['первый', 'второй', 'только первый', 'только второй', 'p, точный критерий'], pairs)

# 3. NeuroModeler
wr('05_предъявления_NeuroModeler.csv', list(native[0]), [list(r.values()) for r in native])
if (W/'native_t.csv').exists():
    t = rd(W/'native_t.csv'); wr('06_входы_вне_сетки_NeuroModeler.csv', list(t[0]), [list(r.values()) for r in t])
f = rd(W/'falsel/stdout.csv'); wr('07_список_ложных_ответов.csv', list(f[0]), [list(r.values()) for r in f])

# 4. Входы вне сетки, вклад импульсов
off = defaultdict(lambda: defaultdict(dict))
for src, tag in (('off', 'сохранённые'), ('offz', 'с допуском')):
    if (W/src/'stdout.csv').exists():
        for r in rd(W/src/'stdout.csv'):
            off[tag, r['kind'], r['task'], r['methods']][r['test']][float(r['value'])] = (float(r['peak_over_threshold']), int(r['fires']))
rows = []
for tag in ('сохранённые', 'с допуском'):
    for k in 'AD':
        ms = [v for (t, kk, *_), v in off.items() if t == tag and kk == k]
        for test in ('omitted', 'extra_inside', 'last_shift', 'first_shift', 'tempo', 'before'):
            for v in sorted({v for m in ms for v in m[test]}):
                x = [m[test][v] for m in ms if v in m[test]]; q = [m[test][v][0]/m['target'][0.][0] for m in ms if v in m[test]]
                rows.append([tag, k, test, v, len(x), sum(a[1] for a in x), round(sum(a[1] for a in x)/len(x), 4), round(st.median(q), 5), round(max(a[0] for a in x), 5)])
wr('08_входы_вне_сетки.csv', ['модели', 'метод', 'воздействие', 'значение', 'моделей', 'ответили', 'доля', 'максимум к цели, медиана', 'наибольший максимум к порогу'], rows)

# 5. Устойчивость
rows = []
for tag, files in (('сохранённые', ['robA', 'robD0', 'robD1_0', 'robD1_1', 'robD1_2']), ('с допуском', ['rzA', 'rzD'])):
    g = defaultdict(list)
    for f in files:
        for r in rd(W/f/'stdout.csv'):
            g[r['kind'], r['test'], float(r['value'])].append(r)
    for (k, t, v), x in sorted(g.items()):
        if tag == 'сохранённые':
            rows.append([tag, k, t, v, len(x), round(st.mean(float(r['fixed_threshold']) for r in x), 4), round(st.mean(float(r['recalibrated']) for r in x), 4), round(st.median(float(r['gap_ppm']) for r in x)/2, 2), sum(float(r['gap_ppm']) > 0 for r in x)])
        else:
            rows.append([tag, k, t, v, len(x), round(st.mean(float(r['perfect_share']) for r in x), 4), '', round(st.median(float(r['margin_ppm']) for r in x), 1), sum(float(r['margin_ppm']) > 0 for r in x)])
wr('09_устойчивость.csv', ['модели', 'метод', 'воздействие', 'значение', 'моделей', 'доля без ошибок, порог прежний', 'доля разделимых, порог заново', 'медиана двустороннего запаса, млн-1', 'моделей с положительным запасом'], rows)

# 6. Осуществимость
rows = []
for f, span in (('feaA', None), ('feaAlong', None)):
    for r in rd(W/f/'stdout.csv'):
        rows.append(['два интервала', {'stem': 'A', 'point': 'точечный'}.get(r['variant'], 'A '+r['variant']), int(r['span'])/20, r['t2'], r['t3'], int(r['accept'])/20, int(r['reject'])/20, r['check_margin_ppm'] if f == 'feaA' else r['margin_ppm'], r['threshold'], f"{r['o1']} {r['o2']} {r['o3']}"])
for f, task, name in (('f2D', 'два интервала', 'D'), ('f3A', 'три интервала', 'A'), ('f3P', 'три интервала', 'точечный'), ('fea3D2', 'три интервала', 'D'), ('fea3Dh2', 'три интервала', 'D, ёмкость ×0,5')):
    for r in rd(W/f/'stdout.csv'):
        rows.append([task, name, 25.0, r['t2'], r['t3'], int(r['accept'])/20, int(r['reject'])/20, r['check_margin_ppm'], r['threshold'], ' '.join(r[k] for k in ('p1', 'p2', 'p3', 'g1', 'g2', 'g3', 'g4'))])
exactly = {(r['kind'], *r['task'][1:].split('-')): r['margin_ppm'] for r in rd(W/'zfull/stdout.csv')}  # полный перебор вместо 20 000 пачек
for r in rows:
    if r[0] == 'два интервала' and r[1] == 'D' and (r[5], r[6]) == (.5, 1.5): r[7] = exactly['D', r[3], r[4]]
wr('10_осуществимость.csv', ['постановка', 'модель', 'длительность, мс', 't2', 't3', 'приём, мс', 'отказ, мс', 'двусторонний запас, млн-1', 'порог', 'параметры'], rows)
g = defaultdict(list)
for r in rows: g[tuple(r[:3]+r[5:7])].append(float(r[7]))
wr('11_осуществимость_сводка.csv', ['постановка', 'модель', 'длительность, мс', 'приём, мс', 'отказ, мс', 'задач', 'наименьший, %', 'медиана, %', 'наибольший, %', 'запас > 0', 'запас >= 0,5 %', 'запас >= 1 %'],
   [[*k, len(x), round(min(x)/1e4, 3), round(st.median(x)/1e4, 3), round(max(x)/1e4, 3), sum(a > 0 for a in x), sum(a >= 5e3 for a in x), sum(a >= 1e4 for a in x)] for k, x in sorted(g.items())])

# 7. Поток
rows = []
for tag, f, acc in (('сохранённые', 'stream1', '0,05 / 1,5'), ('с допуском', 'stream2', '0,5 / 1,5')):
    g = defaultdict(list)
    for r in rd(W/f/'stdout.csv'): g[r['kind'], float(r['rate_hz'])].append(r)
    for (k, h), x in sorted(g.items()):
        s = lambda c: sum(int(r[c]) for r in x); rows.append([tag, k, acc, h, round(st.mean(float(r['input_hz']) for r in x), 1), len(x), s('embedded'), round(s('detected')/s('embedded'), 4), round(s('false')/len(x)/20, 4), round(s('ambiguous')/len(x)/20, 4)])
wr('12_поток.csv', ['модели', 'метод', 'приём / отказ, мс', 'фон, 1/с', 'импульсов на входе, 1/с', 'моделей', 'целевых пачек', 'доля обнаруженных', 'ложных, 1/с', 'в промежуточной зоне, 1/с'], rows)

# 8. Ранние серии
span = lambda r: int(re.search(r'span(\d+)', r)[1]); kind = lambda r: 'Branch' if 'branch' in r else 'Classic'
rows = []
for e in json.load(open(W/'dtl2_train.json')):
    s = e.get('scientific-result') or {}
    rows.append([e['run'], kind(e['run']), span(e['run']), s.get('frequency_hz'), s.get('native_training_outcome'), s.get('native_stop_reason'), s.get('native_training_windows'), s.get('study_converged'), s.get('actual_graph_equals_declared_initial')])
wr('13_DTL2_обучение.csv', ['запуск', 'модель', 'мс', 'Гц', 'исход', 'причина остановки', 'окон', 'сходимость', 'граф не изменился'], rows)
rows = []
for e in json.load(open(W/'dtl2_cal.json')):
    x = (e.get('threshold-proposal') or {}).get('rows') or []; T = [r for r in x if r['label'] == 'target'][0]; F = [r['whole_maximum'] for r in x if r['label'] == 'foil']; hi = T.get('post_last_maximum', T['whole_maximum'])
    rows.append([e['run'], kind(e['run']), span(e['run']), e['scientific-result'].get('threshold_proposal_status'), hi, T.get('early_maximum'), max(F), sum(f >= hi for f in F), len(F), round((hi-max(F+[T.get('early_maximum', 0)]))/hi, 5)])
wr('14_DTL2_калибровка.csv', ['запуск', 'модель', 'мс', 'исход', 'цель после последнего импульса', 'цель до него', 'сильнейшая помеха', 'помех не ниже цели', 'помех', 'относительный зазор'], rows)
rows = []
for s in (25, 200, 480):
    x = json.load(open(W/f'p8_{s}.json')); q = sorted((r['peak'] for r in x if r['name'] != 'IndependentTest_0'), reverse=True); t = next(r for r in x if r['name'] == 'IndependentTest_0')
    rows.append([s, len(x), int(bool(t['out'])), sum(bool(r['out']) for r in x if r is not t), t['peak'], q[0], round((t['peak']-q[0])/(t['peak']+q[0])*100, 3), sum(any(n != 4 for n in r['term']) for r in x)])
wr('15_P8_пересчёт.csv', ['мс', 'предъявлений', 'ответ на цель', 'ложных ответов', 'максимум на цели', 'сильнейшая помеха', 'двусторонний запас, %', 'предъявлений с числом фронтов не 4'], rows)
P6 = Path('E:/OneDrive/Science/AI/AIMI/Doktorat-AxoneTimeLearner/2026-12-12-P6-summary788/Tables/conditions.csv'); g = defaultdict(lambda: [0]*4)
for r in csv.DictReader(open(P6, encoding='utf-8-sig')):
    a = g[r['family'], int(r['span_ms']), r['rule']]; a[0] += 1
    if r['accepted'] == 'True':
        n = lambda k: int(r[k] or 0); a[1] += 1; a[2] += n('test_FP') > 0 or n('history_FP') > 0; a[3] += n('test_TP') == 1 and not (n('test_FP') or n('history_FP') or n('test_FN') or n('history_FN'))
wr('16_P6_пересчёт.csv', ['серия', 'мс', 'правило', 'состояний', 'принято', 'с ложными ответами', 'без ошибок'], [[*k, *a] for k, a in sorted(g.items())])

# 9. Ход серий
import datetime
rows = []
for f in list(DATA.glob('*/experiment.json'))+list(DATA.glob('*/*/experiment.json')):
    d = json.load(open(f, encoding='utf-8-sig'))
    if d.get('start'): rows.append([d['start'], str(f.parent.relative_to(DATA)).replace('\\', '/'), d['binary'][:12], d['design'][:12], ' '.join(d['methods'])])
rows.sort(); z = datetime.timezone(datetime.timedelta(hours=3))
wr('17_ход_серий.csv', ['начало, мск', 'серия', 'программа', 'задача', 'режимы'], [[datetime.datetime.fromtimestamp(r[0], z).strftime('%d.%m.%Y %H:%M'), *r[1:]] for r in rows])
