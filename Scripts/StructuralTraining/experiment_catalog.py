"""Build the installed catalogue from tracked configuration data. Python is only used during preparation."""
import argparse
import sys
import csv
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from catalog_inventory import root, bin_dir
from catalog_papers import publications, site, source_surnames

sys.path.insert(0,str(root/'Scripts/IrisReproduction'))
from author_data import author

configs = bin_dir/'Configs'
destination = configs/'StructuralTraining/Catalog'
reports = root/'Reports/StructTrainAutoPreset'
ap = configs/'StructTrainAutoPreset'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def table(path):
    with path.open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


sections = ['Принцип обучения', 'Обучение одному паттерну', 'Последовательное обучение',
            'Распознавание', 'Начальное приближение', 'Дискретная модель',
            'Мультиклассовая классификация', 'Спайковые классификаторы', 'Методика исследований']
topics = []
cards = []


def topic(key, group, title, text, task):
    topics.append(dict(id=key, group=group, title=title, text=text, task=task, models=[]))


topic('epochs', 2, 'Дообучение нейрона и забывание первого примера',
      'Сначала нейрон изучает Iris № 51, затем ему предъявляют № 61 из того же класса. Можно пройти весь путь с единичной структуры или начать с сохранённого нейрона. После каждой серии из пяти предъявлений нейрон проверяют на всех 150 цветках. Область распознавания сначала расширяется, а затем прежняя реакция может исчезнуть.',
      'Можно проследить, на каком этапе ошибка становится наименьшей и как долго нейрон узнаёт оба цветка. Соседний эксперимент показывает, что даёт обучение их среднему паттерну.')
topic('mean', 2, 'Распознавание после обучения среднему паттерну',
      'Для каждого входа берут среднее арифметическое задержек № 51 и № 61. Структуру можно получить обучением с нуля или загрузить из сохранённой конфигурации. При распознавании она остаётся фиксированной. Точность на всей выборке и способность узнать оба исходных примера характеризуют разные свойства нейрона.',
      'Интересно сопоставить пропуски и ложные срабатывания с каждым этапом дообучения. Отдельно стоит посмотреть ответы на № 51 и № 61.')
topic('principles', 0, 'Выравнивание моментов пиков и амплитуд',
      'По четырём ветвям возбуждение приходит с разными задержками. Калибровочный импульс на пятой ветви задаёт ориентир. Изменение длины дендрита смещает максимум потенциала, а число возбуждающих синапсов влияет на его высоту.',
      'На первых итерациях удобно сопоставить пики сом и увидеть, как перестройка одной ветви сказывается на суммарном потенциале. Затем можно сравнить Learner с Trainer.')
topic('cold', 1, 'Обучение с нуля на одном объекте Iris',
      'Исторические протоколы содержат повторные запуски на одних и тех же паттернах. Все ветви начинают с единичной длины. После обучения можно сопоставить полученные длины и числа синапсов с архивом ВКР и более поздним воспроизведением.',
      'Даже близкие времена максимумов могут соответствовать разным структурам. Представляют интерес повторы при одинаковых сопротивлениях и сравнение с исторической настройкой добавляемых синапсов.')
topic('additional', 2, 'Два паттерна в интерактивном режиме',
      'После первого обучения можно предъявить второй пример, сохраняя исходную структуру, и проверить оба ответа. Протокол 1 + 4 допускает изменение длины на первом предъявлении, затем изменяет только синапсы.',
      'Для сравнения доступны режимы второго паттерна и инкрементного обучения. Полная архивная серия с проверками всей выборки представлена отдельно.')
topic('recognition', 3, 'Избирательность и реакция на отвлекающие паттерны',
      'Чем ближе разряды на входах, тем большее число разных стимулов может вызвать надпороговый ответ. Важны и пропуски основного класса, и ложные срабатывания на других классах.',
      'Можно менять рабочий порог на калибровочной выборке, а эффект оценить на отложенных примерах. При этом важно сохранить параметры обучения.')
topic('equal', 4, 'Начальное приближение с одинаковыми синапсами',
      'В трёх сопоставимых вариантах сопротивление каждого синапса равно 86 МОм. Для B и C длины и числа синапсов рассчитаны заранее аналитически. B показывает отклик без обучения, C позволяет проследить оставшиеся структурные коррекции.',
      'Сравнение с A при одинаковых параметрах позволяет отделить влияние начальной структуры от изменения синаптической передачи.')
topic('mixed', 4, 'Начальное приближение с историческим правилом добавления синапсов',
      'В этой серии начальный и добавляемые синапсы различаются сопротивлениями. Условия сохранены ради сопоставления с прежними расчётами. Для каждого входа есть три варианта начала обучения.',
      'Полезно сравнить A и C внутри этой серии, а затем повторить сравнение с одинаковыми синапсами. Смешивать два правила при оценке ускорения нельзя.')
topic('preset', 4, 'Встроенное приближение и его историческая проверка',
      'Первые варианты A, B и C служили для аудита интеграции метода. Встроенный расчёт мог менять также параметры мембран и новых синапсов. Вариант DS использует заранее подготовленные длины и числа синапсов.',
      'На этих данных можно исследовать чувствительность результата к начальным условиям. Для оценки выигрыша при одинаковых параметрах предназначена отдельная серия.')
topic('fixed', 5, 'Дискретная динамика и число синапсов при фиксированных R и C',
      'Время максимума в дискретной модели зависит от шага и положения источника. Увеличение всех информационных ветвей на один сегмент помогает не всегда. Одновременный расчёт числа синапсов влияет на длительность нормализации.',
      'Можно сравнить поправку длины, коррекцию числа синапсов и совместный расчёт. Особый интерес представляют последние неудачные пробы и откаты, когда итоговая структура уже найдена.')
topic('multiclass', 6, 'Распознавание несколькими прототипами одного класса',
      'Выходы нейронов объединяются по классам. В сериях MC01–MC06 меняются состав прототипов и конфигурация сети. Возможны верное и неверное однозначные решения, отсутствие ответа и одновременное срабатывание нескольких классов.',
      'Можно сравнить обе реализации обучения при одном составе прототипов. В MC07 проверяется повторная загрузка, в MC08 и MC09 — выборочное переобучение прототипа или группы.')
topic('spike', 7, 'От временного паттерна к спайковому ответу сети',
      'Каждый выход характеризуется временем первого разряда и числом импульсов. При нескольких активных выходах решение зависит от правила чтения. PCAReplay содержит сохранённое преобразование признаков.',
      'Можно проверить совпадение исходного ответа с решением по первому импульсу и по числу разрядов. Для PCA доступно контрольное воспроизведение готовой конфигурации.')
topic('calibration', 8, 'Калибровка порога и проверка на независимой выборке',
      'Выбор порога по тем же строкам, на которых оценивается качество, приводит к смещению оценки. В демонстрациях разделены обучение, калибровка и тест. В MC10 для MC03 используются девять калибровочных входов.',
      'Можно сопоставить критерий сбалансированной точности с ограничением частоты ложных срабатываний. Для классификатора полезно отдельно учитывать неоднозначные ответы.')

topic('snapshots', 2, 'Проверка 14 структур по архивным данным',
      'В конце каждого этапа записаны размеры нейрона и решения по всем 150 объектам. Здесь эти структуры собираются независимо друг от друга на современных компонентах.',
      'Можно начать с шестого этапа и сравнить распознавание с последовательным дообучением. Числа синапсов и длины известны, параметры передачи и точное состояние системы 2022 года сохранились лишь частично. Для каждой структуры доступен второй вариант с приведённым временем передачи.')
index = {x['id']: x for x in topics}
fields = dict(D='Длины дендритов', S='Синапсы', seconds='Обучение, с', steps='Итерации',
              effective='Эффективные шаги', tail='Завершающая стадия', max_ms='Сдвиг пиков, мс',
              error_pct='Ошибка амплитуды, %', errors='Ошибки', fp='Ложные срабатывания',
              fn='Пропуски', correct='Верно', wrong='Неверно', silent='Нет ответа',
              multiple='Несколько классов', n='Проверено', spikes='Импульсы', series='Ошибки по этапам',
              first_effective='Эффективные шаги первого прототипа')


def ref(kind, source, note, **values):
    def metric(k, v):
        display = '  '.join(map(str, v)) if isinstance(v, list) else f'{v:.6g}' if isinstance(v, float) else str(v)
        return dict(key=k, label=fields[k], value=v, display=display)
    return dict(kind=kind, source=source, note=note,
                values=[metric(k, v) for k, v in values.items() if v is not None])


def add(key, directory, title, variant, topics, action, refs=(), **extra):
    ini = next(f for f in directory.iterdir() if f.name.lower() == 'project.ini')
    model = ET.parse(directory/'Model_00.xml')
    t = next(x for x in model.iter() if x.get('Class') in
             ('NNeuronLearner', 'NNeuronTrainer', 'NSpikeClassifier', 'NClassifier', 'NPCAClassifier'))
    names = {p.name: digest(p) for p in sorted(directory.iterdir()) if p.is_file() and
             p.suffix.lower() in ('.ini', '.xml', '.txt', '.json', '.md', '.rtf') and not p.name.lower().startswith('output_data')
             and p.name not in ('History.xml', 'training-settings.json')}
    row = dict(name=key, number=len(cards)+1, model=t.get('Class'), subject=t.tag,
               path=ini.relative_to(configs).as_posix(), title=title, variant=variant,
               topics=topics.split(), action=action, files=names, references=list(refs), **extra)
    if any(v['key']=='max_ms' for group in refs for v in group['values']):
        row['neutral'] = dict(unit=load(reports/'Validation/III/results.json')[0]['unit_amp'],
                              window=0.6665, threshold=100, source='Validation III · unit_amp')
    row['actionTitle'] = dict(unit='С нуля',check='Проверка',preset='Расчёт и обучение',
       presetOnly='Только расчёт',existing='Загрузка',epochs='По этапам',pair='Два паттерна',
       network='Сеть',pca='Запись PCA',**{'continue':'Дообучение'})[action]
    cards.append(row)
    for topic_id in row['topics']:
        index[topic_id]['models'].append(key)
    return row


def history():
    values = [28, 20, 13, 12, 12, 8, 10, 18, 26, 37, 43, 49, 50, 43]
    control = [28, 21, 13, 13, 12, 11, 15, 22, 29, 39, 45, 46, 51, 48]
    raw = list(author())
    assert [sum(int(b)!=int(50<=j<100) for j,b in enumerate(row['bits'])) for row in raw]==values
    saved = {r['name']: r['answers'] for r in load(reports/'measurements.json')}
    def records(key, counts):
        entries = [r for r in saved[key+'-r1'] if r['n']==150]
        assert [r['errors'] for r in entries]==counts
        for record in entries:
            assert len(record['structure'])==10 and len(record['answers'])==150
            assert set(record['answers']) <= {0, 1}
            assert sum(v!=int(50<=j<100) for j,v in enumerate(record['answers']))==record['errors']
        return [dict(D=r['structure'][:5], S=r['structure'][5:],
                     bits=''.join(map(str,r['answers']))) for r in entries]
    add('epoch-51-61', ap/'epoch-51-61', 'Последовательное обучение Iris № 51 → 61',
        'Пятый вход задаёт калибровку. Из 150 объектов к положительному классу относятся № 51–100. '
        'В архивной серии лучший результат получен на шестом этапе. После восьмого теряется реакция на № 51.',
        'epochs', 'epochs', [
            ref('paper', 'Публикация 2022 года · таблица 1', '14 этапов по 150 ответов.', series=values),
            ref('control', 'Ранее выполненный расчёт', 'Три повтора. Неполный этап 15 исключён.', series=control)],
        authorStages=raw, recorded=records('epoch-51-61',control), protocol=2, limit=1456, stages=14, target='51', additional='61', image='../../StructuralTraining/Catalog/epochs.svg')
    add('iris-mean', ap/'iris-mean', 'Среднее задержек Iris № 51 и № 61',
        'Сохранённый нейрон проверяется на тех же 150 объектах. Сейчас работают все 22 синапса первой ветви. Нейрон узнаёт оба примера и даёт 26 ошибок. В прежней сборке передавали сигнал только первые четыре синапса. Вариант Mean4 воспроизводит эту разницу.',
        'mean recognition', 'epochs', [
            ref('paper', 'Публикация 2022 года · таблица 1', 'Правый столбец.', errors=20),
            ref('control', 'Ранее выполненный расчёт', 'Неполная инициализация при загрузке, четыре работающих синапса на первой ветви.', errors=9, fp=2, fn=7)],
        recorded=records('iris-mean',[9]), protocol=1, limit=101, stages=1, target='mean')
    # These are genuine cold starts. The 2022 files are used only for scoring.
    folder=destination/'Profiles'
    for mode,key,label,note,limit in [
        (2,'Iris2022','Реконструкция 2022 года',
         'Сначала обучается нейрон для № 51. При дообучении № 61 можно проследить, как меняются длины и числа синапсов, '
         'когда появляется ответ на второй паттерн и когда исчезает ответ на первый. Сомы вычисляются первыми. '
         'Для повторения архива задержки округляются до 0,1 мс, окно содержит 1333 такта.',1462),
        (1,'IrisOrder','Исторический порядок сегментов',
         'Изменён только порядок расчёта сегментов. Ожидается совпадение всех 14 структур и 2095 ответов из 2100. '
         'На этапе 14 число ошибок совпадает, хотя ответы на № 62 и № 96 различаются.',1463),
        (0,'IrisCurrent','Современный порядок сегментов',
         'Вычисление от входов к соме позволяет сигналу пройти несколько сегментов за один такт. '
         'Можно сопоставить результат обучения с единичной структуры с расчётом, в котором первыми вычисляются сомы.',1480)]:
        path=folder/key
        assert digest(path/'input_data.txt')==digest(ap/'epoch-51-61'/'input_data.txt')
        add(key,path,'Iris № 51 → 61 с нуля · '+label,note,'epochs','epochs',[
            ref('paper','Публикация 2022 года · таблица 1','После каждого этапа предъявляются все 150 объектов.',series=values),
            ref('control','Архивные данные','Длины, числа синапсов и 2100 ответов по этапам.',series=values)],
            recorded=raw,protocol=4,limit=limit,stages=14,target='51',additional='61',
            compatibility=mode,fromUnit=True)
    add('IrisMean2022',folder/'IrisMean2022','Средний паттерн с нуля · реконструкция 2022 года',
        'Нейрон самостоятельно строит структуру для среднего арифметического задержек № 51 и № 61. '
        'После обучения все 150 объектов предъявляются той же структуре. В публикации доступны только суммарные результаты.',
        'mean recognition','epochs',[
            ref('paper','Публикация 2022 года · таблица 1','В таблице приведено общее число ошибок.',errors=20),
            ref('control','Архивные данные','98 % срабатываний в классе и 19 % вне класса. Индивидуальные ответы неизвестны.',errors=20,fp=19,fn=1)],
        protocol=5,limit=129,stages=1,target='mean',compatibility=2,fromUnit=True)
    def line(seq, color):
        pts = ' '.join(f'{30+i*22},{142-value*2}' for i, value in enumerate(seq))
        return f'<polyline points="{pts}" stroke="{color}" stroke-width="2.5" fill="none"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="342" height="172">'
            '<rect width="342" height="172" fill="#fafcff"/><g font-family="sans-serif" font-size="12">'
            '<text x="12" y="16" fill="#157283">Статья</text><text x="106" y="16" fill="#b35117">Архивные данные</text>'
            '<path d="M25 42 V142 H330" stroke="#64788c" fill="none"/><text x="6" y="46">50</text>'
            '<text x="12" y="142">0</text><text x="25" y="160">1</text><text x="123" y="160">Этап</text>'
            '<text x="310" y="160">14</text>'+line(values, '#157283')+line(control, '#b35117')+'</g></svg>')


def demos():
    results = {r['case']+r['backend']:r for r in table(reports.parent/'StructuralTraining/summary.csv')}
    for backend in ('Learner', 'Trainer'):
        log = reports.parent/'StructuralTraining/trials'/(backend+'-restore.jsonl')
        restored = next(r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines()) if r['event']=='trained')
        add(backend, configs/'StructuralTraining'/backend, 'Синхронизация и нормализация · Iris № 22 · '+backend,
            'Сопротивление всех синапсов одинаково. Для проверки доступны размеченные выборки.',
            'principles recognition calibration', 'unit', [
                ref('control', 'Проверка восстановления', 'Обучение до первой проверки сохранённой структуры.',
                    **{k:restored[k] for k in ('D','S','steps','effective','seconds')})], target='22')
    for key, r in sorted(results.items()):
        group = 'spike' if key.startswith('Spike') else 'multiclass'
        vals = {k:int(r[k]) for k in ('n', 'correct', 'wrong', 'silent', 'multiple', 'steps', 'first_effective')}
        title = ('Спайковая сеть' if group == 'spike' else 'Прототипы '+r['counts'])+' · '+r['case']+' · '+r['backend']
        trials = reports.parent/'StructuralTraining/trials'/(key+'-matrix.jsonl')
        panel = [dict(id=str(v['id']),label=v['class'],native=v['native']) for v in
                 map(json.loads,trials.read_bytes().splitlines()) if v['event']=='panel']
        assert len(panel)==vals['n']==len({r['id'] for r in panel})
        answers=[row['native'] for row in panel]
        assert sum(len(a)>1 for a in answers)==vals['multiple']
        assert answers.count([])==vals['silent']
        assert sum(row['native']==[int(row['label'])-1] for row in panel)==vals['correct']
        add(key, configs/'StructuralTraining'/key, title,
            'В каждой группе классов используется свой набор прототипов. Для сравнения важны исходные решения выходов до выбора победителя.',
            group+' calibration', 'network', [
                ref('control', 'Контроль классификации', 'Разбиение исходной контрольной панели. Шаги относятся к первому прототипу.',
                    seconds=float(r['seconds']), **vals)], panel=panel)
    add('PCAReplay', configs/'StructuralTraining/PCAReplay', 'Воспроизведение классификатора с PCA',
        'Входные признаки и веса преобразования заданы исходной конфигурацией. Доступна проверка выходных окон и разрядов.',
        'spike', 'pca', [ref('control', 'Контроль импульсов', 'Фронты контрольной записи.',
                            spikes=len(load(configs/'StructuralTraining/PCAReplay/autoPreset.json')['rising_steps']))])


def iris(key):
    return 'Iris № '+key if key != 'mean' else 'Среднее № 51 и 61'


def historical_inputs():
    source = load(ap/'reference.json')
    v1 = {x['case']: x for x in source['V1C']}
    control = {x['name']: x for x in load(reports/'measurements.json')}
    for kind in ('learner', 'trainer'):
        for obj in objects:
            key = kind+'-'+obj
            if not (ap/key).is_dir():
                continue
            refs = []
            for item in source['archive']['cold']:
                if str(item['id']) == obj and item['kind'] == kind and item['repeat'] == 1:
                    refs.append(ref('archive', 'Архивные данные', 'Первый повтор.',
                                    D=item['dendrites'], S=item['synapses'], steps=item['iterations']))
            for item, name in [(v1.get(key), 'Первичный расчёт'), (control.get(key+'-r1'), 'Повторный расчёт')]:
                if item and item.get('dendrites'):
                    refs.append(ref('control', name, 'Сохранённый расчёт. Время процесса исключено.',
                                    D=item['dendrites'], S=item['synapses'], steps=item.get('iterations')))
            add(key, ap/key, iris(obj)+' · обучение с нуля · '+kind.title(),
                'Условия взяты из серии повторного исследования. В этой конфигурации сопротивление добавляемых синапсов отличается от исходного.',
                'cold', 'unit', refs, target=obj)
    for mode, name in [(2, 'Второй паттерн · 1 + 4'), (3, 'Инкрементное обучение')]:
        add('pair-'+str(mode), ap/'learner-51', name+' · № 51 и 61',
            'Интерактивный протокол начинается с обучения № 51. После предъявления № 61 проверяются оба примера.',
            'additional', 'pair', target='51', additional='61', managed=mode)


objects = ['22','37','45','60','64','84','90','111','129','134','51','61','mean']


def presets():
    syn = {(r['scheme'], str(r['key']), r['mode']):r for r in load(reports/'SynapseComparison/results.json') if r['rep']==1}
    fix = {(r['key'], r['mode']):r for r in table(reports/'FixedRC/runs.csv') if r['rep']=='1'}
    val = {r['key']:r for r in table(reports/'Validation/comparison.csv') if r['version']=='III'}
    for key in objects:
        for scheme in ('Equal','Mixed'):
            for mode in 'ABC':
                path = ap/'SynapseComparison'/scheme/key/mode
                s = syn[scheme,key,mode]
                extras = {}
                if scheme == 'Equal' and mode in 'AC':
                    f = fix[key,'A' if mode=='A' else '1']
                    extras = dict(effective=int(f['effective']),tail=int(f['tail']))
                values = ref('control', 'Сравнение синапсов · '+scheme+' · '+mode,
                             'Первый повтор. Ошибка амплитуды относительно измеренного односегментного эталона.',
                             D=s['final']['D'], S=s['final']['S'], seconds=s['train_s'], steps=s['iterations'],
                             max_ms=s['max_ms'], error_pct=s['relmax']*100, **extras)
                title = {'A':'Обучение с нуля','B':'Отклик готовой структуры','C':'Дообучение готовой структуры'}[mode]
                add(f'{scheme}-{key}-{mode}', path, title+' · '+iris(key)+' · '+scheme,
                    'Пересчёт начальной структуры отключён. '+('Структурные изменения при проверке недопустимы.' if mode=='B' else 'Время обучения учитывается отдельно от проверки.'),
                    scheme.lower(), {'A':'unit','B':'check','C':'continue'}[mode], [values], target=key)
        for mode, name in zip('2345', ['Поправка длины +1','Расчёт числа синапсов','Поправка +1 и расчёт числа синапсов','Дискретный расчёт длины и числа синапсов']):
            f = fix[key,mode]
            add('RC-'+key+'-'+mode, ap/'FixedRC'/key/mode, name+' · '+iris(key),
                'Фиксированы параметры мембраны и синапсов. Загружается готовая начальная структура, встроенный пересчёт выключен.',
                'fixed', 'continue', [ref('control','Расчёт с фиксированными параметрами мембраны','Вариант '+mode+', повтор 1.',
                  D=json.loads(f['D']), S=json.loads(f['S']), seconds=float(f['model_s']), steps=int(f['total']),
                  effective=int(f['effective']),tail=int(f['tail']),max_ms=float(f['max_ms']),error_pct=float(f['error_pct']))], target=key)
        for mode, name in [('A','Классическое обучение'),('B','Только встроенный расчёт'),('C','Расчёт и дообучение'),('DS','Заданы длины и синапсы')]:
            refs = []
            if mode!='DS':
                row = val[key]
                values = {k:row[mode+'_'+k] for k in ('D','S','train_s','iterations')}
                if all(values.values()):
                    refs.append(ref('control','Контрольный расчёт', 'Контроль после исправлений интеграции.',
                                    D=json.loads(values['D']),S=json.loads(values['S']),seconds=float(values['train_s']),steps=int(values['iterations'])))
            add('Audit-'+key+'-'+mode,ap/'Comparison'/key/mode,name+' · '+iris(key),
                'Исследовательская серия аудита. При изменении физических параметров вывод об ускорении требует отдельного контроля.',
                'preset',dict(A='unit', B='presetOnly', C='preset', DS='continue')[mode], refs, target=key)


def legacy():
    for parent, prefix in [('StructTrainClassic','Classic'),('SpikeSamples/StructTrain','Spike')]:
        for engine in ('learner','trainer'):
            add(prefix+'-'+engine,configs/parent/'Prepared'/engine,'Исходный шаблон · '+engine.title()+' · '+prefix,
                'Начальное состояние взято непосредственно из подготовленной конфигурации. Первый паттерн сверяется с данными модели.',
                'cold','unit')
    add('native-relearning',configs/'StructTrainClassic/Prepared/native_relearning','Переобучение из сохранённого состояния',
        'Архив содержит округлённые задержки. Для работы сохраняется фактическая точность файла.','additional','continue')
    for key, title, section in [('StructTrain/SpikeTrainer','Историческое обучение нейрона','cold'),
                                ('StructTrain/SpikeAnsTrainer','Спайковая сеть с ответами','spike'),
                                ('StructTrain/XOR','Исключающее ИЛИ','multiclass'),
                                ('Classifier/SpikeIrisClassifier','Архивный классификатор Iris','spike')]:
        if key.endswith('/XOR'):
            title += ' · исправленная схема'
        card = add('Legacy-'+key.split('/')[-1],configs/'SpikeSamples'/key,title,
            'Сохранена структура демонстрационной схемы. Состав входов и состояние определяются файлом модели.',
            section,'existing')
        if key.endswith('/XOR'):
            xml = (configs/'SpikeSamples'/key/'Model_00.xml').read_text(encoding='utf8')
            links = ET.fromstring(xml).find('./Model/Links')
            assert len(links)==int(links.attrib['Size'])==78
            missing = 'Classifier.OrNeuron1.Soma1.InhSynapse1'
            item = next(x for x in links if x.findtext('Item')==missing)
            assert item.findtext('Connector')=='Classifier.OrNeuron1.Soma1.InhChannel'
            assert len(item)==2 and xml.count(missing)==1
            at=xml.index(missing)
            start=xml.rindex('<elem ',0,at)
            stop=xml.index('</elem>',at)+len('</elem>')
            card['omitLink']=xml[start:stop]
            card['variant']='У единственного класса нет латерального торможения от других классов. В рабочей копии исключена ссылка на отсутствующий тормозный синапс выходного нейрона. Сохраняются оба прототипа, два входа и их связи.'
        if key.endswith('/SpikeTrainer'):
            card['variant']='Здесь сохранена одна входная ветвь. Можно измерить отклик готовой структуры и проверить сохранение параметров. Для синхронизации нужны информационный и калибровочный входы.'



def reproductions():
    folder = destination/'Profiles'
    mean = next(row for row in cards if row['name']=='iris-mean')
    for f in ('Parameters_00.xml','Model_00.xml'):
        original = ET.parse(ap/'iris-mean'/f)
        for k in range(5,23):
            node = original.find(f'.//Dendrite1_12/Components/ExcSynapse{k}/Parameters/Activity')
            assert node.text=='1'
            node.text='0'
        assert ET.tostring(original.getroot())==ET.tostring(ET.parse(folder/'Mean4'/f).getroot())
    add('replay-mean', folder/'Mean4', 'Средний паттерн · контроль старой загрузки (Mean4)',
        'Синапсы 5–22 первого дендрита явно выключены. Нейрон пропускает оба исходных примера. '
        'Этот вариант воспроизводит дефект старой загрузки для сравнения с исправленной моделью. Обучение и перестройка исключены.',
        'mean recognition','epochs',mean['references'],recorded=mean['recorded'],protocol=1,limit=101,
        stages=1,target='mean',reconstruction='activity')
    add('replay-2022-mean',folder/'Mean2022','Средний паттерн · реконструкция 2022 года',
        'Расчёт по времени пиков дал длины 12 16 11 12 1 и числа синапсов 22 27 21 22 1. Входы сдвинуты на время передачи. '
        'Для среднего паттерна доступны только суммарные результаты авторов. Вектора ответов в архиве нет.',
        'mean recognition','epochs',[
            ref('paper','Публикация 2022 года · таблица 1','Средний паттерн.',errors=20),
            ref('control','Архивные данные','98 % срабатываний в классе и 19 % вне класса.',errors=20,fp=19,fn=1)],
        protocol=1,limit=101,stages=1,target='mean',reconstruction='timing')
    source=next(row for row in cards if row['name']=='epoch-51-61')
    for i,record in enumerate(source['authorStages'],1):
        path=folder/f'Stage{i:02}'
        model=ET.parse(path/'Model_00.xml')
        for tag,key in [('DendriteLength','D'),('NumSynapse','S')]:
            assert list(map(int,model.find('.//'+tag).text.split()))==record[key]
        bits=list(map(int,record['bits']))
        fp=sum(bits[:50]+bits[100:])
        fn=50-sum(bits[50:100])
        add(f'replay-stage-{i:02}',path,f'Структура после этапа {i} · распознавание',
            'Длины и числа синапсов взяты из авторского протокола. Современная модель начинает с нулевого времени. '
            'Сопоставление со 150 архивными ответами показывает, достаточно ли размеров структуры для повторения результата.',
            'snapshots','epochs',[
                ref('paper','Публикация 2022 года · таблица 1',f'Этап {i}.',errors=fp+fn),
                ref('control','Архивные данные','Индивидуальные решения авторов.',errors=fp+fn,fp=fp,fn=fn)],
            recorded=[record],protocol=1,limit=101,stages=1,target='51',sourceStage=i,reconstruction='shape')
        assert digest(path/'input_data.txt')==digest(ap/'iris-mean/input_data.txt')
        timing=folder/f'Lag{i:02}'
        assert digest(path/'Model_00.xml')==digest(timing/'Model_00.xml')
        add(f'replay-lag-{i:02}', timing, f'Этап {i} · реконструкция времени передачи',
            'Те же длины и числа синапсов. Стимулы учитывают дополнительный такт на сегмент, округление задержек до четырёх знаков и окно 1333 такта. '
            'Сопоставление проверяет достаточность гипотезы для повторения решений. Это реконструкция входов, а не оригинальная программа.',
            'snapshots','epochs',cards[-1]['references'],recorded=[record],protocol=1,limit=101,
            stages=1,target='51',sourceStage=i,reconstruction='timing')


def build():
    svg = history()
    demos()
    historical_inputs()
    presets()
    legacy()
    reproductions()
    manifest = load(configs/'StructTrainClassic/Prepared/manifest.json')
    iris_rows = [{k:row[k] for k in ('id','class','pattern')} for row in manifest['dataset']]
    assert len(iris_rows)==150
    for card in cards:
        for record in card.get('panel',[]):
            source=iris_rows[int(record['id'])-1]
            assert str(source['class'])==record['label']
            record['pattern']=source['pattern']
    assert len(cards)==len({row['name'] for row in cards})
    assert all(topic['models'] for topic in topics)
    for paper in publications:
        assert set(paper['experiments'])<=set(index)
    for card in cards:
        target = card.get('target')
        if not target or card['action']=='epochs':
            continue
        xml = ET.parse(configs/Path(card['path']).parent/'Parameters_00.xml')
        pattern = [float(t) for t in xml.find('.//InputPattern').text.split()]
        expected = iris_rows[int(target)-1]['pattern'] if target!='mean' else [
            (a+b)/2 for a,b in zip(iris_rows[50]['pattern'],iris_rows[60]['pattern'])]
        assert len(pattern)==len(expected) and max(abs(a-b) for a,b in zip(pattern,expected))<1e-12,(card['name'],pattern,expected)
    # Preserve the published configuration numbers of the original catalogue.
    cards.sort(key=lambda r:r.get('fromUnit',False))
    for number,card in enumerate(cards,1):
        card['number']=number
        card['presentationVersion']=2
    for topic_id,preferred in [('epochs','Iris2022'),('mean','IrisMean2022')]:
        ids=index[topic_id]['models']
        ids.insert(0,ids.pop(ids.index(preferred)))
    registry = dict(version=1, withResults=True, identifierWidth=18, sections=sections, publications=publications,
                    articles=topics, projects=cards, bibliography=site, metrics=fields,
                    models=sorted({x['model'] for x in cards}), iris=iris_rows)
    # Include the Markdown actually displayed by both the browser and the
    # workspace, not only the data used to create the catalogue cards.
    restricted = source_surnames | {'головнин', 'еременк', 'ерёменк', 'eremenko', 'golovnin',
                                    'korsakov', 'astapov', 'bakhshiev', 'isakov', 'gundelakh', 'stankevich'}
    def check_labels(text, origin):
        text = text.casefold()
        for surname in restricted:
            assert surname not in text, (origin, surname)
    check_labels(json.dumps(registry, ensure_ascii=False) + svg, 'catalogue')
    for card in cards:
        description = (configs/card['path']).parent/'README.md'
        if description.is_file():
            check_labels(description.read_text(encoding="utf-8-sig"), description)
        for ref_item in card['references']:
            assert not any(ext in ref_item['source'] for ext in ('.csv', '.json', '.txt', 'ВКР'))
    return {'catalog.json':json.dumps(registry,ensure_ascii=False,indent=1)+'\n', 'epochs.svg':svg+'\n'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    for name,value in build().items():
        path=destination/name
        if args.check:
            assert path.read_text(encoding='utf-8')==value,path
        else:
            destination.mkdir(parents=True,exist_ok=True)
            path.write_text(value,encoding='utf-8',newline='\n')
    print(f'{len(publications)} publications, {len(topics)} topics, {len(cards)} variants')
