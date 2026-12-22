"""Рисунки аудита по таблицам: build_figures.py <tables> <figures>."""
from collections import defaultdict
from pathlib import Path
import csv, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

T, F = map(Path, sys.argv[1:3]); F.mkdir(parents=True, exist_ok=True)
A, D, P, INK, SOFT, GRID = '#257de0', '#f47230', '#00b894', '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': SOFT, 'text.color': INK, 'xtick.color': SOFT, 'ytick.color': SOFT,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.axisbelow': True, 'figure.dpi': 160, 'savefig.bbox': 'tight', 'legend.frameon': False})
rd = lambda n: list(csv.DictReader(open(next(T.glob(n+'*')), encoding='utf-8-sig'), delimiter=';'))
num = lambda x: float(x)


def save(f, n):
    f.savefig(F/n); plt.close(f); print(n)


# 1. Запас: прежняя задача и задача с допуском
m = rd('01_'); z = rd('10_'); fig, ax = plt.subplots(figsize=(7.4, 3.7)); rng = np.random.default_rng(1)
sel = lambda model, a, r: [num(q['двусторонний запас, млн-1']) for q in z if q['постановка'] == 'два интервала' and q['модель'] == model and q['длительность, мс'] == '25.0' and num(q['приём, мс']) == a and num(q['отказ, мс']) == r]
groups = [('D, прежняя\nзадача', [num(q['запас на цели, млн-1']) for q in m if q['метод'] == 'D' and q['серия'] not in ('C6', 'C7')], D), ('A, прежняя\nзадача', [num(q['запас на цели, млн-1']) for q in m if q['метод'] == 'A' and q['серия'] not in ('C6', 'C7')], A),
          ('D, допуск\n0,5 / 1,5 мс', [x for x in sel('D', .5, 1.5) if x > 0], D), ('A, допуск\n0,5 / 1,5 мс', sel('A', .5, 1.5), A)]
for i, (n, x, c) in enumerate(groups):
    ax.scatter(i+rng.uniform(-.17, .17, len(x)), np.array(x)/1e4, s=26, color=c, edgecolor='white', linewidth=.6, zorder=3); k = np.median(x)/1e4
    ax.plot([i-.28, i+.28], [k, k], color=INK, lw=2, zorder=4); ax.annotate(f'{k:.4f} %'.replace('.', ',') if k < .1 else f'{k:.1f} %'.replace('.', ','), (i+.3, k), va='center', fontsize=9)
ax.add_patch(plt.Rectangle((-.35, 15e-4), .7, 28e-4, color='#e9e9e9', lw=0, zorder=1)); ax.annotate('оценка предела\nдля сдвига 50 мкс', (0, 72e-4), ha='center', fontsize=8, color=SOFT)
ax.plot([.65, 1.35], [305e-4]*2, color=SOFT, lw=1.2, ls=(0, (4, 3))); ax.annotate('оценка предела\nдля сдвига 50 мкс', (1, 4e-2), ha='center', fontsize=8, color=SOFT)
ax.set_yscale('log'); ax.set_xticks(range(4), [g[0] for g in groups]); ax.set_xlim(-.5, 3.75); ax.set_ylabel('Двусторонний запас, % порога'); ax.grid(axis='x', visible=False)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ','))); save(fig, '1-запас.png')

# 2. Где находятся ложные ответы
f = rd('07_'); fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.6))
q = [r for r in f if r['task'] == 'C29' and r['methods'] == 'D-RC']; ax[0].fill([3, 3, 22], [5, 24, 24], color='#f4f4f4', zorder=0)
ax[0].scatter([(int(r['t2'])-20)/20 for r in q], [(int(r['t3'])-20)/20 for r in q], s=5, color=D, zorder=3); ax[0].scatter([(88-20)/20], [(281-20)/20], marker='*', s=130, color=INK, zorder=4)
ax[0].annotate('цель', (3.4, 13.05), xytext=(4.6, 15.4), fontsize=9, arrowprops=dict(arrowstyle='-', color=SOFT)); ax[0].annotate('741 ложный ответ', (12.6, 13.8), xytext=(9.2, 9.4), fontsize=9)
ax[0].set_title('C29, D-RC: далеко от цели', fontsize=10, loc='left'); ax[0].set_xlabel('Второй импульс, мс от первого'); ax[0].set_ylabel('Третий импульс, мс от первого'); ax[0].set_xlim(0, 25); ax[0].set_ylim(0, 25)
q = [r for r in f if r['task'] == 'C35' and r['methods'].startswith('A')]; ax[1].scatter([int(r['dt2'])*.05 for r in q], [int(r['dt3'])*.05 for r in q], s=60, color=A, zorder=3); ax[1].scatter([0], [0], marker='*', s=130, color=INK, zorder=4)
for a, b in ((-1, 0), (0, 1), (1, 0), (0, -1), (-1, -1), (1, 1)): ax[1].scatter([a*.05], [b*.05], s=34, facecolor='white', edgecolor=SOFT, zorder=3)
ax[1].annotate('цель', (0, 0), xytext=(-.17, -.13), fontsize=9, arrowprops=dict(arrowstyle='-', color=SOFT)); ax[1].annotate('5 ложных ответов', (.12, .3), xytext=(-.17, .33), fontsize=9); ax[1].annotate('○ учебные соседи', (.1, -.12), fontsize=9, color=SOFT)
ax[1].set_title('C35, A-full: рядом с целью', fontsize=10, loc='left'); ax[1].set_xlabel('Сдвиг второго импульса, мс'); ax[1].set_ylabel('Сдвиг третьего импульса, мс'); ax[1].set_xlim(-.2, .3); ax[1].set_ylim(-.2, .4)
for x in ax[1].xaxis, ax[1].yaxis: x.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:.1f}'.replace('.', ',')))
fig.tight_layout(w_pad=2.5); save(fig, '2-ложные-ответы.png')

# 3. Вероятность пропуска ошибки
q = [(int(r['ложных ответов']), num(r['вероятность пропуска проверкой на 32 помехах']), r['метод']) for r in m if r['вероятность пропуска проверкой на 32 помехах']]
fig, ax = plt.subplots(figsize=(6.6, 3.3))
for k, c in (('D', D), ('A', A)): ax.scatter([a for a, b, g in q if g == k], [b*100 for a, b, g in q if g == k], s=44, color=c, edgecolor='white', linewidth=.8, label=k, zorder=3, alpha=.9)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}')); ax.set_xlabel('Ложных ответов среди 72 770 пачек'); ax.set_ylabel('Проверка на 32 помехах\nих не заметит, %'); ax.legend(title='Метод', loc='center left'); save(fig, '3-пропуск-ошибок.png')

# 4. 18 задач
q = rd('02_'); ms = ['D-S', 'D-RC', 'D-full', 'A-S', 'A-RC', 'A-full']; ts = list(dict.fromkeys(r['задача'] for r in q)); g = {(r['задача'], r['метод']): r for r in q}
fig, ax = plt.subplots(figsize=(7.4, 2.7)); ax.grid(False); GOOD, BAD = '#0ca30c', '#d03b3b'
for i, t in enumerate(ts):
    for j, k in enumerate(ms):
        r = g[t, k]; ok = r['обучение'] == 'допущена'
        if not ok: ax.text(i, j, '–', ha='center', va='center', color='#9a9a9a', fontsize=12); continue
        clean = r['ложных из 72770'] == '0'; was = r['ложных из 32'] != '0'
        ax.add_patch(plt.Rectangle((i-.43, j-.4), .86, .8, color=GOOD if clean else BAD, lw=0)); ax.text(i, j, '✓' if clean else ('✗✗' if was else '✗'), ha='center', va='center', color='white', fontsize=10, fontweight='bold')
ax.set_xlim(-.5, len(ts)-.5); ax.set_ylim(len(ms)-.5, -.5); ax.set_xticks(range(len(ts)), [t.replace('S25-N', 'S25') for t in ts], fontsize=8); ax.set_yticks(range(len(ms)), ms); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
ax.text(-.5, len(ms)+.95, '✓ верно на всех 72 771 пачке     ✗ ложный ответ найден только перебором\n✗✗ ложный ответ был известен     – обучение не завершено', fontsize=7.6, color=SOFT); save(fig, '4-восемнадцать-задач.png')

# 5. Осуществимость
s = rd('11_'); fig, ax = plt.subplots(1, 2, figsize=(7.6, 3.5), sharey=True)
for x, title, pairs in ((ax[0], 'Свободны два интервала', [(.25, 1.), (.25, 1.5), (.5, 1.5), (.5, 2.), (.5, 3.)]), (ax[1], 'Свободны три интервала', [(.25, 1.), (.25, 1.5), (.25, 2.), (.5, 2.), (.5, 3.)])):
    n = 'два интервала' if x is ax[0] else 'три интервала'
    for o, (k, c, l) in zip((-.22, 0, .22), (('D', D, 'D'), ('A', A, 'A'), ('точечный', P, 'точечный нейрон с задержками'))):
        for i, (a, r) in enumerate(pairs):
            h = [q for q in s if q['постановка'] == n and q['модель'] == k and q['длительность, мс'] == '25.0' and num(q['приём, мс']) == a and num(q['отказ, мс']) == r]
            if h: h = h[0]; x.plot([i+o]*2, [num(h['наименьший, %']), num(h['наибольший, %'])], color=c, lw=2, solid_capstyle='round'); x.scatter([i+o], [num(h['медиана, %'])], s=42, color=c, edgecolor='white', linewidth=1, zorder=3, label=l if i == 1 else None)
    x.axhline(0, color=SOFT, lw=1); x.axhline(1, color=INK, lw=1, ls=(0, (4, 3))); x.set_xticks(range(len(pairs)), [f'{a:g} / {r:g}'.replace('.', ',') for a, r in pairs], fontsize=8.5); x.set_title(title, fontsize=10, loc='left'); x.set_xlabel('Приём / отказ, мс'); x.grid(axis='x', visible=False)
ax[0].set_ylabel('Двусторонний запас, %'); ax[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ',').replace('-', '−'))); ax[0].annotate('требование 1 %', (4.45, 1), xytext=(4.45, 1.2), ha='right', fontsize=8); fig.tight_layout(rect=(0, .07, 1, 1)); fig.legend(*ax[0].get_legend_handles_labels(), loc='lower center', ncol=3, fontsize=9, handletextpad=.3); save(fig, '5-осуществимость.png')

# 6. Устойчивость к разбросу
r = rd('09_'); fig, ax = plt.subplots(figsize=(6.6, 3.4))
for tag, ls, vals in (('сохранённые', (0, (4, 3)), (1e-6, 1e-5, 1e-4, 1e-3, 1e-2)), ('с допуском', '-', (1e-3, 3e-3, 1e-2, 3e-2))):
    for k, c in (('A', A), ('D', D)):
        y = [100*num(next(q for q in r if q['модели'] == tag and q['метод'] == k and q['воздействие'] == 'spread' and num(q['значение']) == v)['доля без ошибок, порог прежний']) for v in vals]
        ax.plot([v*100 for v in vals], y, color=c, lw=2, ls=ls, marker='o', ms=6, mec='white')
        ax.annotate(f"{k}, {'прежняя задача' if tag[0] == 'с' and tag != 'с допуском' else 'с допуском'}", (vals[-1]*100, y[-1]) if tag == 'с допуском' else (vals[2]*100, y[2]) if k == 'A' else (1.2e-4, 22), xytext=(7, -3) if tag == 'с допуском' else (8, 4) if k == 'A' else (0, 0), textcoords='offset points', fontsize=8.5)
ax.set_xscale('log'); ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}'.replace('.', ','))); ax.set_xlim(7e-5, 30); ax.set_xlabel('Разброс параметров, %'); ax.set_ylabel('Нейронов без ошибок, %'); save(fig, '6-устойчивость.png')
