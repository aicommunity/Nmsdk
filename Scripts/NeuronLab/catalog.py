"""Build the offline catalogue. The application does not need these Python modules."""
from worker import *
import struct,zlib
from lxml import etree as xml
# id | section | projects | interval, ms | title | mechanism and evidence | follow-up
topics="""72|0|Fig5 IaFComparison IaFMidpoint|105 200|Что происходит после первого разряда?|Рис. 5, 2022. У IaF происходит сброс потенциала, у CSNM действует обратная связь. В Fig5 при 8 кГц входы приходят около 100 и 300 мс. Максимумы восстановления в выбранном интервале около −0,06524 и −0,06338 в условных единицах. Считайте задержки от фактического фронта.|Сопоставьте режимы интегрирования. В IaFMidpoint отключите UseMidpointCurrent и сравните сдвиг на один шаг.
106|0|Fig6_S1 Fig6_S2 Fig6_S3 Fig6_S4 SingleComparison|100 200|Размер сомы и амплитуда ответа|Рис. 6, 2022. В каждой из четырёх групп зафиксирован размер сомы и изменяется удаление синапса. Сопоставьте 16 максимумов относительно одного уровня покоя. Разные размеры меняют распределение заряда.|Постройте карту амплитуд по Ns и Nd. Не меняйте Gain между точками.
74|2|Fig7_K1 Fig7_K6|100 200|Сколько дают дополнительные синапсы?|Рис. 7, 2022. Вход общий для десяти вариантов. Сравните прибавку максимума при переходе от одного синапса к двум и от девяти к десяти. Изменение движущей силы тока ограничивает суммацию.|Измените сопротивление синапсов и сравните наклон зависимости.
73|0|Fig8_S1 Fig8_S2 CSNMMethods|100 200|Как длина дендрита изменяет задержку?|Рис. 8, 2022. Удаление входа меняет время достижения порога. Отсутствие разряда при подпороговом ответе не означает нулевую задержку.|Сравните моменты первых событий при Ns=1 и Ns=2. Повторите на более частой сетке.
84|1|N01Branch N01Nonlinear|0 1000|Ветвление и нелинейный ионный механизм|Сопоставление Small1 с рис. 9 работы 2009 года. Вклад длинной и короткой ветвей сходится в общем участке. Для каталога N01 имеется неоднозначность библиографической привязки. Оценивайте отдельно количество и положение разрядов.|Измените один вход и рассмотрите участок слияния ветвей.
88|1|N02Tree|480 750|Как суммируются четыре входа?|Рис. 7, 2012. Четыре импульса разделены 50 мс. Сравните потенциал до инерционного звена Spaced.Output и после него Spaced.GeneratorTrace, затем с NSpaced.LTZone.OutputPotential. Здесь показан один из вариантов рисунка.|Поставьте все четыре Delay равными 0,5 с. Сравните максимум и время его достижения.
110|1|CableNeuronMulti CableNeuronMulti_Lengths|0 30|Как проходит возбуждение вдоль кабеля?|В разностной модели важна передача состояния между тактами. Наблюдается последний внутренний узел при фиксированной правой границе. Число узлов кабеля и число сегментов CSNM измеряют разные свойства. Штатный пример и контроль 200 мкм имеют разные условия.|Сравните ContinuousCable при 8 кГц и длине 200 мкм. Повторите при меньшем dx и проверьте координату измерения.
107|2|Fig5|100 200|Пресинаптическое торможение и усиление|Варианты статьи 2022 года различаются двумя факторами. C2 использует Gain=0,3 без торможения, C3 использует Gain=1 с торможением. Штатный Fig5 даёт исходную запись 8 кГц. Для специального сравнения нужна сетка 64 кГц.|Запустите дополнительные C2 и C3. Затем поменяйте только Gain для разделения эффектов.
83|2|N03Capacity SlowComparison|0 10000|Временная суммация возбуждения|Рис. 4, 2012. Семь входных импульсов формируют отдельные ответы либо длительную деполяризацию. Сопоставьте две ёмкости при общем входе и неизменных временах стимулов.|Измените период стимуляции. Найдите интервал, при котором потенциал не успевает восстановиться.
85|3|N02Inputs N02Electric|180 450|Химическая или электрическая передача?|Опыт N02, 2012. Химический вход проходит через синапс. Электрический связан с ионными вкладами. В паре измеряйте задержку приёмника относительно реакции первой клетки.|Сравните возбуждение дендрита и сомы. Сохраните одинаковыми фактические входы.
87|3|N02Rate|0 1000|Частотная характеристика|FFCharacteristic и FFCharacteristicBySize, 2012. В сохранённой конфигурации проверена точка 20 Гц. Один запуск не описывает всю зависимость. Фронты и частота зависят от границ окна.|Выполните серию по частоте и измерьте частоту выхода двумя способами.
86|4|N02Size|0 700|Размер сомы и число разрядов в пачке|Рис. 5, 2012. При общем входе сравните задержку и число фронтов в пачке для разных размеров сомы. Сопоставьте одиночное воздействие с короткой последовательностью.|Сократите стимуляцию до одного импульса и проверьте сохранение пачки.
89|4|N02Pace|0 1000|Как возникает пейсмекерная активность?|Рис. 9, 2012. При отсутствии внешнего стимула перезаряд охватывает несколько участков мембраны. После переходного процесса сравните периоды устойчивых разрядов.|Изменяйте глубину обратной связи при постоянной длине дендрита.
90|4|N02Multi|0 992|Переключение состояний мембраны|Рис. 11, 2012. Два взаимосвязанных участка поддерживают возбуждение после окончания воздействия. Рассмотрите остаточный потенциал, прекращение и восстановление активности.|Сдвиньте второй импульс и сравните время переключения.
91|5|N02Six N02Long|0 992|Колебания в кольце из двух нейронов|Рис. 15, 2012. После одного входного импульса активность поддерживается взаимным возбуждением. Сравните последовательности A и B, интервалы внутри пачек и между ними. Для архива первые 32000 шагов занимают 992 мс.|Разорвите одну обратную связь в копии. Определите, исчезает ли устойчивая активность.
108|5|N05Return N05Profile N05Edges|150 1000|Мотонейрон и клетка Реншоу|Рис. 8–10, 2015. Возвратное торможение изменяет состав пачки. N05Profile воспроизводит механизм частично. Не смешивайте штатную сетку 8 кГц с вариантами K1 и K2 при 64 кГц.|Проследите первое возбуждение клетки Реншоу и следующий разряд мотонейрона. Сравните K1 и K2.
109|6|SingleComparison|100 200|Стационарные и переходные характеристики|В работе 2015 года ионные механизмы могут давать одинаковые установившиеся значения при разных переходных процессах. Для количественного разбора используйте приложенную таблицу Stationary. SingleComparison иллюстрирует переходный процесс отдельно.|Измените отношение сопротивлений. Сравните установившееся значение и время нарастания.
111|6|N05Edges|150 1000|Как сопоставить две последовательности событий?|Временной анализ N05. Сравните число разрядов за интервал и обратную величину среднего межимпульсного интервала. Длительности требуют двух фронтов. Для сопоставления начала событий используйте окно ±0,25 мс.|Сузьте окно до границы пачки. Проверьте, как меняются обе частоты и число непарных событий."""
sections=['Одиночный нейрон','Распространение возбуждения','Синаптическая передача','Импульсные потоки','Режимы активности','Взаимодействующие нейроны','Методы исследования','Исторические реализации']
def lessons():
    for line in topics.splitlines():
        id,g,models,limits,title,text,task=line.split('|')
        yield dict(id=id,group=int(g),models=models.split(),window=list(map(int,limits.split())),title=title,text=text,task=task,
                   url=f'https://neuromodeler.ru/index.php?Itemid=676&id={id}&lang=ru&option=com_content&view=article')
def store(name,meta,arrays):
    # Same row layout as the worker, compressed in Qt's qCompress format.
    raw=np.column_stack(list(arrays.values())).astype('<f8').tobytes()
    meta.update(columns=list(arrays),rows=len(next(iter(arrays.values()))))
    f=lab/'References'/name
    f.parent.mkdir(parents=True,exist_ok=True)
    f.with_suffix('.dat').write_bytes(struct.pack('>I',len(raw))+zlib.compress(raw,9))
    f.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
def companions(name):
    # Retain variable-step times and raw event levels.
    sources={
        'Fig5':('001-A-0',{'IaF.Output[0]':'b00529p001','CSNM.Output[0]':'b00009p002'}),
        'N02Tree':('009-A-0',{'Spaced.Output[0]':'b00002p003'}),
        'N02Six':('012-A-0',{'SixA.Signal':'b00009p001','SixB.Signal':'b00010p001'}),
        'N02Long':('012-A-0',{'LongA.Signal':'b00001p001','LongB.Signal':'b00002p001'})}
    for line in csvrows(audit/'Results/N05-Saved/Comparison.csv'):
        if line['left']=='MATLAB':
            sources[line['project']]=(line['series'],{'Motor.Signal':'b00004p001','Renshaw.Signal':'b00002p001'})
    if name not in sources:return {}
    series,mapping=sources[name]
    folder=audit/'MATLAB/Direct'
    ports={r['key']:r for r in csvrows(folder/'Ports'/series[:3]/'ports.csv')}
    data={};props={}
    for col,key in mapping.items():
        path=folder/'Signals'/series/(key+'.csv.gz')
        x=np.loadtxt(path,delimiter=',')
        assert x.shape[1]==2 and np.all(np.diff(x[:,0])>0)
        if not data:
            data['t0']=np.r_[x[0,0],x[:-1,0]]
            data['t1']=x[:,0]
        np.testing.assert_array_equal(x[:,0],data['t1'])
        data[col]=x[:,1]
        props[col]=dict(ports[key],sha=hashlib.sha256(path.read_bytes()).hexdigest())
    # hz is only used for playback speed. Recorded times are authoritative.
    store(name+'-sim',dict(kind='Simulink · '+series,hz=(len(x)-1)/x[-1,0],irregular=True,ports=props,version=1),data)
    return dict(series=series,ports=props)
def make(base):
    records=[]
    for ini in files():
        folder=ini.parent
        name=folder.name
        rel=folder.relative_to(samples).as_posix()
        readme=(folder/'README.md').read_text(encoding='utf-8-sig')
        models=next(f for f in folder.glob('*.xml') if f.name.lower().startswith('model'))
        tree=xml.fromstring(models.read_bytes(),xml.XMLParser(encoding='windows-1251'))
        classes={e.tag:e.get('Class') for e in tree[0].find('Components')}
        hz=frequency(ini)
        rec=clocks.get(rel)
        duration=float(rec['duration_s']) if rec else .2
        ids=[t['id'] for t in lessons() if name in t['models']]
        record=dict(name=name,path=rel+'/'+ini.name,title=readme.splitlines()[0].lstrip('# '),topics=ids,
                    classes=classes,hz=hz,seconds=duration,source=hashlib.sha256(models.read_bytes()).hexdigest(),
                    kind='archive' if rec else 'current',group=1 if rel.startswith('CableModel/') else 7)
        meta=dict(hz=hz,version=1,components=classes,kind=record['kind'])
        if rec:
            ref=audit/'Reference-Neuron/Signals'/(name+'.npz')
            assert hashlib.sha256(ref.read_bytes()).hexdigest()==rec['npz_sha256']
            meta['sha']=rec['npz_sha256']
            with np.load(ref) as f:
                t=f['tick_clock'][:,1]
                cols={'t0':t,'t1':t+float(rec['clock_step_us'])*1e-6}
                for key in f.files:
                    if key=='tick_clock':continue
                    y=f[key].reshape(len(t),-1)
                    for i in range(y.shape[1]):cols[key+(f'[{i}]' if y.shape[1]>1 else '')]=y[:,i]
                store(name,meta,cols)
            record.update(fixed=int(rec['fixed_ticks']),ticks=len(t))
        elif (base/rel/'0/trace.json').exists():
            location=base/rel/'0'
            for fix in sys.argv[2:]:
                alt=Path(fix)/rel/'0'
                if (alt/'trace.json').exists():location=alt
            source=json.loads((location/'trace.json').read_bytes())
            cols=source['columns']
            data=np.fromfile(location/'trace.bin','<f8').reshape(-1,len(cols))
            meta.update(build=source['build'],components=source['components'])
            store(name,meta,dict(zip(cols,data.T)))
        record['companion']=companions(name)
        record['pairs']=[r for r in csvrows(audit/'Verified-Map.csv') if r['project']==rel]
        record['paper']=[r for r in csvrows(audit/'Results/Paper-Check.csv') if r['group']==name and int(r['Hz'])==hz]
        record['reconstruction']=name.startswith('NM-PN-') or name in ('CableModelTest','CableNeuronMulti_Lengths','CableNeuronParametersTest')
        header=json.loads((lab/'References'/(name+'.json')).read_bytes())
        raw=zlib.decompress((lab/'References'/(name+'.dat')).read_bytes()[4:])
        obs=np.frombuffer(raw,'<f8').reshape(-1,len(header['columns']))
        record['columns']=header['columns'][2:]
        record['interval']=[0,float(obs[-1,1])]
        record['ticks']=len(obs)
        record['criterion']='exact-float64-same-build'
        record['control_sha256']=hashlib.sha256(raw).hexdigest()
        record['settings']={e.tag:{v.tag:v.text for v in e.findall('Parameters/*') if v.tag in ('Ns','Nd','Nsyn','Delay','PulseLength','Frequency','Mode','ModelVariant','Amplitude','IntegrationMethod','Substeps')} for e in tree[0].find('Components')}
        records.append(record)
    assert len(records)==68 and len(list(lessons()))==18
    (lab/'catalog.json').write_text(json.dumps(dict(version=1,sections=sections,articles=list(lessons()),projects=records,papers=csvrows(audit/"Publications/Publications.csv")),indent=2,ensure_ascii=False),encoding='utf8')
    shutil.copyfile(audit/'Results/Stationary.csv',lab/'Stationary.csv')
if __name__=='__main__':make(Path(sys.argv[1]))
