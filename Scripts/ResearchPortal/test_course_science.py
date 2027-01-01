"""Recompute the 53 course fields from public records, supplied conditions and project files."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

import fig5_signals as fig
from inventory import check_content, json_object, require
import iris_protocol as iris


ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'App/ResearchPortal/web'
# Canonical JSON of the reviewed teaching material only. Source measurements are checked separately.
COURSE = '420a935b6195b91ab887d627fd729303100c80eeae3521365d3453ad3d6c5c3e'
STARTER = 'ef3bb8760e8f89081c27e545f157e196ad25bf256715f49eddf84c57f43624de'


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=json_object)


def reviewed(data, digest):
    text = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    check_content(text)
    require(sha256(text.encode()).hexdigest() == digest, 'Изменена редакция учебного материала')


def starter(table, pilot):
    """Project only the visible order, intervals and markers. Require every available platform to agree."""
    require(table['conditions'] == dict(hz=fig.HZ, ticks=fig.COUNT, initialAmplitude=1)
            and [r['variant'] for r in table['records']] == list('DEAC') and pilot['platforms'], '09 • состав')
    for row in table['records']:
        v = row['variant']
        obs = pilot['base']['observations'][v]
        intervals = [dict(first=p['tick'], last=round(p['end_ms'] * fig.HZ / 1000)-1,
                          level=p['height']) for p in obs['pulses']]
        markers = {k: [r['tick'] for r in obs['discharges'][k]] for k in fig.MODELS}
        require(row['intervals'] == intervals and row['markers'] == markers, '09 • измерения ' + v)
        for record in pilot['platforms'].values():
            case = record['cases'][v]
            commands = [dict(tick=x['tick'], amplitude=x['amplitude']) for x in case['submitted']]
            order = sorted(range(1, len(commands)+1), key=lambda k: commands[k-1]['tick'])
            require(commands == row['commands'] and order == case['executionOrder'], '09 • порядок ' + v)
            require(obs['traceSha256'] == case['primary']['trace'] == case['replay']['trace'], '09 • ряд ' + v)
        for slot in intervals:
            level = table['conditions']['initialAmplitude']
            for k in order:
                if commands[k-1]['tick'] <= slot['first']:
                    level = commands[k-1]['amplitude']
            require(level == slot['level'] and slot['last'] == slot['first']+7, '09 • фиксация на фронте ' + v)


def fig5_project(root, course):
    cfg = root/'Bin/Configs'
    catalog = read(cfg/'NeuronLab/catalog.json')
    article, = [a for a in catalog['articles'] if a['id'] == '72']
    entry, = [p for p in catalog['projects'] if p['name'] == 'Fig5']
    folder = (cfg/'SpikeSamples/NM-Neurons'/entry['path']).parent
    require(article['title'] in course['topics'][0]['steps'][1] and '72' in entry['topics']
            and entry['choice'] == 'Две модели' and entry['hz'] == fig.HZ and entry['seconds'] == .4,
            '01 • каталог Fig5')
    require(all((folder/f).is_file() for f in ('project.ini','README.md','Interface.xml',
                                               'Model_00.xml','Parameters_00.xml')), '08 • файлы проекта')
    ini = (folder/'project.ini').read_bytes()
    require(all(f'<{tag}>8000</{tag}>'.encode() in ini for tag in ('GlobalTimeStep','DefaultTimeStep'))
            and b'<UseIndTimeStepFlag>0</UseIndTimeStepFlag>' in ini, '03 • частота')
    for file in ('Model_00.xml', 'Parameters_00.xml'):
        tree = ET.parse(folder/file)
        for key, cls, expected in (
            ('PGenerator', 'NPGenerator', dict(Delay=.1, PulseLength=.001, Frequency=5, Amplitude=1, FrequencyDeviation=0)),
            ('CSNM', 'NArticleNeuron', dict(Mode=3, Gain=.3, Ns=1, Nd=0, Nsyn=1)),
            ('IaF', 'NArticleNeuron', dict(Mode=2, Gain=1, Ns=1, Nd=0, Nsyn=1)),
        ):
            node = tree.find('Model/Components/' + key)
            require(node.get('Class') == cls == entry['classes'][key] and
                    all(float(node.findtext('Parameters/'+k)) == v for k,v in expected.items()), '03 • ' + key)
    links = ET.parse(folder/'Model_00.xml').findall('Model/Links/elem')
    feed, = [e for e in links if e.findtext('Item') == 'PGenerator' and e.find('Item').get('Name') == 'Output']
    require(sorted(c.text for c in feed.findall('Connector') if c.get('Name') == 'Input') == ['CSNM','IaF'],
            '03 • общий вход')


def answers(root, pilot, archive):
    rows = list(fig.ROW.iter_unpack(archive))
    n, dt = len(rows), 1000 / fig.HZ
    control = fig.analyse(archive, (1, 1))
    require(control == pilot['base']['archive'], 'Fig5 • опорная запись')
    fields = {}

    def add(key, *items):
        fields[key] = [tuple(name.split(':')) + (value,) for name, value in items]

    boundary = next(j for j, r in enumerate(rows) if r[1]*1000 > 250.2)
    add('01a', ('last:номер такта', n-1), ('started:расчётов', 0))
    add('01b', ('covered:мс', dt), ('missing:тактов', n-1))
    add('02a', ('step:мс', dt), ('start:мс', 800*dt), ('end:мс', 801*dt))
    add('02b', ('count:тактов', boundary), ('lower:мс', boundary*dt), ('upper:мс', (boundary+1)*dt))
    add('03a', ('signals:сигналов', len(rows[0])-2), ('columns:полей', len(rows[0])))
    add('03b', ('index:индекс', 0), ('cs:значение', rows[817][3]), ('ia:значение', rows[817][6]))
    t = control['pulses'][0]['start_ms']
    add('04a', *((m+':мс', control['discharges'][k][0]['time_ms'] - t)
                 for k, m in (('CSNM','cs'), ('IaF','ia'))))
    add('04b', *((m+':разрядов', sum(row[j] for i, row in enumerate(rows) if 100 <= (i+1)*dt <= 102.5))
                 for j, m in ((3,'cs'), (6,'ia'))))
    for task, window in zip(('06a','06b'), control['maxima']):
        cs, ia = [window[k]['t1_ms'] for k in fig.MODELS]
        require(task != '06b' or (cs-dt, ia-dt) == (314.125, 315.5), '06b • исходные t₀')
        shift = [('shift:мс', dt)] if task == '06b' else []
        add(task, ('cs:мс',cs), ('ia:мс',ia), *shift, ('delta:мс',ia-cs))

    start = root/'Bin/Configs/StructuralTraining/Catalog'
    data = read(root/'App/ResearchPortal/data/Iris2022.json')
    project = iris.project_entry(read(start/'catalog.json'))
    replay = read(root/'Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json')
    iris.verify_records(project, data, replay)
    require(all((start/'Profiles/Iris2022'/name).is_file() for name in iris.FILES), '05 • проект Iris2022')
    truth = '0'*50 + '1'*50 + '0'*50
    for task, x, y, cases in (('05a',4,5,[54,57,73,78,94,134]), ('05b',11,14,[67,96,98,126])):
        a,b = [data['authorRecords'][k-1] for k in (x,y)]
        pairs = list(zip(a['bits'], b['bits'], truth, strict=True))
        changed = [i for i,(u,v,_) in enumerate(pairs,1) if u != v]
        require(changed == cases and data['publishedErrors'][x-1] == data['publishedErrors'][y-1],
                task + ' • пара этапов')
        if task == '05a':
            add(task, ('changed:объектов', len(changed)), ('fixed:объектов', sum(u != t == v for u,v,t in pairs)),
                ('length:сегментов', b['D'][0]-a['D'][0]))
        else:
            add(task, ('changed:объектов', len(changed)), ('missed:объектов', sum(u == t == '1' and v == '0' for u,v,t in pairs)),
                ('synapses:синапсов', b['S'][0]-a['S'][0]))

    # 07 and 08 are supplied examples, not evidence that the reader ran a model.
    x, y, repeats = (15,60,90), (.25,.5,1), (1,2)
    filled = set([(15,1),(15,2),(60,1),(60,1),(90,1),(90,2)])
    (delay, repeat), = set(product(x,repeats)) - filled
    add('07a', ('filled:точек', len(filled)), ('delay:мс',delay), ('repeat:номер повтора',repeat))
    paired = len(list(product(zip(x,y), repeats)))
    add('07b', ('grid:расчётов',len(list(product(x,y,repeats)))), ('pairs:расчётов',paired), ('left:расчётов',paired-2))
    submissions = ['browser']
    add('08a', ('runs:расчётов',len(submissions)), ('desktop:запусков',submissions.count('desktop')),
        ('ticks:тактов',n))
    queue = ('submit','resume','replay')
    issued = sum(a in ('submit','replay') for a in queue)
    add('08b', ('queue:расчётов',issued), ('total:расчётов',issued+1), ('rows:строк',round(.4*fig.HZ)))

    def count(k, first=0):
        return sum(event['tick'] >= first for seq in variants[k]['discharges'].values() for event in seq)

    variants = pilot['base']['observations']
    def level(k, tick):
        pulse, = [p for p in variants[k]['pulses'] if p['tick'] <= tick < p['end_ms']/dt]
        return pulse['height']
    add('09a', ('levelD:безразмерно',level('D',2407)), ('levelE:безразмерно',level('E',2407)),
        ('eventsD:разрядов',count('D',2400)), ('eventsE:разрядов',count('E',2400)))
    add('09b', ('firstA:безразмерно',level('A',800)), ('firstC:безразмерно',level('C',800)),
        ('secondA:безразмерно',level('A',2400)), ('eventsA:разрядов',count('A')), ('eventsC:разрядов',count('C')))
    return fields

def check_fields(course, expected):
    tasks = [q for t in course['topics'] for q in t['tasks']]
    ids = [f'{i:02d}{suffix}' for i in range(1,10) for suffix in 'ab']
    require([q['id'] for q in tasks] == ids and set(expected) == set(ids), '18 упражнений')
    require(sum(len(q['fields']) for q in tasks) == 53, '53 поля')
    for q in tasks:
        key = q['id']
        for f, (name, unit, value) in zip(q['fields'], expected[key], strict=True):
            require(f['id'] == name and f['unit'] == unit and
                    all(type(f[k]) in (float,int) for k in ('answer','tolerance')) and
                    f['answer'] == value and f['tolerance'] == (.0005 if key == '04a' else 0),
                    f'{key} • {name}')


def routes(root, course):
    web = root/'App/ResearchPortal/web'
    pages = read(web/'guide.json')['pages']
    ui = (web/'index.html').read_text('utf-8-sig')
    script = (web/'portal.js').read_text('utf-8-sig')
    for topic in course['topics']:
        for link in topic['links']:
            if 'section' in link:
                route = link['section']
                require(ui.count(f'id="{route}"') == 1 and f"'{route}'" in script, 'Маршрут ' + route)
            else:
                page, anchor = link['guide'].split('.html#')
                require(page in pages and sum(e['id'] == anchor for e in pages[page]['entries']) == 1,
                        'Справка ' + link['guide'])
    lab = root/'Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab'
    rdk = root/'Rdk/GUI/Qt'
    topics = {t['id']: json.dumps(t, ensure_ascii=False) for t in course['topics']}

    def shown(key, path, *labels):
        owner = path.read_text('utf-8-sig')
        for label in labels:
            require(label in owner and label in topics[key].replace('Сравнении с опорой', 'Сравнение с опорой'),
                    key + ' • ' + label)

    index = web/'index.html'
    shown('01', index, 'Fig5 · Разряд нейрона', 'Исследовать сигналы', 'Разряд и максимум потенциала')
    shown('01', lab/'NeuronLabWorkspace.cpp', 'Шаг', 'Стоп')
    shown('02', lab/'NeuronLabWorkspace.cpp', 'Пуск', 'Быстро', '0.1×')
    shown('03', rdk/'UCreateConfigurationWizardWidget.ui', 'Global', 'Default')
    shown('03', rdk/'UModernDiagramContextMenu.cpp', 'Create link', 'Finish link', 'View/Break link')
    shown('03', rdk/'UWatchChart.cpp', 'Quick add Y(t)…')
    for file, menu, labels in (
        ('UGEngineControllWidget.ui', 'File', ['Create Simple','Config Options','Load Config','Save Config']),
        ('UGEngineControllWidget.ui', 'Calculate', ['Pause','Reset','Run N steps','Step']),
        ('UGEngineControllWidget.ui', 'Window', ['Watches']), ('UWatch.ui', 'Actions', ['Create tab'])):
        form = ET.parse(rdk/file)
        group, = [m for m in form.findall('.//widget[@class="QMenu"]') if m.findtext('property[@name="title"]/string') == menu]
        owners = {action.get('name') for action in group.findall('addaction')}
        active = {a.findtext('property[@name="text"]/string') for a in form.findall('.//action') if a.get('name') in owners}
        require(menu in topics['03'] and set(labels) <= active and all(x in topics['03'] for x in labels), '03 • ' + menu)
    shown('04', lab/'NeuronLabWorkspace.cpp', 'В опору', 'Пуск')
    shown('04', lab/'Editors.cpp', 'Модель')
    shown('05', lab.parent/'StructuralTraining/HistoricalReplay.cpp', 'Открыть вариант', 'Этап', 'Все столбцы',
          'Сравнение с опорой', '51 → 61 · Реконструкция 2022')
    shown('06', lab/'NeuronLabMainWindow.cpp', 'Архив с данными…', 'Открыть архив или конфигурацию…', 'Сохранить копию')
    shown('06', lab/'NeuronLabWorkspace.cpp', 'Отчёт', 'CSV', 'Исследование')
    shown('07', lab/'Series.cpp', 'Свой план', 'Списки X × Y', 'Начать', 'Продолжить', 'Повтор точки')
    shown('08', root/'App/NeuroModeler/NativeQueueDialog.cpp', 'Фоновые расчёты…', 'Подключиться',
          'Начать с паузы', 'Проверить параметры', 'Запустить в фоне', 'Продолжить')
    shown('08', index, 'Управление', 'Проверить совместимость', 'Запустить исходный Fig5', 'Открыть результат')
    shown('09', index, 'Интерактивный режим', 'Добавить команду', 'Открыть результат', 'Вся запись',
          'Разряды за 400 мс', 'Повторить расчёт…', 'Запустить повтор', 'Контрольные суммы квитанций')


class CourseMaterial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.course = read(WEB/'course.json')
        cls.table = read(WEB/'course-starter.json')
        cls.pilot = read(ROOT/'Docs/ResearchPortal/Fig5PilotChecks.json')
        raw = fig.read_archive(ROOT/'Bin/Configs/NeuronLab/References/Fig5.dat')
        cls.expected = answers(ROOT, cls.pilot, raw)

    def test_answers(self):
        check_fields(self.course, self.expected)
        reviewed(self.course, COURSE)

    def test_sources(self):
        fig5_project(ROOT, self.course)
        routes(ROOT, self.course)
        starter(self.table, self.pilot)
        require(self.table['title'] in self.course['topics'][-1]['start'], '09 • доступ к таблице')
        reviewed(self.table, STARTER)

    def test_bad_field(self):
        course = deepcopy(self.course)
        for t in course['topics']:
            for task in t['tasks']:
                for f in task['fields']:
                    for key, wrong in [('answer',f['answer']+1),('unit','?'),('tolerance',1)]:
                        saved, f[key] = f[key], wrong
                        with self.subTest(task=task['id'], field=f['id'], key=key), self.assertRaisesRegex(ValueError, task['id']):
                            check_fields(course, self.expected)
                        f[key] = saved

    def test_latency_uses_unrounded_event(self):
        for index in (0, 1):
            course = deepcopy(self.course)
            field = course['topics'][3]['tasks'][0]['fields'][index]
            field['answer'] = round(field['answer'], 3)
            with self.assertRaisesRegex(ValueError, '04a'):
                check_fields(course, self.expected)

    def test_not_the_same_measurement(self):
        for sub, edit in (('порядок', lambda r: r['commands'].reverse()),
                          ('измерения', lambda r: r['intervals'][1].update(last=2408)),
                          ('измерения', lambda r: r['markers']['IaF'].clear())):
            table = deepcopy(self.table)
            edit(table['records'][2])
            with self.assertRaisesRegex(ValueError, sub):
                starter(table, self.pilot)
        course = deepcopy(self.course)
        course['topics'][1]['links'][0]['guide'] = 'neuron-lab.html#missing-step'
        with self.assertRaisesRegex(ValueError, 'Справка'):
            routes(ROOT, course)
        course = deepcopy(self.course)
        course['topics'][6]['steps'][-1] = 'Нажмите «Повтор точки» без открытия записи.'
        with self.assertRaisesRegex(ValueError, 'редакция'):
            reviewed(course, COURSE)


if __name__ == '__main__':
    unittest.main()
