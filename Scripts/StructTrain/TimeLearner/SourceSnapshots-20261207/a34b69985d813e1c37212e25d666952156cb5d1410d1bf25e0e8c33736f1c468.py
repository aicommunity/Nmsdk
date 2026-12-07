from pathlib import Path
import hashlib,json,shutil
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
S=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7'
D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-02-revision7-authoring-a1')
V=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-29-revision6-agent-draft')
B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-revision7-preparation-a1/additional-panel-LT-r2')
def load(p):return json.loads(Path(p).read_bytes())
def card(root,p,canonical=False):
    raw=p.read_bytes()
    if canonical:raw=raw.decode('utf8').replace('\r\n','\n').encode('utf8')
    v=dict(path=p.relative_to(root).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    if canonical:v['text_newlines']='LF'
    return v
def write(p,v):
    assert not p.exists(),p
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def copy_checked(source,target,record):
    raw=source.read_bytes();assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['sha256'],source
    if target.exists():assert target.read_bytes()==raw,target
    else:
        with target.open('xb')as f:f.write(raw)
    return card(D,target)
archive={r['target']:r['reference']for r in load(R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision6/archive-inputs.json')['figures']}
targets={'pattern':'figures/pattern-four-pulses.png','Classic':'figures/classic-single-stream.png','Branch':'figures/branch-single-stream.png','probe':'figures/probe-lifecycle.png','learning':'new-diagrams-v2/training-overview.png','resistance':'figures/resistance-logarithmic-division.png','implementation':'figures/implementation-classes.png'}
cards={k:copy_checked(V/relative,D/'assets'/(k+'.png'),archive[relative])for k,relative in targets.items()}
branch_rows={r['id']:r for r in load(B/'manifest.json')['figures']}
for i in range(8):
    row=branch_rows['branch-new-foils-'+str(i)];source=next(r for r in row['positive_full_view']['files']if r['name'].endswith('.png'))
    copy_checked(B/source['name'],D/'assets'/('branch-lt-'+str(i)+'.png'),source)
descriptions={
 'pattern':('На рисунке {figure:pattern} обозначены моменты подачи четырёх импульсов, три межимпульсных интервала и полная длительность паттерна. Эта схема задаёт обозначения; она не является измеренной реакцией нейрона.','Обозначения паттерна из четырёх импульсов','Изменение хотя бы одного межимпульсного интервала меняет временной рисунок. Общая длительность сама по себе не определяет паттерн.'),
 'probe':('На рисунке {figure:probe} измерение разделено на подготовку модели, расчёт её штатным планировщиком и обработку законченного окна. Параметры изменяются до первого импульса следующей пробы.','Подготовка и завершение измерительной пробы','Незавершённое окно не подтверждает максимум. Изменение структуры или параметров требует нового измерения затронутого отклика.'),
 'learning':('На рисунке {figure:learning} раскрыта последовательность захвата исходных амплитуд, выбора входа, измерения кандидата и проверки всех входов после локального поиска. Выход из поиска и выполнение исходных допусков показаны раздельно.','Последовательность измерений и изменения модели','Локально подходящая настройка ещё не устанавливает сохранность остальных откликов. Решение о выполнении условий принимается по свежей совместной проверке.'),
 'resistance':('На рисунке {figure:resistance} сопротивления расположены в логарифмической шкале. Равное деление интервала иллюстрирует частный случай одинаковых по модулю противоположных ошибок; общий вес определяется приведёнными формулами.','Выбор сопротивления в логарифмической шкале','Геометрическое среднее не является обязательным следующим кандидатом. Измеренные ошибки задают вес, ограниченный допустимой внутренней частью проверенного интервала.'),
 'implementation':('На рисунке {figure:implementation} UML-диаграмма распределяет обязанности между компонентом нейрона, контроллером поиска, измерителем и средствами сохранения состояния. Вычисление дочерних компонентов остаётся обязанностью штатного планировщика.','Обязанности компонентов обучения','Разделение обязанностей позволяет проверять поиск по законченным наблюдениям и переносить полную модель, не принимая копирование отдельных полей за восстановление всего состояния.')}
bibliography=[
 'Реализация структурного обучения PulseLib, commit 0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8: Core/TimeLearner, NNeuronTimeLearner и NNeuronTimeLearnerBranch. Математические объяснения составлены по фактической реализации; схемы поясняют её действия.',
 'Rdk, commit 33e9b664306b49ad93d2fd7886c249f1026407fa: UContainer, UModule, storage и штатный порядок Build, Init, Reset, Calculate.',
 'Classic/Rs, профиль Tau Cquarter, материалы01.12.2026: каталоги M40-ClassicRs-TauCquarter-24-primary-and-gallery-20261201 и дополнительной матрицы отрицательных паттернов во внешнем Nmsdk-StructTrainExpArchive. Сводка32 условий от02.12.2026 — ClassicRsQuarterCadence32Complete-20261202.json; независимое чтение первичных трасс этого блока ещё не завершено.',
 'Branch/Rs, профиль Cquarter: каталоги Jump12-BranchRs-actual-DATA-predeclared-M4-480ms-panel-20261201-primary и сбалансированных короткой/длинной16-серий во внешнем Nmsdk-StructTrainExpArchive; BranchRsBalancedCadenceComparison-20261202.ru.md.',
 'Classic/Ns: ClassicNsEffectiveParameters-20261201.json и каталог Worker4-ClassicNs-Cpair-48-complete-primary-20261201.json во внешнем Nmsdk-StructTrainExpArchive. Полное независимое чтение и рисунки48 реакций остаются в работе.',
 'Branch/Ns: BranchNsCapacityPairRecognition-20261201.json и BranchNsQuarterCadence32Complete-20261202.json. Сведения о завершении, параметрах и классификации; полный архив/независимое чтение и рисунки соответствующих серий ещё не приняты.',
 'Реестр работающих семейств AlgorithmDescriptionEvidenceReview-20261122.json и материалы шестой редакции описаний алгоритмов. Двухимпульсные контроли и исторические примеры сохраняют собственные условия и версию измерителя.',
 'Исторический Phase A: августовские наблюдения4/8–6/8 и сохранённый replay6/8 в исходных условиях. Отчёт SelectivityPhaseA/REPORT.md и реестр истории TimeLearner; перестановки и увеличение интервала тогда не проверялись.'
]
common_chapters=[('Введение','Introduction',True),('Модель и постановка задачи','ModelAndProblem',False)]
for topology in ['Classic','Branch']:
    figures={key:dict(file=cards[key],before=a,caption=b,after=c,source=None,maximum_height_mm=175)for key,(a,b,c)in descriptions.items()}
    isclassic=topology=='Classic'
    figures['topology']=dict(file=cards[topology],before=('На рисунке {figure:topology} одна внешняя пачка подаётся на все независимые кончики дендритов. Номер обучаемого пути определяет закреплённый импульс и измеряемый участок сомы.'if isclassic else'На рисунке {figure:topology} показаны общий кабель и разные точки подключения входов. При обучении выбирается активная точка, а генератор продолжает выдавать полную пачку.'),caption=('Независимые пути с общей подачей пачки'if isclassic else'Общая ветвь с несколькими точками подключения'),after=('Длины путей настраиваются отдельно, но оценка закреплённого импульса проводится в присутствии штатной пачки.'if isclassic else'Изменение общего участка влияет на несколько откликов. Совпадающие точки подключения могут означать одну общую физическую группу синапсов.'),source=None,maximum_height_mm=175)
    plates=['# Временные реакции на все паттерны','', 'Оранжевые отметки задают фактические времена входных импульсов. Синие кривые показывают записанный потенциал; красные пунктирные линии обозначают фактические выходные события. Высота входных отметок условна и не сравнивается с амплитудой потенциала. Для сигнала решения отдельно нанесён фиксированный порог.','', 'Показано полное окно наблюдения с общей положительной шкалой внутри набора. Глубокий отрицательный возврат после выхода доступен на полных исходных графиках и в первичных данных. Увеличение положительной области не меняет времена событий и не означает пересчёта классификации.','']
    for i in range(8):
        ident=('classic-rs-'if isclassic else'branch-new-foils-')+str(i);raw=load(D/'primary'/(ident+'.json'));target=raw['label']=='target';label='целевой'if target else'отвлекающий';isi='; '.join(format(v*1000,'.6g')for v in raw['pattern_isi'][1:]);source=3 if isclassic else 4
        plates+=['## Паттерн '+str(i+1)+': '+label+', интервалы '+isi+' мс','']
        soma=(D/'assets'/('classic-rs-full-'+str(i)+'.png'))if isclassic else(D/'branch-rs-Soma-ru-r1'/(ident+'-positive-full.png'))
        lt=(D/'classic-rs-LT-ru-r2'/(ident+'-positive-full.png'))if isclassic else(D/'assets'/('branch-lt-'+str(i)+'.png'))
        count=len(raw['samples'][0]['soma']);peaks=[]
        for channel in range(count):
            sample=max(raw['samples'],key=lambda x:x['soma'][channel]);peaks.append(str(channel+1)+': '+format((sample['time']-raw['stimulus_onset'])*1000,'.6g')+' мс')
        for kind,path in [('soma',soma),('lt',lt)]:
            fid=kind+'-'+str(i);plates+=[':::figure '+fid,'']
            if kind=='soma':
                before='На рисунке {figure:'+fid+'} приведены потенциалы '+('четырёх участков сомы'if isclassic else'выхода сомы')+' при предъявлении '+label+'го паттерна с интервалами '+isi+' мс. Входные отметки наложены на ту же временную ось.'
                after='Времена первых глобальных максимумов показанных каналов относительно первого входа: '+', '.join(peaks)+'. Это характеристики полной реакции при распознавании; они не являются назначением пиков закреплённым импульсам при обучении.'
                caption='Потенциал'+('ы участков'if isclassic else'')+' сомы, паттерн '+str(i+1)
            else:
                before='На рисунке {figure:'+fid+'} показан записанный сигнал решения LT-зоны для того же паттерна, его фиксированный порог и реальные выходные события. Несколько максимумов сомы сами по себе не означают несколько решений.'
                times=[(v-raw['stimulus_times'][-1])*1000 for v in raw['spike_times']]
                after=('Выходных событий нет; отвлекающий паттерн отвергнут.'if not times else'Выходные события относительно последнего входного импульса: '+', '.join(format(v,'.6g')+' мс'for v in times)+'. Их времена позволяют отделить ранний ответ от ответа после завершения пачки.')
                caption='Сигнал решения и порог, паттерн '+str(i+1)
            figures[fid]=dict(file=card(D,path),before=before,caption=caption,after=after,source=source,maximum_height_mm=(200 if isclassic and kind=='soma'else 110))
    (S/(topology+'Plates.ru.md')).write_text('\n'.join(plates)+'\n','utf8')
    figures_path=S/('figures-'+topology+'.json');write(figures_path,dict(kind='timelearner_algorithm_report_figures',schema_version=1,figures=figures,new_measurements=False,visually_reviewed=False))
    chapters=common_chapters+[(('Независимые дендритные пути'if isclassic else'Обучение нейрона с общей ветвью'),topology+'Topology',False),('Измерение закреплённого отклика','AssignedMeasurement',False),('Ограниченный поиск структуры и параметров','BoundedLearning',False),('Распознавание и план экспериментов','RecognitionAndExperimentDesign',False),('Измеренные результаты',topology+'Results',False),('Временные реакции на все паттерны',topology+'Plates',False),('Программная реализация и воспроизведение','ImplementationAndReproducibility',False),('Заключение',topology+'Conclusion',True)]
    recipe=dict(kind='timelearner_algorithm_docx_v7_recipe',schema_version=1,topology=topology,title=('Структурно-параметрическое обучение нейрона с независимыми дендритными путями'if isclassic else'Структурно-параметрическое обучение нейрона с общей ветвью'),subject='Модель, семейства алгоритмов, измерения и результаты распознавания',science_as_of='Состояние результатов на 2 декабря 2026 года',format_profile=card(R,S.parent/'gost-next-edition-profile.json',True),runtime_lock=card(R,S/'document-runtime-lock.json'),formulas=card(R,S/'equations.json'),figures=card(R,figures_path),chapters=[dict(title=t,file=card(R,S/(stem+'.ru.md')),structural=s)for t,stem,s in chapters],bibliography=bibliography,remaining_scientific_work=['Независимое чтение и полные временные иллюстрации результатов Ns.','Полный исторический реестр семейств и матрица режимов ещё не закрыты.','Включение сопоставленных коротких/длинных Branch-иллюстраций в основной разбор.','Сквозная проверка математического описания и всех режимов по реализации.','Обновление полей Word, отрисовка и визуальная проверка каждой страницы, приёмка оформления.'],released=False)
    write(S/('recipe-'+topology+'.json'),recipe);print(topology,len(chapters),'chapters',len(figures),'figures')
