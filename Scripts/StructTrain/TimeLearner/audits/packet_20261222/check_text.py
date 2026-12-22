"""Сверить ключевые числа документов с таблицами: check_text.py <каталог аудита>. Код 1 при расхождении."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, re, statistics as st, sys

R = Path(sys.argv[1]); T = R/'tables'; bad = []
rd = lambda n: list(csv.DictReader(open(next(T.glob(n+'*')), encoding='utf-8-sig'), delimiter=';'))
text = {p.name[0]: ' '.join(re.sub(r'\*\*|`', '', p.read_text('utf-8')).split()) for p in R.glob('*.md')}
ru = lambda x, n: f'{x:.{n}f}'.replace('.', ',').replace('-', '−')


def need(doc, *phrases):
    for q in phrases:
        ok = q in text[doc]; print('ok ' if ok else 'НЕТ', doc, q); bad.append(q) if not ok else None


m, z = rd('01_'), rd('03_'); num = float
false = [r for r in m if int(r['ложных ответов'])]
need('R', f"у {len(false)} из {len(m)} моделей", f"У {sum(num(r['вероятность пропуска проверкой на 32 помехах']) >= .8 for r in false)} из {len(false)} ошибочных")
assert all(r['подтверждено NeuroModeler'] == r['предъявлено NeuroModeler'] != '' for r in false), 'неподтверждённые ложные ответы'
for r in z[:6]:
    need('4', f"| {r['метод']} | {r['допущено']} | {r['верно в отчёте']} | {r['верно при полном переборе']} | {round(num(r['нижняя граница 95%'])*100+.01)}–{round(num(r['верхняя граница 95%'])*100+.01)} %")
for r in rd('04_')[:4]:
    need('4', f"| {r['первый']} и {r['второй']} | {r['только первый']} | {r['только второй']} |")
for k in 'AD':
    q = [r for r in m if r['метод'] == k]; w = [r for r in q if int(r['ложных ответов'])]
    print(k, len(q), 'с ложными', len(w), 'наибольшее число', max(int(r['ложных ответов']) for r in w), 'превышение, %', round(max(num(r['превышение порога ложным ответом, млн-1']) for r in w)/1e4, 2))
n5, n6 = rd('05_'), rd('06_'); assert all(r['predicted_fire'] == r['native_fire'] for r in n5+n6), 'расхождение с NeuroModeler'
need('R', f'На {len(n5)+len(n6)} новых предъявлениях'); need('2', f'{len(n5)} предъявлений {len({(r["series"], r["methods"]) for r in n5})} моделей')
need('4', f"предъявлено {len({(r['series'], r['methods'], r['t2'], r['t3']) for r in n5 if r['role'] == 'помеха' and r['native_fire'] == '1'})} разных ложных пачек")
o = {(r['модели'], r['метод'], r['воздействие'], num(r['значение'])): r for r in rd('08_')}; g = lambda k, t, v: o['сохранённые', k, t, v]['ответили']
need('1', f"{g('D','omitted',1)} из 63 | {g('A','omitted',1)} из 43", f"{g('D','first_shift',.5)} из 63 | {g('A','first_shift',.5)} из 43", f"{g('D','last_shift',-.5)} из 63 | {g('A','last_shift',-.5)} из 43", f"{g('D','tempo',-3.)} из 63 | {g('A','tempo',-3.)} из 43")
b = {(r['модели'], r['метод'], r['воздействие'], num(r['значение'])): r for r in rd('09_')}; pc = lambda *k: round(100*num(b[k]['доля без ошибок, порог прежний']))
need('4', f"| Разброс 0,1 % | {pc('сохранённые','A','spread',1e-3)} % | {pc('сохранённые','D','spread',1e-3)} % | {pc('с допуском','A','spread',1e-3)} % | {pc('с допуском','D','spread',1e-3)} %",
     f"| Разброс 1 % | {pc('сохранённые','A','spread',1e-2)} % | {pc('сохранённые','D','spread',1e-2)} % | {pc('с допуском','A','spread',1e-2)} % | {pc('с допуском','D','spread',1e-2)} %",
     f"| Разброс 3 % | — | — | {pc('с допуском','A','spread',3e-2)} % | {pc('с допуском','D','spread',3e-2)} %")
s = lambda k, t, v: b['сохранённые', k, t, v]['моделей с положительным запасом']
need('2', f"| 40 кГц, прежние физические параметры | {s('A','step',40.)} из 43 | {s('D','step',40.)} из 63 |", f"| 40 кГц, прежние задержки сечения и обратной связи | {s('A','step_compensated',40.)} из 43 | {s('D','step_compensated',40.)} из 63 |", f"| 80 кГц, прежние физические параметры | {s('A','step',80.)} из 43 | {s('D','step',80.)} из 63 |")
for r in rd('12_'):
    if r['модели'] == 'с допуском' and num(r['фон, 1/с']) in (20, 50):
        need('4', f"| {r['метод']}, с допуском | {int(num(r['фон, 1/с']))} | {round(100*num(r['доля обнаруженных']))} % | {ru(num(r['ложных, 1/с']), 3 if num(r['ложных, 1/с']) < .1 else 2)} |")
for r in rd('11_'):
    if r['модель'] in ('A', 'D', 'точечный') and r['длительность, мс'] == '25.0' and (r['постановка'], r['приём, мс'], r['отказ, мс']) in {('два интервала', '0.5', '1.5'), ('три интервала', '0.25', '1.5'), ('три интервала', '0.25', '2.0'), ('два интервала', '0.5', '3.0')}:
        need('6', f"{ru(num(r['наименьший, %']), 1)} / {ru(num(r['медиана, %']), 1)} / {ru(num(r['наибольший, %']), 1)}")
d = rd('13_'); c = rd('14_'); need('2', f"{sum(r['граф не изменился'] == 'True' for r in d)} из {len(d)} запусков"); need('2', f"0 порогов из {len(c)} калибровок")
for r in rd('15_'): print('P8', r['мс'], 'ложных', r['ложных ответов'], 'запас', r['двусторонний запас, %'])
for f in R.glob('*.md'):
    for q in re.findall(r'\]\(([^)#]+)\)', f.read_text('utf-8')):
        if not (R/q).exists(): bad.append(q); print('НЕТ ССЫЛКИ', f.name, q)
    if re.search(r'%[A-Z0-9]+%', f.read_text('utf-8')): bad.append(f.name); print('НЕЗАПОЛНЕНО', f.name)
print('расхождений:', len(bad)); sys.exit(bool(bad))
