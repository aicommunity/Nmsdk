from pathlib import Path
import collections, datetime, hashlib, json, re, subprocess, sys

R = Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
D = R / 'Docs/StructTrain/TimeLearner'
BASE = '1a841a5d169681a50c95bdd140ca675056d81e50'
sys.path.insert(0, str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record

def git(*args):
    return subprocess.check_output(['git', '-C', str(R), *args])

assert git('rev-parse', 'HEAD').decode().strip() == BASE

# These are existing accepted records, not newly executed tests. Each row
# names the particular contract being credited, including its limitations.
sources = {
 'PLAN': 'RefactoringPlan.ru.md',
 'BOUNDARY': 'CompletionBoundaryProposal-20261202.ru.md',
 'S1': 'Stage01Accepted-20261205.json',
 'PROPS': 'PropertyRequirementEvidenceAccepted-20261205.json',
 'HISTORY': 'Historical32DefectReconciliation-20261205.json',
 'PHASEA': 'HistoricalPhaseAAlgorithmIdentity-20261205.json',
 'COLD': 'HistoricalAugustColdStart.ru.md',
 'S2': 'Stage02-Validation.ru.md',
 'RUNTIME': 'Runtime.ru.md',
 'IDENTITY': 'ConditionIdentities.ru.md',
 'S3': 'Stage03-Validation.ru.md',
 'SCORER': 'IntegratedMetadataAndTemporalReportsVerification.json',
 'CONTRACTS': 'ReviewedContractCoverage-20261202.json',
 'AL': 'AlgorithmLifecycleAccepted-20261203.ru.md',
 'H1': 'MixedInhibitionAccepted-20261203.ru.md',
 'LIFECYCLE': 'NativeLifecycleDocumentation-2026-11-03.ru.md',
 'BOOL': 'LegacyLifecycleBoolAccepted-20261205.ru.md',
 'MODES': 'NeuronBuildModeCoverageAccepted-20261205.ru.md',
 'S6': 'Stage06-Progress.ru.md',
 'MODEL': 'NativeLearnedState.ru.md',
 'GROWTH': 'NativeLifecycleStorageRoundtrip49-20261202.ru.md',
 'REBUILD': 'PostTuneNativeRebuild.ru.md',
 'POST': 'PostTuneNativeModeAcceptance-20261130.ru.md',
 'PTPROPS': 'CalibrationPropertyCurrentReconciliation-20261205.json',
 'DOCS': 'CurrentContractDocumentationReconciliation-20261205.json',
 'S9': 'Stage09Accepted-20261205.json',
 'MATRIX': 'FinalScientificMatrixCredit-20261205.json',
 'PUB': 'PublisherCurrent38Primary-20261203.json',
 'PUBCONTRACT': 'GitClosurePublisher.ru.md',
 'MANAGED': 'PipelineConditionFullMatrixAcceptance.ru.md',
 'RECONCILE': 'ManagedPipelineReconciliation.ru.md',
 'MANAGEDREG': 'ManagedCoordinatorRegressionVerification.json',
 'OWNED40': 'OwnedNativeController40MaintainedVerification-20261109.json',
 'NESTED': 'NestedChildReceiptCollision-20261125.ru.md',
 'LIVE': 'ProcessLivenessAndRecognitionRecovery-20261125.ru.md',
 'LEASE': 'ClosedWorkerRecoveryVerification.json',
 'CONTAIN': 'ContainedRunnerVerification.json',
 'ARCHIVE': 'ExternalExperimentArchive.ru.md',
 'VISUAL': 'VisualTestReports.ru.md',
 'V7': 'AlgorithmReportsV7Accepted-20261205.json',
 'V7MATH': 'AlgorithmDescriptions/revision7/MathematicalAndFamilyReview-20261205.json',
 'V7BIB': 'AlgorithmDescriptions/revision7/BibliographicSources-Final-20261205.json',
 'FUTURE': 'PostPlanResearchBacklog.ru.md',
}
records = {}
for key, rel in sources.items():
    p = D / rel
    b = git('show', BASE + ':' + p.relative_to(R).as_posix())
    assert p.is_file(), p
    assert p.read_text('utf-8').replace('\r\n', '\n') == b.decode('utf-8').replace('\r\n', '\n'), rel
    records[key] = dict(repository='Root', commit=BASE,
        path=p.relative_to(R).as_posix(), git_blob=git('rev-parse', BASE + ':' + p.relative_to(R).as_posix()).decode().strip(),
        bytes=len(b), sha256=hashlib.sha256(b).hexdigest(),
        binding='exact_Git_blob; working_text_checked_with_explicit_LF_normalization')

rows = []
def add(stage, text, evidence, credit, *, status='credited_from_accepted_evidence'):
    seq = 1 + sum(r['stage'] == stage for r in rows)
    ids = evidence.split()
    assert ids and all(i in records for i in ids)
    def prose(s):
        # This formatting applies only to review prose, never file paths,
        # source identifiers, primary observations or their byte bindings.
        s = re.sub(r'(?<=[а-яё])(?=[A-Z0-9])|(?<=[A-Za-z0-9])(?=[А-Яа-яЁё])', ' ', s)
        s = re.sub(r'(?<=[,;])(?=\S)', ' ', s)
        replacements = {
            'собственныйисходный':'собственный исходный', 'реальныхкорпусныхcases':'реальных корпусных cases',
            'ссемействами':'с семействами', 'историческихпримеровсвязанысреальнымиусловиями':'исторических примеров связаны с реальными условиями',
            'нетзаявлениявсех':'нет заявления всех', 'сохранены':'сохранены', 'критерийнеподменёнсовременным':'критерий не подменён современным',
            'полногообученногосостоянияи':'полного обученного состояния и ', 'существующие':'существующие',
            'всембудущему':'всему будущему', 'будущемунаучномутексту':'будущему научному тексту', 'истильпубликаций':'и стиль публикаций',
            'непереписыватьстарыеизмерения':'не переписывать старые измерения', 'Новыеизданияиспользуют':'Новые издания используют',
            'вводятпонятия':'вводят понятия', 'конкретнообъясняютрисункиикраткиеподписи':'конкретно объясняют рисунки и краткие подписи',
            'профильразличаетнаучноеописаниеиинституциональныйполный':'профиль различает научное описание и институциональный полный',
            'профильныедокументы':'профильные документы', 'ипометитьстарую':'и пометить старую', 'исторической':'исторической',
            'Семантическаясверка':'Семантическая сверка ', 'ужеесть':'уже есть', 'финальныйсквознойсписокканоническихдокументовиещёустаревшиеоперативныеуказателинужнообновить':'финальный сквозной список канонических документов и ещё устаревшие оперативные указатели нужно обновить',
            'всёещёимеютустаревшиевводные':'всё ещё имеют устаревшие вводные', 'Заменитьтекущийвводныйсрез':'Заменить текущий вводный срез',
            'историческиеразделысохранить':'исторические разделы сохранить', 'завершениетребований':'завершение требований',
            'ивыполнитьфинальный':'и выполнить финальный', 'Последнийпринятыйсрез':'Последний принятый срез', 'синхронизированна':'синхронизирован на ',
            'Новаяведомостьпоканепринятаи':'Новая ведомость пока не принята и ', 'текущейцели':'текущей цели',
            'подготовитьотдельныйпландругихисторическихдлительностей':'подготовить отдельный план других исторических длительностей',
            'сверитьсисторией':'сверить с историей', 'Этоотдельноепродолжение':'Это отдельное продолжение',
            'неусловиезакрытиянынешнейматрицы':'не условие закрытия нынешней матрицы',
            'иотчётывнешне':'и отчёты внешне', 'толькоизмеренныестатусы':'только измеренные статусы',
            'отстроки':'от строки', 'шаблонного':'шаблонного', 'неполныхокон':'неполных окон',
            'независимо и визуально проверить читаемые temporals всехпаттернов':'независимо и визуально проверить читаемые временные графики всех паттернов',
            'индивидуальныегалереи':'индивидуальные галереи', 'всехпроб':'всех проб', 'выборочнаяявноописанная':'выборочная явно описанная',
            'Неутверждаетсяручнойпросмотркаждогоизтысяч':'Не утверждается ручной просмотр каждого из тысяч',
            'детерминированные дубли независимымиseeds ипересчитать':'детерминированные дубли независимыми seeds и пересчитать',
            'сохраняетсвоёимя':'сохраняет своё имя', 'новаяинвентаризация':'новая инвентаризация', 'Повтордляпроверкивоспроизводимостинеувеличиваетчислонезависимыхобучений':'Повтор для проверки воспроизводимости не увеличивает число независимых обучений',
            'необещаноодинаковоекачествo':'не обещано одинаковое качество', 'необещаноодинаковоекачестворазныхалгоритмов':'не обещано одинаковое качество разных алгоритмов',
            'предварительная':'предварительная', 'непринятакакфинальныйproof':'не принята как финальный proof', 'незаявлены':'не заявлены',
            'Фиксированные':'Фиксированные', 'адреснымиnativecases':'адресными native cases', 'Полныйдекартовпродуктнеявляетсяпринятойграницей':'Полный декартов продукт не является принятой границей',
            'дополнительныххолодныхслучая':'дополнительных холодных случая', 'отрицательные':'отрицательные',
            'Причинноевлияние':'Причинное влияние ', 'безпарногодоказательстванезаявлено':'без парного доказательства не заявлено',
            'историческийкритерий':'исторический критерий', 'модельный':'модельный',
            'синхронизируются':'синхронизируются', 'тяжёлыйpayloadauthoritativearchiveсо':'тяжёлый payload в authoritative archive со ',
            'Согласованнаяпоздняяполитикапозволяет':'Согласованная поздняя политика позволяет ', 'невозвращаетбинарникив':'не возвращает бинарники в ',
            'действительныестарые':'действительные старые', 'проверяютсяперед':'проверяются перед ',
            'сохранённыйreceiptнеперезаписывается':'сохранённый receipt не перезаписывается', 'успехGitиуспехнаукираздельны':'успех Git и успех науки раздельны',
            'Повторspecидемпотентен':'Повтор spec идемпотентен', 'не требуется намеренныйсбойживогоorigin':'не требуется намеренный сбой живого origin',
            'после чужогоboot':'после чужого boot', 'автоматическийrelease':'автоматический release', 'нет':'нет',
            'readback ипометить':'readback и пометить', 'положительный':'положительный',
        }
        for a,b in replacements.items():
            s=s.replace(a,b)
        return s
    rows.append(dict(ID=f'S{stage:02d}-{seq:02d}', stage=stage, requirement=prose(text),
        status=status, evidence=ids, reviewed_credit_and_limits=prose(credit)))

# Stage0 is additionally checked directly against the original merge graph.
add(0, 'Объединить исходные текущие ветки PulseLib, Bin и корня в develop без ff.', 'S1',
    'Прямо прочитаны два родителя merge Pulse4feda750, Bin24df8c83 и Root0e286161; исходные ветки входят вторыми родителями. Это исторические SHA после согласованной очистки корня, не новые merge.')
add(0, 'Зафиксировать различие исходных фактических HEAD и root-recorded gitlinks; устранить его отдельным baseline.', 'S1 PHASEA',
    'Первый root merge ещё содержит прежние gitlinks; согласованный baseline — следующий902b40ed. Нельзя приписывать согласованные ссылки самому0e286161.')
add(0, 'Сохранять точные gitlinks, branch hints develop и children-first --no-ff интеграцию принятых этапов.', 'PLAN S9 V7',
    'Последняя согласованная closure1a84/Pulse701/Bin74/Rdk33 опубликована; неизменяемые SDK имеют собственные версии. Финальная интеграция новой ведомости ещё требуется.')
add(0, 'Работать в отдельных ветках/деревьях и не менять runtime действующего опыта.', 'PLAN BOUNDARY',
    'Рабочая ветка codex/timelearner-final-plan-acceptance-20261206 от1a84; пользовательская E:/Science-Repo/nmsdk-git не используется.')

add(1, 'Разделить августовские saved replay, cold Train и изменения order/ITI; сохранить визуальные4/8–6/8.', 'S1 COLD PHASEA',
    'Исходная PhaseA — Classic/Rs, M4; один фактический cold Train и три реальные проверки порога, а не три независимых обучения. Другой протокол не отменяет старое наблюдение.')
add(1, 'Разобрать все волны аудитов и сопоставить дефекты с их текущим лечением.', 'S1 HISTORY',
    '32 старых замечания,6 волн и7 эпох критериев сверены; исправленный launcher, native replacement и runtime evidence разделены.')
add(1, 'Связать отчётные результаты с полными SHA/путями/gitlinks, не выдумывая actual runtime.', 'S1',
    '265 исходных Git-текстов,903 исторические строки,1232 поздние строки и85 JSON-указателей проверены. Отсутствующие original runtime HEAD остаются unknown.')
add(1, 'Инвентаризировать публичные параметры, единицы, defaults, setters, owners, persistence и поддержку режимов.', 'PROPS',
    '235 строк:211 собственных исходных,6 конфигурируемых и18 применений общих свойств. Сопоставлены объявления, семантика, потребители и механизмы;235 отдельных runtime sweeps не заявлены.')
add(1, 'Отличать legacy no-op/reserved свойства от действующего фактора нового эксперимента.', 'PROPS DOCS',
    'Шесть совместимых no-op загрузок для двух классов описаны; новые typed jobs не принимают произвольные overrides. Имя свойства само по себе не доказывает применение.')
add(1, 'Правильно интерпретировать895dea0 и не возобновлять SeriesD автоматически.', 'S1 HISTORY',
    'Три отчётных файла без новых raw прогонов; Resync с нулевым count, unfinished NSC и ошибочный Classic-only фактор не превращены в причинные научные выводы.')

add(2, 'Изолировать source/build/runtime и все тестовые outputs от общего Bin/Platform.', 'S2 RUNTIME',
    'Два серверных deploy root Qt5/Qt6 и CTest приняты; пути ресурсов и executable разделены. Численные сборки локально не выполнялись.')
add(2, 'Фиксировать compiler/build flags, source closure, executable и реально загруженные файлы до/во время запуска.', 'S2 RUNTIME CONTAIN MATRIX',
    'Фактические native PID maps и неизменяемые manifests связаны с runtime. Static ldd не выдан за историю всех поздних plugins; неизвестная вспомогательная карта сохранена как unknown.')
add(2, 'Не обновлять runtime задания, позволять независимым сборкам работать параллельно.', 'S2 CONTAIN',
    'Отдельные deploy roots и read reservations, повторная проверка runtime после завершения; current source не переключает уже записанные SDK.')
add(2, 'Публиковать достаточные primary/model/events/traces с проверяемым размещением.', 'ARCHIVE MATRIX V7',
    'Позднее указание пользователя заменило хранение тяжёлых primary в Git внешним M40-архивом. В Git — код/текст/компактные references; Git closure работоспособна без диска данных.')
add(2, 'Хранить тяжёлые журналы сжато и обеспечить восстановление для повторного анализа.', 'ARCHIVE MATRIX',
    'Полные Train-архивы и native/SDK каталоги закрыты, независимые читатели проверили hashes и смысл. Прерванный Fast3 export сохранён как доступный interrupted комплект, не завершённый Train.')
add(2, 'Соблюдать серверные/дисковые ограничения и смену выделенных машин.', 'PLAN BOUNDARY MATRIX',
    'Текущий состав11/17/12/4, Windows8/14 выделены другой задаче; floor .12=32GiB, Data4=8GiB. Disk2tb сохраняет действительные старые каталоги; консолидация второстепенна.')

add(3, 'Идентифицировать run/trial/sample/label/pattern и не искать target по первой строке.', 'S3 SCORER MATRIX',
    'Строгий scorer проверяет ожидаемое множество ID, target/foil независимо от порядка; исторические адаптеры имеют отдельный критерий.')
add(3, 'Сохранять фактические onset/stimulus/spike timestamps и согласованный count.', 'S3 SCORER CONTRACTS',
    'Проверяются реальные события, относительные и абсолютные времена; несовпадение count/timestamps запрещает положительный verdict.')
add(3, 'Отказывать при дублях, пропусках, неизвестной схеме, damaged number, NaN/Inf и incomplete/censored окне.', 'S3 SCORER CONTRACTS',
    'Нет молчаливого выбрасывания токенов, max=0 не скрывает nonfinite; historical unknown не достраивается в complete.')
add(3, 'Снять ограничение четырёх soma; различать участки сомы и LT decision potential.', 'S3 VISUAL MATRIX',
    'Произвольная допустимая размерность; рисунки всех участков и фактического LT с реальным threshold/events. Максимум отдельного участка не подменяет spike.')
add(3, 'Объединить ok_audit/verdict и отделить старую точность от новых timing-критериев.', 'SCORER MATRIX',
    'Единый production scorer/версия критериев; ранний TP по историческому presence критерию отмечается отдельно и не объявляется post-last-pulse hit.')
add(3, 'Разделять выполнение, валидность, исход Train, калибровку и научную оценку.', 'MATRIX AL V7',
    'BudgetExhausted, InvalidObservation, NonSeparable и диагностический Test сохранены. Завершение процесса, Need0, сертификат и научный PASS не отождествляются.')

add(4, 'Сохранить native порядок Default/Build/Init/Reset/Calculate и косвенные Reset.', 'LIFECYCLE AL',
    'Контракты L1–L3: native Environment/storage fixtures, guards и порядок; learner не рассчитывает детей вложенным Calculate.')
add(4, 'Build/Calculate/Reset возвращают true; ошибки идут через typed state/diagnostics.', 'BOOL AL',
    'Последние8 legacy методов исправлены;20 адресных проверок,4 здоровых waveform controls неизменны. Проверка одного bool не считается научной приёмкой.')
add(4, 'Проверять fresh TakeObject, Return/Take reuse, Copy, XML Load и повторный Build.', 'CONTRACTS GROWTH AL',
    'L1/L2/L5 и49 native случаев проверяют не только параметры, но graph/order/pointers/links и физический ответ. Alloc/Copy не обещают полный динамический checkpoint.')
add(4, 'Создавать физику цепочкой storage images и обнаруживать коллизии имени/содержимого.', 'PROPS CONTRACTS GROWTH',
    'L1/L2: неизменяемые образы, class graph и collision controls; существующий общий prototype не исправляется на каждом tick.')
add(4, 'Проверять эффективную дочернюю физику, отдельно LTMembrane и неоднородные каналы.', 'GROWTH MODES CONTRACTS',
    'L2/L4 и текущие4 scalar-mode cases сохраняют heterogeneous C/LT, Rs и реальные child identities; parent default не заменяет effective child value.')
add(4, 'Устанавливать/проверять частоту до финального Build; fresh(f) эквивалентно f0→f для производных коэффициентов.', 'CONTRACTS MODES',
    'L3:2k→20k→2k, synapse coefficients и реальные bursts. ДляV2 одночастотное дерево; неподдерживаемый multirate отвергается явно, legacy сохраняет свой режим.')
add(4, 'Проверять scalar/vector assignment, connected properties и Build при изменении связей.', 'LIFECYCLE MODES PROPS',
    'Связи могут вызвать Build во время Load; равное self-assignment не является командой пробуждения. Отдельная scalar-M2 приёмка показывает фактический отклик после изменения.')
add(4, 'Рост и повторное построение сохраняют индивидуальные обученные Rs/C и корректный storage profile новых сегментов.', 'GROWTH MODES CONTRACTS',
    'L4:Classic/Branch,learner0/1,neuron0/1/2,две частоты иN>4; физиологический reset не откатывает обученную структуру.')
add(4, 'Не смешивать learner StructureBuildMode0/1 с neuron0/1/2.', 'MODES PROPS',
    'Отдельные оси конфигурации и29/29 A3 tests на каждом исходном worker плюс текущие4 scalar controls.')

add(5, 'Разделить полный model export, overlay и controller checkpoint.', 'MODEL CONTRACTS',
    'L5/L7:versioned full graph/state и boundary continuation; незавершённая физическая проба не обещает resume всей динамики.')
add(5, 'Передавать storage definitions, morphology/attachments/synapse classes/counts, индивидуальные Rs/C, inhibition/links/frequency.', 'MODEL GROWTH CONTRACTS H1',
    'Реальные asymmetric roundtrips и effective readback; H1 разделяет fixed NextSeg и следующее Rs SegEI. Потеря класса/узла/связи invalid.')
add(5, 'Связать target references, порог/происхождение, solo/recognition state и conversion с моделью.', 'MODEL CONTRACTS POST',
    'L5/L6/L7:typed revisions и hashes; порог не переносится без происхождения, solo и recognition имеют разные identities.')
add(5, 'Строить Test штатно, сбросить физическую динамику и сравнить semantic fingerprints.', 'CONTRACTS MATRIX',
    'Native import→Build/Init/reset→readback; перенос полного actual state, не нескольких L/parent overlays; model frozen при probes.')
add(5, 'Не оценивать шаблонный Test после неудачного переноса/unfinished Train как обученный.', 'MANAGED MATRIX',
    'Обычный pipeline останавливается; диагностический Test stopped state имеет явный отдельный admission. Исходная структура разрешена, но не переименована в обученный результат.')
add(5, 'Проверить большой реальный Console export/import с независимым чтением.', 'CONTRACTS AL MATRIX',
    'L8:1749 source files/24 observations,1TP1FP6TN. Исторический OOM и auxiliary provenance unknown сохранены; не заявлена исправность любого неограниченного large export.')

add(6, 'Отделить механическое выделение общего кода от смены алгоритма.', 'S6 CONTRACTS',
    'Механический legacy refactor имеет собственные commits и8 A/B controls на двух workers:полные decisions/stimulus/soma byte hashes совпали;3s не выданы за завершённое обучение.')
add(6, 'Общий controller потребляет полное observation и выдаёт action; Rdk edits выполняет adapter на законной границе.', 'AL CONTRACTS',
    'Native service+configured dispatch используют before/after children hooks, один native scheduler tick; pending edit/reset/arm предшествуют стимулу.')
add(6, 'Сохранить Classic common burst и Branch reverse/mute routing, single-pulse только characterization.', 'CONTRACTS MATRIX',
    'A1/A2/L4/H1:реальные пачки, сопоставление закреплённых импульсов, отдельная проверка routing. Одиночный импульс не заменяет штатный Train.')
add(6, 'Сохранить ControllerVersion1 по отсутствию, явнуюV2, CalculateMode0/1 и external stop.', 'PROPS CONTRACTS MATRIX',
    'ConfiguredV2 имеет4 действительных Build/Init цепочки; legacy API property1 не переименованы вV2. ExternalStop не создаёт certificate.')
add(6, 'Документировать недиспетчеризуемые inherited Experiment/IncrementalLearning и reserved свойства.', 'PROPS DOCS',
    'Не приписывается функциональность другого NNeuronLearner. Совместимая загрузка не означает действующий фактор новой typed постановки.')

add(7, 'Измерять пик закреплённого импульса, ждать закрытия окна; predicted delay только proposal/window.', 'CONTRACTS V7MATH',
    'A1:missing/ambiguous/clipped/nonfinite/incomplete различаются; отдельная ранняя вершина допустима, реально слитая неоднозначна; глобальный burst max не подставляется при Train.')
add(7, 'Привязывать наблюдения к полной revision; инвалидировать после effective edits, Branch консервативно весь общий кабель.', 'CONTRACTS',
    'A5/A6:изменение1ULP C,Rs/topology/links/rate и retarget инвалидирует зависящие данные; чистый physical reset оставляет semantic model hash.')
add(7, 'Сохранить CapturedPerInput, опоруM−1 и исходные абсолютные допуски.', 'PROPS CONTRACTS V7MATH',
    'Amplitude abs1e-5,relative0,min measurable1e-6,Sync0.02 default; исключение reference из R-tune сохранено. Общая A* и автоматический1%/dt не введены.')
add(7, 'Ограниченный поиск L/Ns/Rs использует измеренные кандидаты и знак ошибок.', 'CONTRACTS V7MATH',
    'A2/A3/A4:целые ограниченные L/Ns,положительные индивидуальные Rs; прогноз не является доказательством достигнутой синхронности.')
add(7, 'Не предполагать глобальной монотонности; уточнять только подходящий измеренный участок.', 'CONTRACTS V7MATH',
    'A2:integer midpoint для проверенного bracket длины; Ns interpolation и Rs log proposal имеют собственные условия. Немонотонность приводит к ограниченному реальному просмотру, не фиктивной bisection.')
add(7, 'N0 хранит amplitudes/spread/validity/revision поNs; повтор знака не доказывает repeatability.', 'CONTRACTS',
    'A3:повторные measurements, выбор соседнего bracket по реальной близости;Ns128 оценивается по остатку, не автоматически failure илиExact.')
add(7, 'N1 использует per-input bounds без требования общего пересечения; ограничения поиска не равны сходимости.', 'CONTRACTS',
    'A4:непересекающиеся интервалы допустимы,Rmin/Rmax/no-improve дают ограниченный исход. SearchUnresolved/BudgetExhausted не объявляются PhysicalInfeasible.')
add(7, 'Проверять численную допустимость по реальной физике/сумме проводимостей/C/dt, а не универсальномуτ≥2dt.', 'CONTRACTS V7MATH',
    'A7/A8:пересчёт после edits; a≤1 no-cross и a<2 linear stability различаются; PSI и фактические Ns входят в проверку.')
add(7, 'C-trim optional Off; baseline effective per-segment, heterogeneous ratios и shared-cable invalidation.', 'CONTRACTS MATRIX',
    'A7/A8:никакого fallback1nF,bounded edits/rollback,unsupported physics explicit. COn-пары опубликованы с отрицательными исходами, причинная пользаC не заявлена.')
add(7, 'Exact требует свежей независимой final verification всех входов, включая ранее committed.', 'CONTRACTS AL',
    'A6:размерности1..6,повреждение ранее committed состояния иactive=-1; локальная готовность/oscillation-band/Rmin slack не дают Exact.')
add(7, 'Сохранять честные stop reasons, budgets и ранжирование измеренных остатков.', 'CONTRACTS MATRIX V7MATH',
    'Знак timing,missing measurement и budget отдельны; сравнение timing→amplitude→normalized residual/cost. Final fresh verification тоже расходует явный budget.')

add(8, 'Сделать conversion функцией immutable solo state, сохранять исходные Rs/factors/clipping/hash.', 'CONTRACTS MODEL',
    'L6:повторное применение и save/load идемпотентны; clipping reference тоже фиксируется. Старый Exact не переносится после нового recognition hash.')
add(8, 'Разделять local readiness, fresh all-input solo, recognition graph и реальное распознавание.', 'CONTRACTS MATRIX',
    'Локальная готовность не доказывает глобальную; научные TP/FP/TN измерены отдельным frozen Test конечного состояния.')
add(8, 'Все PostTuneOff/CanonRmin/FlatLastR/KeepDone/SearchSynthetic транзакционны.', 'POST CONTRACTS MATRIX',
    '48 actual M2 transactions:commit/rollback/interruption/cancel. Stopped M4 correctly reports diagnostic, не завершённую live-finalization.')
add(8, 'Устранить специальную реконструкцию Branch с произвольнымC fallback.', 'REBUILD CONTRACTS',
    'Текущий RebuildCableForPostTuneProbes вызывает ReconstructNativeLearnerNeuron; нет uniform parentC overlay,Default после storage или wake-pass Build.')
add(8, 'Разделить Historical Same-Matrix и independent frozen evaluation.', 'MATRIX V7',
    'Одноматричная калибровка явно маркирована; отдельные fixed foils/order/ITI существуют. Не каждый legacy результат объявлен независимым Test.')
add(8, 'Подтверждать выбранный порог настоящим прогоном; сохранять NonSeparable и silentFN.', 'CONTRACTS MATRIX',
    'Порог проверяется при реальном spike feedback,offline spiking CSV недостаточен. 0TP/7TN не превращаются в успешное обнаружение.')
add(8, 'Transient probe не retarget; реальный retarget инвалидирует references/history/cert/calibration/provenance.', 'CONTRACTS PROPS',
    'L7/A5:boundary warm continuation и transient restore отдельно от смены математической цели; frozen state/threshold hash неизменен.')

add(9, 'Перенести активные configure/run/analyze/history/report функции в корневой пакет без import side effects.', 'S9',
    '467 migration records=460 retired+7 moved,CLI/import17 и вызовы из пустогоcwd; профильные readers сохранены как модули пакета.')
add(9, 'Предоставить inventory/preflight/prepare/train/export/calibrate/evaluate/analyze/report/publish/history.', 'S9',
    'Реальные команды/аргументы,не успешные пустые stub. prepare/factor preflight происходят до дорогого Train.')
add(9, 'Разбирать настоящий диалект конфигурации адресно и проверять effective factor.', 'S9 PROPS MATRIX',
    'Lossless Project.ini с<00>,точное число matches/readback;несуществующий Classic-only факторBranch invalid. Не требуется различие произвольных детерминированных seeds.')
add(9, 'Удалить исторические программы из Bin/Pulse/Docs, не оставлять wrappers/copies.', 'S9',
    'Четыре Git trees проверены,возвращённый старый путь даёт отрицательный CLI control.233 чужих подсистемных инструмента не удалены.')
add(9, 'Сохранить repo/full commit/path/blob для извлечения каждого удалённого файла.', 'S9',
    'После согласованной очистки истории исправлены230Rootlocators;467 фактических Git retrieval проверены на.4 иM40. Старые программы при аудите не исполняются.')

add(10, 'Один production ConditionSpec serializer и раздельные condition/matrix/attempt/model/runtime/scorer identities.', 'IDENTITY MANAGED SCORER',
    'Roundtrip,все роли,дубли/числа,неизменность condition при relocation,смена чужогоcase и отдельнаяattempt. Содержаниеbinary/physics меняет identity.')
add(10, 'Связать descriptor с фактической декларацией и проверенным run/model/runtime, не подменять attestation hash-ом.', 'MANAGED MATRIX',
    'Schema1/2:16 actual coordinator cases/40Nativeunits,1456CSVпопарно равны;новые fixed runs имеютeffective graph/physical DATA. Descriptor без runtime не назван execution proof.')
add(10, 'Выполнять Train→validate→export/readback→calibration→frozenTest→metrics, останавливать обычную цепь при unfinished Train.', 'MANAGED MANAGEDREG MATRIX',
    'Реальные completed engineering controls и stoppednegative cases; диагностические stopped Tests идут через отдельное явное admission.')
add(10, 'Регистрировать owned PID/start/boot/executable/hash/runtime и учитывать suffix binaries.', 'CONTAIN OWNED40 NESTED LIVE',
    'Реальные cgroup/exec captures;rs1/rs2/e05b-имя не является whitelistпроверкой. Zombie identity не означает liveness;nonzero terminal не переименован cleanup в success.')
add(10, 'Общий lock/leases/количественныеCPU/RAM/disk/slot ресурсы, без изменения живого runtime.', 'LEASE CONTAIN NESTED',
    'SQLite host-bound reservations+managed intent graph;истёкший heartbeat остаётсяheld,owned release после whole-group closure. Размеры резервов по несжатым output,не будущемуXZ.')
add(10, 'Timeout/cancel должны останавливать только своё полное дерево процессов; обрыв worker не разрешает duplicate restart.', 'OWNED40 NESTED CONTAIN LIVE',
    'Actual zero/nonzero/deadline/cancel/nestedchildren/unboundintent/partialJSON/receiptfault/BrokenPipe. После чужогоboot closure неизвестна и автоматическийrelease запрещён.')
add(10, 'Восстановление завершённой границы не повторяет готовую фазу; torn/изменённый manifest не создаёт completion.', 'RECONCILE MANAGEDREG MANAGED LEASE',
    'Reconcile/continue проверяют prefix/closure/model/runtime;7реальныхкорпусныхcases,обычныйcontinueидемпотентен. Mid-probe resume и recovery произвольного старогоoutside-controller не обещаются.')
add(10, 'Публиковать child commits раньшеRoot и прекращать при любом push/closure/artifact refusal.', 'PUB PUBCONTRACT',
    '38currentpublisher/report-policytests;actualtemporarybareGit/receive-hookfailures,relativeURLявноunsupported,проверенныеrefs. Не требуется намеренныйсбойживогоorigin.')
add(10, 'Повторная публикация готовогоrun безопасна, scientific verdict не выдаётся одним publisherreceipt.', 'PUB MANAGED MATRIX',
    'Повторspecидемпотентен,сохранённыйreceiptнеперезаписывается;успехGitиуспехнаукираздельны. Immutableexternalrefsпроверяютсяпередpublished.')
add(10, 'Убрать rsync/scp из активного pipeline и хранить payload отдельно от sourceGit.', 'S9 ARCHIVE V7',
    'Source/controlsсинхронизируютсяGit,тяжёлыйpayloadauthoritativearchiveсоSHA/size. СогласованнаяпоздняяполитикапозволяетSMB/nativeobjecttransport,невозвращаетбинарникивRoot.')

add(11, 'Воспроизвести saved August и отдельный cold Train в исходных условиях.', 'COLD S1 PHASEA MATRIX',
    'Реальное совпадение полногообученногосостоянияиCSV,пороговые4/8–6/8. Историческийкритерийнеподменёнсовременнымtiming.')
add(11, 'Зачесть legacy/V2 при одной математической цели и конкретные defect controls.', 'CONTRACTS MATRIX BOOL MODES',
    'МеханическоеA/B,16A/L+H1,8actuallegacydiagnosticsи4configuredV2chainsразличаются;необещаноодинаковоекачестворазныхалгоритмов.')
add(11, 'Проверить target в каждой позиции,order/ITI,reset-per-trial иcontinuous отдельно.', 'MATRIX',
    'Cyclicпозицииотдельноотbalancedpredecessor16short+16long;предварительнаяClassicRs32непринятакакфинальныйproof. Всеpermutations/любыеITIнезаявлены.')
add(11, 'Покрыть топологии,Ns/Rs,размерности,частоты,storage/структуру иCOff/On.', 'MATRIX CONTRACTS MODES',
    'Фиксированные12блоков+10новыхпрофилей+2retained;M1/2/4/>4адреснымиnativecases,2k/20k/heterogeneous/growthиC-pars. Полныйдекартовпродуктнеявляетсяпринятойграницей.')
add(11, 'Проверить реальные gen/preinh/asym/fast/Tau/LT профили иoff/PSI/NextSeg/SegEI/combinations.', 'MATRIX H1',
    '8AsymTau,20inhibition,4SymInh+4LT+2Fast3дополнительныххолодныхслучая;отрицательныеTN1/NonSeparableиinterruptedTrainсохранены. ПричинноевлияниеLTбезпарногодоказательстванезаявлено.')
add(11, 'Публиковать residuals/waveforms/assignment/spikes/timing/morphology/margins/saturation иfrozen hashes.', 'MATRIX CONTRACTS VISUAL V7',
    'Actualtrialданныеиотчётывнешне,вGitreferences;толькоизмеренныестатусы. НетPASSотстрокиCSV,шаблонногоTestили5/8неполныхокон.')
add(11, 'Подтвердить первичные данные независимо и визуально проверить читаемые temporals всехпаттернов.', 'MATRIX VISUAL',
    '64источника,индивидуальныегалереиSoma/LTвсехпроб+overview/zoom,выборочнаяявноописаннаяQA. НеутверждаетсяручнойпросмотркаждогоизтысячPNG.')
add(11, 'Не считать детерминированные дубли независимымиseeds ипересчитать333cases/48waves.', 'S1 MATRIX',
    'Исторический312snapshotсохраняетсвоёимя;новаяинвентаризация333/48отдельно. Повтордляпроверкивоспроизводимостинеувеличиваетчислонезависимыхобучений.')

add(12, 'Выпустить отдельные актуальные Classic/Branch DOCX ссемействами,формулами,блок-схемами,UML ипримерамиTP≥1/TN≥2.', 'V7 V7MATH V7BIB',
    'Финальные77+71страница,29+25рисунков,15нумерованныхформул/19OMMLкаждый. Все148страницпроверены;11историческихпримеровсвязанысреальнымиусловиями,нетзаявлениявсехTrainExact.')
add(12, 'Применить замечания пользователя ко всему будущемунаучномутексту истильпубликаций,непереписыватьстарыеизмерения.', 'V7 V7MATH',
    'НовыеизданияиспользуютM,вводятпонятия,конкретнообъясняютрисункиикраткиеподписи;ГОСТпрофильразличаетнаучноеописаниеиинституциональныйполныйНИР.')
add(12, 'Актуализировать Root/Pulse/Bin/Rdk профильныедокументы,README/defaults/ClDesc ипометитьстаруюV2specисторической.', 'DOCS PROPS PLAN',
    'Семантическаясверкаdefaults/ClDescужеесть;финальныйсквознойсписокканоническихдокументовиещёустаревшиеоперативныеуказателинужнообновить.', status='pending_final_consistency_review')
add(12, 'Согласовать текущие status/readiness/audit указатели,не оставляяконкурирующихактуальныхспецификаций.', 'PLAN V7 S1 S9 MATRIX',
    'ImplementationStatus/ExperimentReadiness/старыеAuditвсёещёимеютустаревшиевводные. Заменитьтекущийвводныйсрез,историческиеразделысохранить.', status='pending_final_consistency_review')
add(12, 'Зафиксировать завершениетребований,проверитьGit/externalclosure ивыполнитьфинальный--no-ffmerge/sync.', 'V7 S9 PLAN',
    'Последнийпринятыйсрез1a84синхронизированна5LinuxRootGitDB. Новаяведомостьпоканепринятаиwhole_plan_complete=false.', status='pending_final_integration')
add(12, 'После текущейцели подготовитьотдельныйпландругихисторическихдлительностей.', 'FUTURE PLAN',
    'M4/25,50,100,200msсверитьсисторией. Этоотдельноепродолжение,неусловиезакрытиянынешнейматрицы480ms.')

stages = []
for stage in range(13):
    rs = [r for r in rows if r['stage'] == stage]
    stages.append(dict(stage=stage, requirements=len(rs), credited=sum(r['status']=='credited_from_accepted_evidence' for r in rs),
        pending=[r['ID'] for r in rs if r['status']!='credited_from_accepted_evidence'],
        whole_stage_accepted_by_this_unmerged_ledger=False))

merges=[]
for name, repo, merge, initial in (
 ('PulseLib','E:/Science-Repo/pulselib-capacitance-acceptance','4feda750b674536fbd680cab416cd6f53930f947','652e0942f82029af388e432c004fc4a477387cb3'),
 ('Bin','E:/Science-Repo/nmsdk-bin-integrate-20261205','24df8c836e596472f96b3f01ab0397c97c37cd0d','78bcb00fe0ca1575ba3c9627b7c8c247d7c901de'),
 ('Root',str(R),'0e286161136b1801dfd2fa4327f9063f09cbe77d','4b3849e9ceb116b47325de1a601123f5dffa7a45')):
    parents=subprocess.check_output(['git','-C',repo,'show','-s','--format=%P',merge],text=True).split()
    assert len(parents)==2 and parents[1]==initial
    merges.append(dict(repository=name, merge=merge, parents=parents, inspected_from_Git=True))
baseline='902b40ed826e6272a6c0a44ec2d4ca3bfaceee53'
links=git('ls-tree',baseline,'Bin','Libraries/Nmsdk-PulseLib','Rdk').decode().strip().splitlines()
assert any(merges[0]['merge'] in l for l in links) and any(merges[1]['merge'] in l for l in links)

result=dict(kind='timelearner_original_plan_requirement_credit_ledger',schema_version=1,
    UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), reviewed_root=BASE,
    purpose='Final finite credit of original stages0-12; not a new numerical campaign or whole-plan acceptance',
    accepted_scope_policy='02Dec2026 user-approved credit-existing-evidence then address exact gaps; all mandatory axes retained',
    sources=records,stage0_actual_merge_graph=merges,stage0_coherent_baseline=dict(commit=baseline,gitlinks=links),
    stages=stages,requirements=rows,requirements_count=len(rows),
    pending_requirements=[r['ID'] for r in rows if r['status']!='credited_from_accepted_evidence'],
    new_numeric_or_test_executions=0,all_required_scientific_outcomes_positive=False,
    historical_outcomes_rewritten=False,all_original_runtime_metadata_reconstructed=False,
    whole_plan_complete=False,scientific_verdict=None)
target=D/'FinalPlanRequirementLedger-20261206.json'
write_json_record(target,result,output_root=D)

lines=['# Поэлементный зачёт исходного плана TimeLearner,06.12.2026','',
 'Это заключительная ведомость требований исходных этапов0–12, а не новый цикл улучшений и не объявление завершения цели. За основу взят принятый Root `'+BASE+'`. Новых расчётов или тестов эта сверка не создаёт. Точные Git blobs каждого источника записаны в [машинной ведомости](FinalPlanRequirementLedger-20261206.json).','',
 'Зачёт означает применение уже принятого доказательства в указанной области. Он не означает, что каждая историческая legacy-ветвь исправлена, любой физический профиль сходится или все результаты имеют8/8. Отрицательные исходы, interrupted/diagnostic Tests, unknown original runtime и ограничения больших экспортов сохраняются. Полная приёмка и финальная интеграция этой ведомости ещё не выполнены.','',
 '## Сводка','', '| Этап | Требований | Зачтено | Конкретный остаток |','|---|---:|---:|---|']
for s in stages:lines.append(f"|{s['stage']}|{s['requirements']}|{s['credited']}|{', '.join(s['pending']) or 'Нет нового пробела в принятом охвате'}|")
lines+=['','## Исходное объединение','',
 'Начальные merge имеют по два родителя: PulseLib `'+merges[0]['merge']+'`, Bin `'+merges[1]['merge']+'`, Root `'+merges[2]['merge']+'`. Первый root merge сам ещё хранит старые gitlinks. Согласованный снимок — следующий `'+baseline+'`, где записаны оба дочерних merge. SHA корня указаны после ранее согласованной очистки истории.','',
 '## Детальная ведомость','']
for stage in range(13):
    lines += [f'### Этап{stage}','', '| ID | Требование | Зачтённое доказательство и граница |','|---|---|---|']
    for r in (r for r in rows if r['stage']==stage):
        refs=', '.join(f'[{i}]({sources[i]})' for i in r['evidence'])
        pending='' if r['status']=='credited_from_accepted_evidence' else '**Открыто.** '
        lines.append(f"|{r['ID']}|{r['requirement']}|{pending}{r['reviewed_credit_and_limits']} {refs}|")
    lines.append('')
lines+=['## Конечный остаток','',
 '1. **S12-03:** закончить сквозную проверку актуальных канонических документов четырёх репозиториев и ссылок на них; вносить только подтверждённые правки. Исторические журналы не превращать в текущие спецификации.',
 '2. **S12-04:** обновить текущие указатели ImplementationStatus, ExperimentReadiness и старых аудитов. Старые наблюдения и результаты оставить датированными.',
 '3. **S12-05:** проверить полный набор ссылок/источников, зафиксировать конечную приёмку и выполнить --no-ff интеграцию изменённых репозиториев с проверкой origin и выделенных Linux-копий. До этого цель остаётся активной.',
 '', 'Повторять научные серии только при конкретном новом противоречии или значимом изменении проверенного пути. Масштабная новая матрица, улучшение разделимости и консолидация старых disk2tb данных не добавлены к этим остаткам.','']
(D/'FinalPlanRequirementLedger-20261206.ru.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
print(json.dumps(dict(requirements=len(rows),credited=len(rows)-len(result['pending_requirements']),pending=result['pending_requirements'],sources=len(records)),ensure_ascii=False))
