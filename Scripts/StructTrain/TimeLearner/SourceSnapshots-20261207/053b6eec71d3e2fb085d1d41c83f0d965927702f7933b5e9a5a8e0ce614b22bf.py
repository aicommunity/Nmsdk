from pathlib import Path
import sys,os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']).resolve()
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
now=datetime.datetime.now(datetime.timezone.utc).isoformat();dispatch=load(T/'tl-M40-runtime5-parallel4-dispatch-20261202.json');cases=load(T/'tl-M40-runtime5-bound-cases-20261202.json');policy=load(T/'tl-runtime-transition16-acceptance-20261202.json')
write(D/'ClassicRsBalancedRuntime5Started-20261202.json',dict(kind='timelearner_balanced_Classic_Rs_runtime5_partial_results',schema_version=1,UTC=now,declaration=dispatch,policy_acceptance=policy,source_admission=load(T/'tl-M40-runtime5-first-state-20261202.json'),partial_results=cases,full_primary_archive_pending=True,independent_full_primary_reader_pending=True,source_training_outcome='budget_exhausted',new_Train=False,new_threshold_selection=False,all16_completed=False,whole_plan_matrix_accepted=False))
(D/'ClassicRsBalancedRuntime5-20261202.ru.md').write_text('''# Classic/Rs: сбалансированные порядки и сохранение динамики

## Постановка и исполнение

02.12.2026 начат следующий16-блок фиксированной Classic/Rs-модели
`a11da524b3c6284392c8c4094420ba6827210c2866b8f831938551b20ce18b1c`.
Восемь порядков покрывают все позиции цели и56 разных направленных
соседних пар. Каждый порядок проверяется со сбросом и с сохранением
динамики. Это не все перестановки и не полный контроль дальней предыстории.

Частота2000 Гц, ёмкости0,25 нФ, порог0,018309197125642718 и параметры
обученной структуры сохранены. Повторного обучения или выбора порога нет;
исход Train остаётся `budget_exhausted`. Используется штатная пачка M=4,
длительностью480 мс, с полными окнами. Сначала закрылась пара случаев,
затем одновременно выполняются до4 Console.

Партия удерживает один настоящий Main-slot и28 ГиБ суммарного предела:
4 ГиБ координатору плюс4×(4 ГиБ Python +2 ГиБ Native). Выходы до16 ГиБ
идут на `/home/user/TimeLearnerCadenceOutputs`, с32 ГиБ обязательного остатка.
В Data M40 остаются управляющие метаданные с пределом64 МиБ и остатком8 ГиБ.
Точные запросы, Git commits и привязанные manifests находятся в
[декларации и промежуточных доказательствах](ClassicRsBalancedRuntime5Started-20261202.json).

## Проверенный промежуточный результат

К06:29 UTC закончились10 из16 условий; серия ещё идёт.

| Условия | TP | FP | FN | TN | Целевой выход |
|---|---:|---:|---:|---:|---|
| Все8 порядков, reset |1|0|0|7|через2,5 мс после последнего входа |
| preserve-0 |1|2|0|5|через2,5 мс, раннего целевого выхода нет |
| preserve-1 |1|1|0|6|через2,5 мс, раннего целевого выхода нет |

У preserve-0 ложно отвечают `phasea-row-2` и `phasea-row-4`.
У первого событие происходит за238,5 мс до последнего входа;
у второго —за458 и239,5 мс. Это два FP-паттерна, хотя событий три.
У preserve-1 один FP на `phasea-row-4`, за240 мс до последнего входа.
По действующему критерию полного окна ранний ответ на foil является FP.
Он учитывается отдельно от правильного позднего ответа на target.

Для всех10 строк повторно сверены SHA run manifests, соответствие
исходному анализу, неизменные модель и порог и закрытие Native.
Это не заменяет ещё не выполненное независимое чтение всей первички.
Оставшиеся6 условий preserve пока не включаются в итог.

## Ограничения интерпретации

Прежние32 циклических условия с0 FP сохраняются результатом своего
протокола. Новый срез показывает, что его нельзя распространять на
другие порядки без проверки. Внутри нового runtime парные reset/preserve
имеют одинаковые модель, порог, порядок и окна, с разной reset policy.

Между старой32-серией и нынешней менялись также системные Boost/ICU.
Поэтому сравнение этих серий не является чистым однофакторным изменением
порядка. В текущем окружении все8 полных JSON исходного контрольного
предъявления побайтно совпали с прежними; это не доказывает универсальную
эквивалентность платформ. Старый runtime manifest не переписан.

## Допуск нового runtime

Схема5 координатора требует связанный законченный восьмипаттерновый
контроль, прежние модель/порог/SDK, неизменность проектной части runtime,
точные SHA старого и нового manifest и всех16 сравниваемых файлов
наблюдений. Она повторно проверяет30 законченных тестов деклараций,
целостность нового baseline manifest и закрытие его Native-группы.
Старые схемы1–4 по-прежнему запрещают молчаливую смену runtime.

Новый путь и отрицательные контроли прошли16/16 серверных проверок:
подмена binary, неполные наблюдения, изменённые байты, чужая модель,
неуспешная проверка и переименование старой ошибки отвергаются.
Исходные отказы прежних двух подготовок сохранены. Шесть новых отрицательных
контролей проверяют bindings метаданных; они сами не имитируют нейронный
расчёт. Настоящий допуск и первые физические случаи уже выполнены M40.

Полный вывод, архив128 новых наблюдений, независимый читатель и
временные графики всех паттернов остаются открытыми.
''','utf8')
native=load(T/'tl-native49-proof-20261202.json');native.pop('Ns48_reader_status',None)
write(D/'NativeLifecycleStorageRoundtrip49-20261202.json',dict(kind='timelearner_native_lifecycle_storage_roundtrip49_acceptance',schema_version=1,UTC=now,declaration=load(T/'tl-native-lifecycle49-dispatch-20261202.json'),acceptance=native,overlap_with_algorithm836=0,all_PostTune_modes_attested=False,whole_phase4_or5_or6_accepted=False))
(D/'NativeLifecycleStorageRoundtrip49-20261202.ru.md').write_text('''# Проверка lifecycle, storage и переноса на текущем SDK:49/49

На .12 полностью прошли49 дополнительных C++-проверок без пропусков,
не пересекающиеся с ранее выбранными836. Проверяется настоящий SDK
корня `c1d8c1bbdf05b0f7b880de015060f9690344559d`, PulseLib
`0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8` и Rdk
`33e9b664306b49ad93d2fd7886c249f1026407fa`; новой сборки не потребовалось.

| Группа | Проверок | Содержательный охват |
|---|---:|---|
| Class images |25|Коллизии/эквивалентные образы, неоднородный граф, XML/Rdk integer masks, stock/half/quarter C при2000/20000 Гц |
| Native lifecycle |12|Порядок Build/Reset/Calculate, rest до первого тика, history, производные коэффициенты, storage Take/reuse и clock |
| Native roundtrip |5|Copy/XML: полный граф, параметры, caches и импульсный отклик; sibling order; reset тёплого графа; initialized target |
| Legacy policy |6|Предсказание не подменяет измерение, signed error, missing peak, размерность>4, границы и legacy counter/reset |
| Environment frequency |1|Штатные варианты создания и переключение частотной политики |

Каждая группа имела отдельную побайтно проверенную копию runtime,
512-МиБ Python-группу и2,5-ГиБ Native-группу. Общий Main резервировал
один slot и14 ГиБ с пределом4 одновременных групп; сначала выполнялась
пара. Сохранены неизменные исходники и оригинальный runtime.

Повторный production-аудит JUnit подтвердил точные49 ID и отсутствие
failed/skipped. Повторно проверены SHA пяти JUnit/result, runtime capture,
привязанные реальные kernel limits и закрытие всех групп.
[Декларация и приёмка](NativeLifecycleStorageRoundtrip49-20261202.json).

Это адресное подтверждение этапов4–6, не их полная приёмка. Полный набор
режимов/физик и compatibility A/B остаётся открытым. Корпусные PostTune
сценарии намеренно не включались: им нужны исходные18 production jobs;
их отсутствие нельзя заменить skipped-проверкой. Roundtrip assertions
проверяют граф и отклик внутри настоящего процесса; отдельная первичная
трасса каждого roundtrip здесь не публиковалась. Научный Train не запускался.
''','utf8')
write(D/'ClassicNs48IndependentReader-20261202.json',dict(kind='timelearner_Classic_Ns48_independent_reader_status',schema_version=1,UTC=now,reader=load(T/'tl-ClassicNs48-reader-dispatch-20261202.json'),reader_closed_status=load(T/'tl-Ns48-reader-current-20261202.json'),figure_recovery=load(T/'tl-ClassicNs16-figure-recovery-dispatch-20261202.json'),new_Native_calls=0,source_runtime_not_reattested=True,figures_not_yet_visually_accepted=True))
p=D/'PlanRemainingWork-20261123.ru.md';s=p.read_text('utf8');heading=s.splitlines()[0];addition='''

Дополнение02.12,09:29 МСК: на M40 реально допущена и выполняется
сбалансированная Classic/Rs-партия до4 Console. Первые10/16 условий:
reset во всех8 порядках1 TP/0 FP/0 FN/7 TN; preserve-0 —1/2/0/5,
preserve-1 —1/1/0/6. Все10 целевых выходов поздние, через2,5 мс;
FP относятся к ранним ответам на foil. Это предварительные результаты,
а не итог всей партии. Прежние32 циклических0-FP условия не отменяются.
[Протокол, смена runtime и ограничения сравнения](ClassicRsBalancedRuntime5-20261202.ru.md).

На .12 прошли ещё49/49 реальных lifecycle/storage/roundtrip/legacy
проверок SDK, без пересечения с836; источники и runtime сохранены,
точный JUnit и закрытие повторно проверены. [Приёмка и открытый охват](NativeLifecycleStorageRoundtrip49-20261202.ru.md).

Все1454 архивных файла Classic/Ns и48 наблюдений независимо прочитаны
на .12; прежние исходы Train и классификации сохранены. Отрисовка
первоначально отказала из-за underscore в ID рисунков. Исправление
выполняется отдельной только графической попыткой, без нового Native
или изменения исходников. Публикация кэша и визуальная приёмка ещё нужны.
[Состояние читателя и рисунков](ClassicNs48IndependentReader-20261202.json).
''';s=s.replace(heading,heading+addition,1);p.write_text(s,'utf8')
p=D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json';v=load(p);v['new_scientific_evidence_pending_integration']=dict(source='../../ClassicRsBalancedRuntime5-20261202.ru.md',status='preliminary10_of16',requires_preserved_old32_scope=True,continuous_FP_observed=True);v['remaining'].append('Incorporate completed balanced Classic/Rs sequence evidence, preserving preliminary status until full primary acceptance.');write(p,v)
print('Recorded runtime5, partial new science, accepted49 and the independent Ns48 reader without binary files.')
