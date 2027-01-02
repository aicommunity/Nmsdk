"""Проверка локальных оснований научного каталога. Не запускает моделирование."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
REVIEW = '91e2d0c729850edcb5b88610a3ccd6a131cfaab5cb05fcf64a43dca90dc651c8'
MEASUREMENTS = 'e1ef873ce1239f2815e89c3ad2fe6c7f1b25699fcb01ea04a1475722f2193bb0'
ROOT = HERE.parents[1]
CATALOG = ROOT / 'App/ResearchPortal/web/ScienceCatalog.json'
LESSONS = {'28.01': '#fig5', '30.01': '#iris2022'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    out = dict(pairs)
    require(len(pairs) == len(out), 'Повтор ключа JSON')
    return out


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def catalogs(root):
    sys.path.insert(0, str(root / 'Scripts/ResearchPortal'))
    try:
        import inventory
    finally:
        sys.path.pop(0)
    data = {}
    files = ['Docs/ResearchPortal/Bibliography.json', 'App/ResearchPortal/data/Iris2022.json']
    for section, (name, base, _) in inventory.CATALOGS.items():
        name = 'Bin/' + name
        d = read(root / name)
        files.append(name)
        for key, group, id_key in [('topic', 'articles', 'id'), ('variant', 'projects', 'name'),
                                   ('publication', 'publications', 'id')]:
            for item in d[group]:
                code = f'{section}:{key}:{item[id_key]}'
                require(code not in data, f'Неоднозначный код {code}')
                data[code] = item
    refs = {i['reference']: i for i in read(root / files[0])['records']}
    return data, refs, files, inventory


def scientific_checks(facts):
    """Проверяем численные выводы, для которых легко перепутать метрику или источник."""
    clock = [x for x in facts.values() if isinstance(x,dict) and x.get('nominalHz') == 32000]
    require(facts['gain107'] == [dict(gain=.3,off=1,on=3,bioOff=1,bioOn=3),
                                 dict(gain=1,off=4,on=11,bioOff=4,bioOn=10)],
            '28.08 • MATLAB и исходный метод PulseLib')
    require(len(clock) == 5 and all(x['stepUs'] == 31 and x['rows'] == 32259 for x in clock),
            'Сетка архивов с номинальной частотой 32 кГц')
    pulse = facts['Fig5']['fronts']
    require(pulse['PGenerator.Output']['firstThreeTicks'] == [800, 2400] and
            pulse['IaF.Output[1]']['firstThreeTicks'] == [820, 2420] and
            pulse['CSNM.Output[1]']['firstThreeTicks'] == [817, 2417], 'Рис. 5 • маркеры')
    for key in ('Fig6_S1','Fig6_S2','Fig6_S3','Fig6_S4','Fig8_S1','Fig8_S2'):
        points = facts[key]['points']
        require(len(points) == 4 and all((a['archive'] < b['archive']) == key.startswith('Fig8_')
                and a['archive'] != b['archive'] for a, b in zip(points, points[1:])), 'Порядок ' + key)
    syn = facts['Fig7_K1']['points'] + facts['Fig7_K6']['points']
    delta = [b['archive'] - a['archive'] for a, b in zip(syn, syn[1:])]
    require([p['case'] for p in syn] == ['Syn' + str(i) for i in range(1, 11)] and
            all(a > b > 0 for a, b in zip(delta, delta[1:])) and
            (round(delta[0], 5), round(delta[-1], 5)) == (.03849, .01078), 'Рис. 7 • приращения')
    final = facts['Fig8_S2']['points'][-1]
    require(final['case'] == 'S2D3' and [round(final[k], 5) for k in ('archive', 'graph', 'native')]
            == [23.89666, 24.03274, 22.75], 'Рис. 8 • три разных основания')
    iris, order = facts['Iris2022'], facts['IrisOrder']
    require(min(iris['errors']) == iris['errors'][5] == 8 and
            iris['errors'][3:5] == [12, 12] and iris['changed04to05'] == [54, 57, 73, 78, 94, 134] and
            iris['first61'] == 6 and iris['loss51'] == 9 and order['differentTotals'] == [2, 6, 11] and
            order['changedAnswers'] == 5 and sum(a != b for a, b in zip(iris['errors'],
            facts['epoch-51-61']['console'])) == 12, 'Iris • решения и суммы')
    require(facts['IrisMean2022']['control'] == dict(errors=20, fp=19, fn=1) and
            facts['mean']['reconstruction'] == 20, 'Iris • средний паттерн')

    def counts(a, b, key):
        return [facts[k]['fronts'][key]['count'] for k in (a,b)]

    require(counts('N01Branch','N01Nonlinear','NSmall1.LTZone.Output') == [9,8] and
            counts('N01Branch','N01Nonlinear','Small1.Signal') == [8,8], '02.01 • разные реализации')
    require(counts('IaFComparison','IaFMidpoint','NIaF.LTZone.Output') == [1,2] and
            counts('IaFComparison','IaFMidpoint','IaF.Signal') == [2,2], '28.02 • разные реализации')
    for name in ('SingleComparison', 'SlowComparison'):
        require(facts[name]['mode']==1 and facts[name]['maximum']>0, name+' • отключённая генерация')
    size = facts['N02Size']
    require(size['feedback']=={'L1':1.7,'L4':.9} and size['paperCount']=={'L1':7,'L4':3}, '05.02 • рисунок')
    require([len(size['eventTicks'][name]) for name in
             ('L1.Signal','NL1.LTZone.Output','L4.Signal','NL4.LTZone.Output')] == [8,7,4,4],
            '05.02 • архивные фронты')
    for key, ticks in size['eventTicks'].items():
        require(len(ticks)==size['fronts'][key]['count'] and ticks[:3]==size['fronts'][key]['firstThreeTicks']
                and ticks==sorted(set(ticks)) and min(ticks)>=4000 and max(ticks)<5600, '05.02 • события')
    require(facts['N02Six']['counts32000']['SixB.Signal']==54 and
            facts['N02Long']['counts32000']['LongB.Signal']==26, '05.07 • окно сравнения')
    require(facts['N02Multi']['lastFiveTicks']==[7979,8156,8351,8608,9080], '05.06 • момент стимула')
    require(facts['presetIII']['C']==dict(patterns=2,spikes=2,completed=[22,45],unfinished=11,
            limitSeconds=100), '23.05 • незавершённое обучение')
    require(all(x['total']==x['effective']+x['tail'] for x in facts['fixed22'].values()), '23.06 • шаги')
    require([x['tick'] for x in facts['CSNMMethods']['events']['Reference']]==[0,89,7710,7748,7792,7867]
            and facts['CSNMMethods']['fronts']['PGenerator.Output']['firstThreeTicks']==[7680],
            '28.07 • предшествующие события')
    require(facts['mean']['archiveVsCompat']==0 and (facts['mean']['corrected'],facts['mean']['newErrors'])
            == (6,17), '30.04 • решения')
    require([[x[k] for k in ('fp','fn','iris51','iris61')] for x in (iris['selectivity'][k] for k in ('6','8','9'))] ==
            [[3,5,1,1],[14,4,1,1],[21,5,0,1]], '30.08 • избирательность')


def index(catalog, data, refs, inventory):
    text = encode(catalog)
    inventory.check_content(text)
    require(not re.search(r'(?:\b[A-Za-z]:[\\/]|file:|/Users/|/home/|\\{2}|[<>])', text), 'Путь или разметка')
    require(catalog['schema'] == 1 and catalog['locale'] == 'ru' and
            catalog['scope'] == 'published' and catalog['newCalculations'] == 0, 'Область')
    require([w['ref'] for w in catalog['works']] == [2, 3, 5, 8, 15, 23, 28, 29, 30, 31, 34, 41],
            'Библиографический состав')
    variants, groups, used, registered = {}, {}, set(), set()
    for w in catalog['works']:
        ref, code = w['ref'], w['id']
        publication, citation = data[code], refs[ref]
        require(code == citation['catalog'] and w['identifiedBy'] == citation['matched_by']
                and (w['title'], w['year'], w['edition']) ==
                (publication['title'], publication['year'], publication['issue']), f'Работа {ref}')
        require(w['bibliography'].endswith(f'#ref{ref}') and
                bool(w['doi']) == (w['identifiedBy'] == 'doi'), f'Идентификатор {ref}')
        require(w['bibliography'] == f'https://neuromodeler.ru/index.php?option=com_content&view=article&id=44&lang=ru&Itemid=677#ref{ref}',
                f'Библиографический адрес {ref}')
        elibrary = {2:13070281, 3:13070251, 5:17997711, 41:19504170}
        expected = f'https://www.elibrary.ru/item.asp?id={elibrary[ref]}' if ref in elibrary else (
            None if ref==23 else publication['url'])
        require(w['sourceUrl'] == expected, f'Адрес источника {ref}')
        if w['doi']:
            require(w['sourceUrl'] == 'https://doi.org/' + w['doi'] == publication['url'], f'DOI {ref}')
        markers = set()
        for loc in w['locators']:
            require(1 <= loc['filePage'] <= w['sheets'], f'Номер листа {ref}')
            markers.add('P' + str(loc['filePage']))
            markers.update('F' + str(f) for f in loc['figures'])
            markers.update('T' + str(t or 0) for t in loc['tables'])
        for j, x in enumerate(w['experiments'], 1):
            ident, topic = x['id'], x['topic']
            require(ident == f'{ref:02d}.{j:02d}' and ident not in groups, 'Код разбора')
            groups[ident] = x
            require(x['markers'] and set(x['markers']) <= markers, ident + ' • рисунок или таблица')
            domain, kind, key = topic.split(':')
            require(kind == 'topic' and data[topic]['title'] == x['topicTitle'] and
                    x['registered'] is (key in publication['experiments']) and
                    x['listedInIndex'] is (x['page'] in citation['related_articles']), ident + ' • тема')
            if x['registered']:
                registered.add((code, key))
            require(x['status'] in catalog['statusLabels'] and x['relation'] in catalog['relationLabels'] and
                    x.get('lesson') == LESSONS.get(ident) and set(x['evidence']) <= catalog['evidence'].keys(),
                    ident + ' • статус или свидетельство')
            used.update(x['evidence'])
            require(x['variants'] and len(x['variants']) == len(set(x['variants'])), ident + ' • варианты')
            for vid in x['variants']:
                p = data[vid]
                require(vid == domain + ':variant:' + p['name'] and p['name'] in data[topic]['models']
                        and key in p['topics'], ident + ' • привязка варианта')
                variants[vid] = 'Bin/' + inventory.CATALOGS[domain][1] + p['path']
            for field in ('question', 'conditions', 'observation', 'interpretation', 'limit'):
                require(re.search('[А-Яа-яЁё]', x[field]), ident + ' • ' + field)
            require(x['url'] == f"https://neuromodeler.ru/index.php?option=com_content&view=article&id={x['page']}&lang=ru",
                    ident + ' • адрес страницы')
            require('?' in x['question'] and
                    all(len(x[k]) >= 30 for k in ('conditions','observation','interpretation','limit')),
                    ident + ' • неполный вопрос')
            require(len(set(x['evidence'])) == len(x['evidence']), ident + ' • повтор основания')
            if ident == '30.05':
                require(set(x['variants']) == {f'structural:variant:replay-{name}-{n:02d}'
                        for name in ('stage', 'lag') for n in range(1, 15)}, 'Снимки этапов')
    require(registered == {(w['id'], key) for w in catalog['works'] for key in data[w['id']]['experiments']},
            'Пропущена каталожная связь')
    require(len(groups) == 49 and len(variants) == 301 and
            used == catalog['evidence'].keys() == catalog['evidenceLabels'].keys(), 'Неполный набор')
    return groups, variants


def review(catalog):
    # Фиксируются также оговорки, привязки рисунков к редакциям и адреса страниц.
    return digest(encode({k: v for k, v in catalog.items() if k != 'evidence'}).encode())


def verify(catalog, data, refs, inventory):
    groups, variants = index(catalog, data, refs, inventory)
    scientific_checks(catalog['evidence'])
    require(digest(encode(catalog['evidence']).encode()) == MEASUREMENTS, 'Расхождение численных оснований')
    require(review(catalog) == REVIEW, 'Изменены научный текст или связи. Нужна повторная сверка')
    return groups, variants


def negative(catalog, data, refs, inventory):
    # Изменяется только копия JSON в памяти. Повторно файлы проектов не читаются.
    cases = [
        ('вне выборки', 'works', lambda w: w.pop()),
        ('чужой вариант', '02.01', lambda x: x['variants'].append('neuron:variant:Fig5')),
        ('чужая иллюстрация', '28.03', lambda x: x.update(markers=['F15'])),
        ('подмена в пределах работы', '28.03', lambda x: x.update(markers=['F7'])),
        ('переоценка статуса', '08.04', lambda x: x.update(status='reproduced')),
        ('несогласованная ссылка', '30.02', lambda x: x.update(lesson='#iris2022')),
        ('подмена ссылки сайта', '05.04', lambda x: x.update(citedOnPage=True)),
        ('подмена текста', '30.01', lambda x: x.update(observation='На каждом этапе одинаковый результат.')),
        ('перепутаны задержки', 'evidence', lambda f: f['Fig8_S2']['points'][-1].update(archive=22.75)),
        ('подмена решения', 'evidence', lambda f: f['Iris2022']['changed04to05'].pop()),
        ('отключённый генератор', 'evidence', lambda f: f['SingleComparison'].update(mode=0)),
        ('незавершённое обучение', 'evidence', lambda f: f['presetIII']['C'].update(patterns=13)),
        ('подмена начала записи', 'evidence', lambda f: f['CSNMMethods']['events']['Reference'].pop(0)),
        ('подмена окна', 'evidence', lambda f: f['N02Six']['counts32000'].update({'SixB.Signal':55})),
        ('подмена реализации', 'evidence', lambda f: f['IaFComparison']['fronts']['NIaF.LTZone.Output'].update(count=2)),
        ('подмена ошибок класса', 'evidence', lambda f: f['Iris2022']['selectivity']['6'].update(fp=5,fn=3)),
        ('неподтверждённое обобщение', '31.02', lambda x: x.update(limit='Указанная оценка применима к любым нейронам.')),
        ('чужая страница', '30.08', lambda x: x.update(url='https://neuromodeler.ru/')),
        ('неизвестное поле', '28.01', lambda x: x.update(run=True)),
        ('внедрение разметки', '23.01', lambda x: x.update(limit='<b>Ошибка</b>')),
    ]
    tested = []
    for label, key, change in cases:
        trial = copy.deepcopy(catalog)
        groups = {x['id']: x for w in trial['works'] for x in w['experiments']}
        change(trial[key] if key in trial else groups[key])
        try:
            verify(trial, data, refs, inventory)
        except ValueError:
            tested.append(label)
        else:
            raise ValueError('Не отклонено изменение • ' + label)
    return tested


class ScienceCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = read(CATALOG)
        cls.data, cls.refs, _, cls.inventory = catalogs(ROOT)

    def test_published_map(self):
        groups, variants = verify(self.catalog, self.data, self.refs, self.inventory)
        self.assertEqual(len({x['topic'] for x in groups.values()}), 31)
        self.assertEqual(sum(len(x['variants']) for x in groups.values()), 412)
        self.assertEqual(len(set(variants.values())), 299)
        for rel in set(variants.values()):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_lesson_measurements(self):
        scientific_checks(self.catalog['evidence'])

    def test_reject_substitutions(self):
        self.assertEqual(len(negative(self.catalog, self.data, self.refs, self.inventory)),20)


if __name__ == '__main__':
    unittest.main()
