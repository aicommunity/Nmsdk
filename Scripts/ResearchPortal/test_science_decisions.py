"""Independent decision checks against local sources, with no simulation or network."""
from copy import deepcopy
from pathlib import Path
import re
import unittest

import science_archive as archive
from test_science_catalog import digest, encode, read, require

ROOT = Path(__file__).resolve().parents[2]
DECISIONS = ROOT / 'App/ResearchPortal/web/ScienceDecisions.json'
# Only the edited question data, independent of packaging, whitespace and ordering of JSON keys.
REVIEW = '1510a0264014972e04ae75f51aabf964be67ff91c9e8e765d945a3c5bc32cd96'
CONDITIONS = {'15.01', '23.01', '30.05', '31.01', '31.02'}
INPUT = 'PGenerator.Output'


def visible_inputs(root, book):
    # Reopen the signals, projects and reports before using their verified presentation.
    archive.audit(root, book)
    e = book['evidence']
    raw = root / archive.NEURONS / 'Reference-Neuron/Signals'
    inputs = [archive.original_signals(raw / (k + '.npz'), e[k]['rows'])[INPUT]
              for k in ('N05Edges', 'N05Profile', 'N05Return')]
    require(inputs[0] != inputs[1] == inputs[2], '03.01 • поотсчётное сравнение входов')


def number(x, places=0):
    return f'{x:.{places}f}'.replace('.', ',')


def conclusions(cards, e):
    """Derive a distinctive fragment of each correct answer without seeing the options or key."""
    result = {}

    def add(key, fragment, condition=True, *visible):
        require(condition and all(t in cards[key]['conditions'] for t in visible),
                f'{key} • условия вывода')
        result[key] = fragment

    def front(name, signal=INPUT):
        return e[name]['fronts'][signal]

    def ticks(name, signal=INPUT):
        return front(name, signal)['firstThreeTicks']

    def interval(name, signal=INPUT):
        a, b = ticks(name, signal)[:2]
        return (b - a) * e[name]['stepUs'] / 1000

    signal = 'NSmall1.LTZone.Output'
    dt = ticks('N01Nonlinear', signal)[0] - ticks('N01Branch', signal)[0]
    add('02.01', f'{number(dt * e["N01Branch"]["stepUs"]/1000, 2)} мс позже',
        dt > 0 and e['N01Branch']['stepUs'] == e['N01Nonlinear']['stepUs'])
    hz = 1000 / interval('N02Rate')
    add('02.02', f'{number(hz)} Гц.', hz == 20 and front('N02Rate')['count'] == 10)
    add('03.01', 'N05Profile и N05Return вход совпадает, но различается и передача',
        True, 'все отсчёты входа равны', 'Различается и реализация передачи')
    add('03.02', number(interval('N05Edges') - interval('N05Edges', 'Motor.Signal'), 2) + ' мс')
    a, b = (e[k] for k in ('N02Electric', 'N02Inputs'))
    shift = (1e6 / a['nominalHz'] - a['stepUs']) * ticks('N02Electric')[0] / 1000
    add('05.01', 'раньше на ' + number(shift, 1) + ' мс',
        shift > 0 and a['stepUs'] == b['stepUs'] and ticks('N02Electric') == ticks('N02Inputs'))
    size = e['N02Size']
    add('05.02', 'изменён коэффициент перезаряда', size['feedback']['L1'] != size['feedback']['L4'],
        'коэффициент перезаряда')
    distance = ticks('N02Tree', 'Pulse650.Output')[0] - ticks('N02Tree', 'Pulse500.Output')[0]
    add('05.03', number(distance * e['N02Tree']['stepUs']/1000) + ' мс.')
    add('05.04', 'Нужны разные частоты', hz == 20, 'одной пачкой', '50 мс')
    signs = {k for k, (low, high) in e['N02Pace']['range'].items() if low < 0 < high}
    add('05.05', 'Оба ряда GeneratorTrace', signs == {'P4.GeneratorTrace', 'P14.GeneratorTrace'})
    onset = ticks('N02Multi', 'Second.Output')[0]
    tail = e['N02Multi']['lastFiveTicks']
    add('05.06', 'Четыре.', tail[0] < onset and sum(t > onset for t in tail) == 4)
    counts = [e['N02' + k]['counts32000'][k + 'B.Signal'] for k in ('Six', 'Long')]
    add('05.07', f'уменьшатся на один, до {counts[0]} и {counts[1]}',
        all(front('N02' + k, k + 'B.Signal')['count'] == n + 1 for k, n in zip(('Six', 'Long'), counts)))
    single = e['SingleComparison']
    add('08.01', number(single['maximum'] - single['beforePulses'][0], 5))
    add('08.02', f'около {number(12/(14.34-13.92), 1)} Гц, в записях {number(1000/interval("N05Profile"))} Гц',
        interval('N05Profile') == interval('N05Return'), '13,92 до 14,34', '12 интервалов')
    add('08.03', str(front('N05Edges', 'Motor.Signal')['count'] - front('N05Edges')['count']) + '.')
    start = ticks('N02Size')[0]
    pulse = [k + '.Signal' for k in ('L1', 'L4')]
    observed = [sum(start <= t < start + 200000 / size['stepUs'] for t in size['eventTicks'][s]) for s in pulse]
    add('08.04', f'{observed[0]*5} и {observed[1]*5} Гц', True, '200 мс')
    add('15.01', 'D и S одной и той же ветви до и после обучения', True, 'одной ветви', 'сегментов D', 'синапсов S')
    add('15.02', 'Заданную и фактическую координаты',
        [front('N05Return', k + '.Signal')['count'] for k in ('Motor', 'Renshaw')] == [7, 42])
    add('23.01', 'высоты каждого пика', True, 'близкие моменты времени', 'различаются по высоте')
    cold = e['cold22']
    current, order, old = (cold['22-' + k] for k in ('current', 'order', 'historical'))
    add('23.02', f'на одну итерацию и {current["ticks"]-order["ticks"]} такта больше',
        current['iterations'] - order['iterations'] == 1)
    equal, mixed = e['Equal'], e['Mixed']
    add('23.03', number(equal['A']['modelSeconds'] - equal['C']['modelSeconds'], 3) + ' с.')
    add('23.04', 'увеличилось на ' + number(mixed['C']['modelSeconds'] - mixed['A']['modelSeconds'], 3) + ' с.')
    p = e['presetIII']
    add('23.05', f'без разряда прошли {p["B"]["patterns"]} проверок. В C для {p["C"]["unfinished"]} паттернов',
        p['B']['spikes'] == 0 and p['C']['patterns'] == p['C']['spikes'] == 2)
    add('23.06', str(sum(v['total'] - v['tail'] for v in e['fixed22'].values())) + '.')
    events = e['Fig5']['events']
    add('28.01', number(events['IaF'][0]['timeMs'] - events['CSNM'][0]['timeMs'], 3) + ' мс')
    add('28.02', 'NIaF.LTZone.Output вместо одного фронта стало два',
        [front(k, 'NIaF.LTZone.Output')['count'] for k in ('IaFComparison', 'IaFMidpoint')] == [1, 2])
    s = e['Fig6_S1']['points']
    add('28.03', number(s[0]['archive'] - s[3]['archive'], 5))
    add('28.04', 'совпали максимумы', single['maximum'] == s[0]['archive'] and single['mode'] == 1)
    x = [r['archive'] for k in ('Fig7_K1', 'Fig7_K6') for r in e[k]['points']]
    add('28.05', f'с {number(x[1]-x[0],5)} до {number(x[9]-x[8],5)}')
    last = e['Fig8_S2']['points'][-1]
    add('28.06', number(last['archive'], 5) + ' мс', last['case'] == 'S2D3')
    ref = e['CSNMMethods']
    onset = ticks('CSNMMethods')[0]
    first = next(event for event in ref['events']['Reference'] if event['tick'] >= onset)
    add('28.07', number(first['timeMs'] - onset * ref['stepUs']/1000, 5) + ' мс')
    low, high = e['gain107']
    ref = high['on'] - high['off']
    bio = high['bioOn'] - high['bioOff']
    add('28.08', f'На {ref}, {bio} и {ref}.', (low['gain'], high['gain']) == (.3, 1)
        and low['on'] - low['off'] == low['bioOn'] - low['bioOff'] == 2, 'Gain = 1', '100 мс')

    multiple = [r['n'] - r['correct'] - r['wrong'] - r['silent'] for r in (e['MC01'], e['MC02'])]
    add('29.01', f'Выросло с {multiple[0]} до {multiple[1]}')
    spike = e['Spike']
    unique = spike['n'] - spike['silent'] - spike['multiple'] - spike['wrong']
    add('29.02', f'{unique} из {spike["n"]}, около {number(100*unique/spike["n"],1)} %')
    t0, t1 = (e['holdout']['Trainer-' + k] for k in ('fixed', 'calibrated'))
    add('29.03', f'выросла на {number(t1["ba"]-t0["ba"],5)}, а верных одиночных ответов стало на '
        f'{t0["correct"]-t1["correct"]} меньше', t0['n'] == t1['n'] == 29)
    iris, alternative = e['Iris2022'], e['IrisOrder']
    changes = iris['answers04to05']
    repaired = sum(prev != (51 <= i <= 100) and new == (51 <= i <= 100) for i, prev, new in changes)
    added = sum(prev == (51 <= i <= 100) and new != (51 <= i <= 100) for i, prev, new in changes)
    add('30.01', f'Исправлены {repaired} ошибки, появились {added} новые', True, '№ 51–100')
    final = [r for r in alternative['changes'] if r['stage'] == 14]
    missed = [[r['object'] for r in final if not r[key]] for key in ('Iris2022', 'IrisOrder')]
    add('30.02', f'Вместо № {missed[0][0]} пропущен № {missed[1][0]}',
        all(len(m) == 1 for m in missed) and all(51 <= r['object'] <= 100 for r in final))
    mean = e['IrisMean2022']['control']
    add('30.03', 'отдельному обучению на усреднённых задержках',
        mean['fp'] + mean['fn'] == iris['errors'][1] == 20, 'контроля задержки № 51 и 61 усредняют')
    history = e['mean']
    add('30.04', f'{history["corrected"]+history["newErrors"]} объекта.',
        history['archive'] - history['corrected'] + history['newErrors'] == history['reconstruction'])
    add('30.05', 'Нужно сопоставить ответы на тех же входах', True,
        'одинаковые длины дендритов', 'такт передачи', 'окно 1333 такта')
    add('30.06', f'На {current["iterations"]-equal["A"]["steps22"]}. Вклад одного сопротивления',
        True, '86 МОм', '1 ГОм')
    pair = e['pairs']
    choices = [(r['target'], r['additional'], r['managed']) for r in (pair['pair-2'], pair['pair-3'])]
    add('30.07', 'Одинаковы номера и порядок паттернов 51 → 61',
        choices == [('51', '61', 2), ('51', '61', 3)], '1 + 4', 'инкрементное обучение')
    start, end = [iris['selectivity'][k] for k in ('6', '8')]
    add('30.08', f'на {end["fp"]-start["fp"]} больше, а пропусков на {start["fn"]-end["fn"]} меньше',
        all(r['iris51'] == r['iris61'] == 1 for r in (start, end)))
    add('31.01', 'разброс моментов достижения пика', True, 'рисунке 5', 'синхронизации', 'рисунке 7', 'нормализации')
    add('31.02', number(100/4) + ' % для описанного случая', True, 'одного сигнала', '50 мс', '1/N', 'N = 4')
    add('31.03', '22-order длиннее на ' + number((order['ticks']-old['ticks']) / 2, 1) + ' мс',
        order['iterations'] == old['iterations'] == 33, '0,5 мс')
    add('34.01', 'Изменение числа синапсов при сохранении длины',
        pair['pair-2']['managed'] == 2, 'Ещё четыре предъявления меняют только число синапсов')
    add('34.02', f'Epoch = {6-1}. У Iris2022 восемь ошибок, у IrisOrder девять',
        [r['errors'][5] for r in (iris, alternative)] == [8, 9], 'от 0 до 13', 'от 1 до 14')
    capacity = e['N03Capacity']
    t0, t1, _ = ticks('N03Capacity')
    tlast = t0 + (front('N03Capacity')['count'] - 1) * (t1 - t0)
    add('41.01', f'Через {number(t0/capacity["nominalHz"],1)} и {number(tlast/capacity["nominalHz"],1)} с.',
        tlast == capacity['lastInputTick'])
    before = e['SlowComparison']['beforePulses']
    add('41.02', f'Через {number(interval("SlowComparison"))} мс уровень перед вторым импульсом '
        f'выше исходного примерно на {number(before[1]-before[0],5)}')
    return result


def verify(doc, cards, expected):
    require(set(doc) == {'schema', 'locale', 'items'} and type(doc['schema']) is int
            and doc['schema'] == 1 and doc['locale'] == 'ru', 'Схема')
    items = doc['items']
    require(len(items) == 49 and items.keys() == cards.keys() == expected.keys(), 'Охват заданий')
    require({k for k, r in items.items() if not r['basis']} == CONDITIONS, 'Основание без измерений')
    for key, row in items.items():
        require(set(row) == {'basis', 'question', 'answer', 'options'} and
                row['basis'] == cards[key]['evidence'], f'{key} • источник')
        options, correct = row['options'], row['answer']
        require(type(correct) is int and correct in range(3) and isinstance(options, list) and len(options) == 3
                and all(set(o) == {'text', 'feedback'} for o in options), f'{key} • варианты')
        require(row['question'].strip().endswith('?') and
                len({o['text'].strip().casefold() for o in options}) == 3 and
                len({o['feedback'].strip() for o in options}) == 3 and
                all(o['text'].strip() and len(o['feedback'].strip()) >= 30 for o in options),
                f'{key} • формулировки')
        require([i for i, o in enumerate(options) if expected[key] in o['text']] == [correct],
                f'{key} • выбор не следует из условий')
    require(digest(encode(doc).encode()) == REVIEW, 'Изменена проверенная редакция заданий')


class TestScienceDecisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        book = read(ROOT / archive.CATALOG)
        visible_inputs(ROOT, book)
        cls.cards, cls.facts = archive.records(book), book['evidence']
        cls.expected = conclusions(cls.cards, cls.facts)
        cls.doc = read(DECISIONS)

    def test_decisions(self):
        verify(self.doc, self.cards, self.expected)

    def test_research_terminology(self):
        for text in (encode(self.doc), encode(self.cards)):
            self.assertIsNone(re.search(r"\bопыт(?:а|у|ом|е|ы|ов|ам|ами|ах)?\b", text, re.I))

    def test_both_distractors(self):
        # The semantic check must fail before the editorial seal, even for conditions-only tasks.
        doc = deepcopy(self.doc)
        for key, row in doc['items'].items():
            answer = row['answer']
            for wrong in {0, 1, 2} - {answer}:
                with self.subTest(key=key, option=wrong), self.assertRaisesRegex(ValueError, key + ' • выбор'):
                    row['answer'] = wrong
                    verify(doc, self.cards, self.expected)
            row['answer'] = answer

    def test_damaged_items(self):
        for reason, damage in (
            ('Охват', lambda items: items.pop('31.02')),
            ('Основание', lambda items: items['30.05'].update(basis=['Iris2022'])),
            ('источник', lambda items: items['30.01'].update(basis=['IrisOrder'])),
            ('варианты', lambda items: items['02.01'].update(answer=True)),
            ('формулировки', lambda items: items['23.02']['options'][1].update(items['23.02']['options'][2])),
            ('формулировки', lambda items: items['31.01']['options'][0].update(feedback='Верно.')),
            ('редакция', lambda items: items['31.01']['options'][1].update(feedback=items['31.02']['options'][1]['feedback'])),
        ):
            doc = deepcopy(self.doc)
            damage(doc['items'])
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                verify(doc, self.cards, self.expected)

    def test_source_controls(self):
        facts = deepcopy(self.facts)
        facts['gain107'][1]['bioOn'] = facts['gain107'][1]['on']
        with self.assertRaisesRegex(ValueError, '28.08 • выбор'):
            verify(self.doc, self.cards, conclusions(self.cards, facts))
        facts = deepcopy(self.facts)
        facts['Fig8_S2']['points'][-1]['archive'] = facts['Fig8_S2']['points'][-1]['graph']
        with self.assertRaisesRegex(ValueError, '28.06 • выбор'):
            verify(self.doc, self.cards, conclusions(self.cards, facts))
        cards = deepcopy(self.cards)
        cards['31.02']['conditions'] = cards['31.02']['conditions'].replace('N = 4', 'N = 8')
        with self.assertRaisesRegex(ValueError, '31.02 • условия'):
            conclusions(cards, self.facts)


if __name__ == '__main__':
    unittest.main()
