# R1–R4: ход реализации на 11 декабря 2026

Основание: [исходный план](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Полная приёмка пока не достигнута. Legacy default сохранён; merge в целевые
`dendr_timelearner` и смена default не выполнялись.

## Последние проверенные изменения

- Root code checkpoint: `b4ea8eff80d5d41c38946fd531a8efcdb0c9c8e3`;
  Rdk `fa961a3fb05d807ba12598f14706f5502d5b7c89`,
  PulseLib `d53f28eb7505a80dfb4b9060c8acd0d288966e10`.
- Windows p8: 132 Python regressions, failures/errors/skipped = 0;
  включает compact matrices, явный job proof scope, shared resolver и
  потоковый PostTune peak. [Квитанция](RecordingPythonProofValidation-20261210-v7.json).
- Windows w9: 12 C++ tests и один C++ writer → Python proof-source roundtrip;
  включает запрет выхода IO-ошибки из нового proof callback в physical executor.
  Все owned processes закрыты. Это технические contracts, не физический прогон.
- Windows s3: 14 production translation units скомпилированы; compile-only
  `/Od` применяется только к этому объектному проверочному target.
  [Квитанция](RecordingConsoleSyntaxValidation-20261210-v3.json).
- Linux Worker4 f2: 125 Python tests, без пропусков, cgroup закрыт и Main lease
  освобождён. [Квитанция](RecordingPythonProofValidationLinux-20261210-v1.json).

Подробности API, границ проверки и последующих изменений:
[RecordingSessionProofs](RecordingSessionProofs-20261210.ru.md).

## Текущие отдельные сборки

Полная Windows SDK-a7 не прошла link Console (`gflags.lib` не разрешён из
legacy glog interface); все процессы закрыты, native tests не запускались.
Её исходная база: Root `0191ae24a1` / Rdk `57678a8d` /
Pulse `d53f28e` в `C:/nmrec-windows/sdk-a7`. Позднейшей правки IO callback
в ней нет; даже успешную сборку нельзя объявить приёмкой последнего closure.

На Worker4 подготовлены частные Qt/GCC11 SDK: только проверенные Debian bytes,
распаковка под собственным readback каталогом, C++20 smoke test. Системные
пакеты и default GCC не менялись. GNU f3/f4/f5 сохранены как failed setup/build:
соответственно отсутствовали multiarch qmake link, C++20 `<span>` в системном
GCC9, curl headers. CTest в них не запускался. Последующие GNU f6/f7/f8 сохранены как failed setup/build: отсутствовала
unwind dev link, затем требовалась корректная relocation в отдельном CMake
профиле и include path для compact matrix target. Последний include path
исправлен в исходниках Rdk. CTest в этих попытках не запускался.

Все задания Worker4 допускаются существующим Main registry, работают на одной
CPU affinity с nice 10 и whole-cgroup memory limit. Другие исследования и их
каталоги не изменяются; `.8/.14` вычислительные задания не получают.

## Что ещё обязательно закрыть

1. Завершить свежие GNU contracts/syntax и Windows native build/test. Проверить
   actual Calibration/PostTune/Train producers с compact proof references;
   повторить затронутые физические проверки на финальном исходном closure.
2. Довести preparers/runner/runtime capabilities и composition оболочек,
   полный импорт/export и все Python consumers новых proof схем. В частности,
   report/plot entry points и portable archive dependency closure ещё не готовы.
3. Проверить полный охват независимой policy, component state, model-revision
   snapshots и controller events по реестру sinks; не считать частичную
   capability выполнением всего требования.
4. Закрыть native Classic/Branch/heterogeneous roundtrip, shared/missing/corrupt
   object references и RSS native import/export отдельно от trace writer.
5. Проверить IO/lifecycle, включая отказ flush/close и безопасные SMB faults.
   Новый callback fixture не заменяет реальный IO прогон.
6. Выполнить пять чередующихся A/B пар в каждом заявленном local/SMB профиле:
   raw samples/timestamps/events/decisions, wall/CPU/RSS/IO bytes, размер и файлы.
   Старый одиночный A/B прогон не является performance gate.
7. Опубликовать и восстановить новую партию RunManifest/schema6 через Data4,
   повторить reader/scorer/plots и просмотреть контрольные графики. Прежняя R0
   migration/restore приёмка не заменяет этот новый путь. Неизвестный
   исторический Branch dialect остаётся в R0.
8. После всех correctness/memory/performance gates включить новый default лишь
   у новых preparers нового runner. Выполнить `merge --no-ff`/push в сабмодулях,
   затем точные gitlinks и `merge --no-ff`/push корня, согласованную develop sync
   и проверку доступности всего опубликованного closure из origin.

Ни один перечисленный pending пункт не считается пройденным по отсутствию
fixtures, диагностическому prefix read или прежнему receipt другого source SHA.

Root CMake теперь нормализует gflags/gflags::gflags в общем scope для glog
и sibling apps/tests. Эта build-правка ещё требует новой изолированной проверки.


## Продолжение 11 декабря: экспорт и перенос proof-зависимостей

Экспорт физической модели принимает явный resolver для компактных calibration
proofs. Console разбирает подписанную внешнюю оболочку до создания физического
графа, передаёт resolver обычному native importer и сохраняет provenance входа.
Для DATA conversion/threshold операций неиспользуемый контекст отвергается.
Обычные вызовы API сохраняют прежний default `nullptr`.

Python `snapshot_sources` переносит только явно объявленные контейнеры в новое
пространство имён, проверяя бюджет копирования, точный размер/SHA, неизменность
источника, индекс members и все объявленные content IDs. Входные декларации
не изменяются. Подписанное задание функция не публикует; при отказе новая
диагностическая директория остаётся. Интеграция этой функции в runner и
архивную цепочку ещё не завершена.

Аудит pipeline принимает явный proof source. Общий job scope объединяет
объявленный вход и собственный output store без угадывания файлов; совпадение
content ID в обоих источниках даёт отказ, как в C++ resolver. Загрузчик frozen
evaluation передаёт независимо объявленную duration в decoder schema3/ref2.
Положительная физическая интерпретация по-прежнему требует прежних validators.

Worker4 f9: **13/13 C++ contracts, 132/132 Python tests, 14 compile-only units**.
Cgroup закрыт, Main reservation освобождён. Использован отдельный SDK с
проверенными пакетами Qt/GCC11 и прежними системными runtime libraries;
глобальная среда сервера не изменялась. См.
[квитанцию](RecordingPortableContractValidation-20261211-v1.json).

Windows p9: **135/135 Python tests**, без failures/errors/skipped, owned process
закрыт. См. [квитанцию](RecordingPythonProofValidation-20261211-v1.json).
Следующий тест привязки evaluation duration прошёл отдельно; общий frozen
прогон следующего замыкания подготовляется отдельно от p9.

Полная Windows SDK-a8 использует Root `7f272b26b615ae391653c87846c33936103379a9`,
Rdk `82e296a345fe856b3cdbacbd697512762d4df0e8`, PulseLib
`8362d6b8197bb8d28c619c2248dc3da40e765efd`. Configure завершён; отдельно проверено,
что Console получает абсолютный путь к приватной gflags library. Полная сборка
ещё идёт. Предыдущий отказ SDK-a7 сохранён как отказ; его результат не заменён.

Это продолжение технической проверки, **не полная приёмка R1–R4**.
Default не изменён; integration merge в `dendr_timelearner` не выполнен.


## Проверки полного SDK и readers

Windows p10 завершён: 136/136 Python tests, без пропусков,
[квитанция](RecordingPythonProofValidation-20261211-v2.json).
Windows p11 завершён: 138/138 Python tests, без пропусков,
[квитанция](RecordingPythonProofValidation-20261211-v3.json).
Последний прогон включает чтение evaluation spec и trials как логических
members и совместное использование одного проверенного carrier; другие
carriers с тем же content ID остаются неоднозначными и отвергаются.
Положительная нативная проверка новых compact report renderers ещё требуется.

CLI analyze/report больше не требует материализованного файла для затронутых
recognition/evaluation/PostTune members. Analyze связывает явно переданные
source/model/evaluation с их подписанными execution inventories. Для ref2
одиночного recognition trial добавлен `--trial-duration`: время из end-begin
не выводится. Путь исходного файла в recording-input остаётся provenance;
reader не открывает его автоматически. Metadata validator может дополнительно
сопоставить эту запись с конкретной подписанной SourceJob оболочкой, но одна
такая запись не удостоверяет содержимое carriers или физический результат.

Полная Linux SDK конфигурация на Worker4 прошла с приватным SDK-f5:
59 проверенных пакетов, C++20 smoke и сохранённый реестр SHA/размеров.
Qt Charts/Svg/SerialPort/Test/Xml, Boost и gtest извлечены только в новый
каталог; системные packages/alternatives/environment не менялись.
Configure-f1 остановился на отсутствии Qt Charts; этот отказ сохранён.
Configure-f2 завершён, его cgroup закрыт и Main lease освобождён.

Полная Linux SDK-f1 сборка (Root7f272b2/Rdk82e296a/Pulse8362d6b) выполняется
отдельно: один CPU3 с nice10, whole-cgroup memory3GiB, Main disk reservation8GiB,
floor16GiB. Приватный SDK только читается. Полная Windows SDK-a8 сборка идёт
в своём каталоге. Ни одна из этих сборок пока не считается нативной приёмкой.

Подготовлены отдельные gates на 31 точный native test ID для Windows и Linux,
а также Windows gate на два существующих calibrated-state fixture.
Linux driver использует существующие contained_runner и audit_junit,
явно задаёт scheduling нативному unit и отдельно учитывает controller/native
memory. Gates пока не запускались: сначала необходимы успешное завершение
сборки и закрытие её owned groups.

Refs dendr_timelearner обновлены и проверены в корне/Rdk/PulseLib/BasicLib/Bin:
целевые ветки остаются предками рабочих, новых интеграционных конфликтов
не возникло. Выполнены только backup pushes рабочих веток. Приёмка, rollout
нового default и no-ff integration в целевые ветки остаются впереди.


## Последние проверки и оставшаяся граница A/B

Windows p12: **140/140** Python tests, без failures/errors/skipped,
[квитанция](RecordingPythonProofValidation-20261211-v4.json). Проверка
recording-input сопоставляет signed provenance с конкретной SourceJob оболочкой;
recording audit учитывает эту запись отдельно от observations. Это не заменяет
проверки source containers через resolver и ещё не завершает их перенос runner.

Повторная read-only проверка действующих research profiles установила реальные
Main registries: Elder и Jump12 — `/home/user/timelearner-refactor`, M40 —
`/media/user/Data/TimeLearnerRefactor`. На момент проверки у Elder/Jump12
нет свободных slot/RAM/disk budgets. У M40 остаются slot и8GiB RAM, но нет
Main disk budget и свободного budget существующего disk2tb volume registry.
Свободный старый `/home/user/Nmsdk-experiments` ledger на Jump12 не является
registry текущего исследования и не используется как обход допуска.

Для финальной A/B проверки требуется отдельно закрыть pre-text recognition
capture. Probe/Train EvidenceWriter уже имеет ProbeSampleDigest до форматирования
и включает его у явно обёрнутых attempts. Recognition/Calibration пока сравнивались
по восстановленным observations; старый контроль1204samples не доказывает
сохранение каждого исходного signed-zero/NaN payload до legacy JSON formatting.
Нужен такой же независимый bounded digest сырых recognition samples перед
экспортом для explicit validation attempts, с отдельным учётом performance scope.
Это незакрытый критерий; результаты существующей пары не переименовываются
в его прохождение.


## Linux SDK и нативные gates: завершены

Полная Release Linux SDK-f1 сборка на Root7f272b2/Rdk82e296a/Pulse8362d6b
завершена: Console и Test_PulseLib_StorageComponents собраны и слинкованы.
[Квитанция сборки](RecordingLinuxSDKValidation-20261211-v1.json) не приписывает
сборке testsRun: нативные assertions учитываются отдельно.

[31/31 native regressions](RecordingLinuxNativeValidation-20261211-v1.json)
прошли без skipped/failures/errors; native time205.667s. Отдельно прошли
[2/2 NativeCalibratedState fixtures](RecordingLinuxCalibrationValidation-20261211-v1.json),
ClassicN1_2000 и BranchN1_2000, native time310.729s. Native и controller groups
закрыты, Main leases освобождены. Это реальные нативные проверки выбранного
замыкания, но не полный физический A/B gate R1–R4 и не performance acceptance.

Добавлен следующий незавершённый increment: bounded RecognitionSampleDigest
с 4KiB буфером для явно обёрнутых Evaluate/Calibration/PostTune attempts,
включая explicit legacy. Он обходит legacy vectors или checked sample cursor,
хэширует framing run/trial, исходные binary64 timestamps/stimulus/Soma/LT,
доступный threshold potential и обе полные истории событий. Калибровочные
транзакции вызывают optional observationCapture при получении обычных и
cancelled observations до report encoding. Callbacks не сериализуются в
физический запрос, частота и порядок моделирования не меняются.

Добавлен native test RecognitionVectorAndStreamDigestPreserveRawBitsAndHistories
с независимым wire expectation для signed zero, Inf, NaN payloads,17channels,
историй, empty и truncated stream. Новый native test ещё не запускался;
предыдущие31tests относятся к прежнему frozen closure. Python metadata validator
проверяет signature/schema/counts capture records и классифицирует их как
auxiliary, включая существующие Probe/Train capture records. Локально8/8
source-job tests прошли, но это не заменяет frozen whole-suite/native проверку
нового increment и фактическую pre-text A/B пару.


### Проверка increment raw recognition capture

Windows s5:14/14 production translation units скомпилированы; testsRun0,
[квитанция](RecordingConsoleSyntaxValidation-20261211-v1.json). Source closure
Root90a8b7e/Pulsec7a376c/Rdk82e296a. Python p14:141/141 без failures/errors/skipped,
[квитанция](RecordingPythonProofValidation-20261211-v5.json). Неуспешная попыткаp13
сохранена: все141tests прошли, но helper ошибочно ожидал140 и вернул1. Исправлен
только control новогоp14, старый readback не менялся.

На Worker4 запущена свежая полная Release SDK-f2 сборка того же closure:
Main slot1/RAM3GiB/disk8GiB, CPU3 nice10, параллелизм1, новый каталог.
Подготовлен gate32nativeIDs, включая новый recognition digest test;
он ещё не запущен. Прежняя полная WindowsSDK-a8 продолжает сборку Root7f/Pulse836;
это отдельное замыкание, новый digest ей не приписывается.

Сохранённые206native fixture files LinuxCalibration-f1 перенесены в короткий
локальный каталог C:/nmrec-windows/calibration-fixtures-f1/native. Первая копия
в длинный workspace cache не удалась из-за ограничений WindowsOpenSSH на пути;
её partial output не используется. Из реальных Classic/Branch fixtures подготовлены
по две explicit legacy/nmrec оболочки с одинаковым внутренним physical job SHA:
2trials,1candidate,2000Hz,фиксированный maximum_model_ticks20000. Python preflight
обоих физических jobs прошёл. Входы лежат в
C:/nmrec-windows/calibration-ab-inputs-f2, inventory фиксирует bytes/SHA.
Это подготовка A/B, а не выполненная пара или доказательство независимого Test.


Functional CalibrationAB-f1 controller подготовлен в отдельном control:
4native runs (Classic/Branch × explicit legacy/nmrec), schema3 scheduling CPU3
nice10, NativeProcessPolicy memory2GiB, общий Main reservation3GiB/512MiB disk/1slot.
Он ещё не запущен. Admission требует закрытого SDK-f2 и завершённого32-test gate,
а также закрытия его controller group и фактического свободного Main budget.
Контроллер повторно аудирует RunManifest6, сравнивает raw capture digests,
model revision, calibration status, ticks и model-time boundaries. Это ровно
одна функциональная пара на модель, без performance verdict.

Read-only проверка существующего archive volume registry Worker4 показала
свободные512MiB на device92. Это действующий
resource-reservations-archive-publication.sqlite3, использованный R0 Data4 gate.
Он может допустить небольшой новый archive/SMB check после отдельного
резервирования; объём крупного performance workload ещё нужно посчитать.
Регистры и лимиты действующих исследований не изменялись.


## Windows SDK admission и31native regressions

WindowsSDK-a8 успешно скомпилировала/слинковала Console и StorageComponents,
но её control завершился failed: переменная dependency inventories была
перезаписана списком link dependencies, и финальный Python guard вызвал.items()
у list. Исходный terminal не менялся. Отдельный read-only postconditions-v3
повторно проверил4018source files, все четыре дерева зависимостей до/после,
8-role closure, toolchain SHA, Release/O2 и private gflags link path. Его
Windows Job закрыт полностью. [Квитанция admission](RecordingWindowsSDKValidation-20261211-v1.json)
связывает успешные compile/link и независимую проверку, сохраняя исходный отказ.
Postconditions-v1 прошёл проверки bytes, но оставил descendant на выходе main;
backend закрыл owned Job и попытка осталась failed. v2 отказал при слишком
малом four-process cap для wrapper+recursive Git. v3 использует bounded16processes
и wrapper с FreeConsole/ожиданием всех Job members, без исключений или detach.

WindowsNative-a2 не начал tests:0xC0000135, приватные DLL не были включены в
loader PATH. PE import audit определил QtSerialPort/Boost/glog и их транзитивные
зависимости. a3 сохранил ещё один setup отказ: минимальному PATH недоставалоGit
для source_closure до native launch. a4 явно фиксирует7external DLL SHA,
приватные Qt/Boost/gflags/glog/zlib directories, offscreen platform и SHA Git.
Глобальный PATH и failed attempts не менялись.

[WindowsNative-a4:31/31](RecordingWindowsNativeValidation-20261211-v1.json),
без failures/errors/skipped, native423.021s, process433.627s, cooperative capture
completed,47observed modules, все native processes закрыты. SDK/source inventories
после tests не изменились. Это Root7f/Rdk82/Pulse836; поздний c7 recognition digest
increment не приписывается этому gate. Отдельно запущены два Windows calibrated-state
fixtures (a4); результат ещё ожидается.

Public native_calibration_worker.audit_execution получил optional explicit
proof_source и объединяет его с собственным checked output context, как pipeline
аудитор. Абсолютный original_input_path не открывается. Этот маленький Python
increment ещё требует frozen whole-suite проверки; полноценная передача input
proof dependencies через preparers/runner/RunManifest остаётся отдельной работой.

## Закрытые Linux capture и Data4 проверки; следующий input-context increment

SDK-f2 завершила полную Linux Release-сборку Console и native test executable.
[Native32](RecordingLinuxNativeValidation-20261211-v2.json) прошли без пропусков,
включая vector/stream raw recognition digest. [Functional Calibration A/B](RecordingCalibrationAB-20261211-v1.json)
выполнила четыре настоящих Console jobs: Classic/Branch × explicit legacy/nmrec.
В каждой паре совпали внутренний job SHA, physical model revision, ticks,
model-time boundaries, calibration status и исходный binary64 capture digest:
1404samples/4observations. Одна пара на модель не заменяет пять чередующихся
performance-пар каждого профиля. Все native/controller groups закрыты,
Main reservations освобождены.

[Windows calibration-a4](RecordingWindowsCalibrationValidation-20261211-v1.json)
завершила оба Classic/Branch N1_2000 tests; это SDK-a8, без позднего c7 callback.
[Frozen Python p15](RecordingPythonProofValidation-20261211-v6.json) прошёл141tests.
Новая Windows SDK-a9 отдельно собирает Root895/Pulsec7 и не меняет SDK-a8.

[Новый Data4 путь](RecordingData4Restore-20261211-v1.json) опубликовал и прочитал
три адресуемых по SHA объекта с четырьмя реальными RunManifest6 executions.
Linux restore и все четыре повторных аудита прошли. Linux attempt затем остался
failed из-за отсутствия matplotlib; это не скрыто и не исправлялось установкой
пакетов на сервер. Отдельный Windows p3 восстановил байты из Data4 readback,
повторил четыре аудита и независимо пересчитал raw recognition digest из
nmrec обоих моделей: по1404samples/4trials, точное совпадение с C++ capture.
Построены96Branch и128Classic PNG плюс SVG/PDF/derived primary JSON, без CSV.
Вручную просмотрены10 представительных PNG: Soma1/Soma2, LT overview/detail,
положительная область, foil и fresh confirmation. Это представительная проверка,
а не заявление о просмотре всех224PNG или окончательной визуальной приёмке.
Полный restore с независимыми файлами сохранён отдельно от analysis view.

В feature commit e04bf25176 добавлена передача explicit source envelope через
pipeline runner: проверяемый scope до preflight, ограниченный по байтам snapshot
carriers, portable native input, отдельная storage identity попытки, binding
native provenance к исходному process argument и portable archive inclusion.
Console объявляет recording-proof-sources-v1. Старые jobs/default не меняются.
Frozen p16 прошёл146из146Python tests для этого increment, без ошибок и пропусков.
Полный native source-job import/evaluation и восстановление нескольких поколений
зависимостей ещё предстоят. Полная R1–R4 приёмка, performance/memory gates,
окончательная смена default и интеграционные merge --no-ff пока не выполнены.

## Переносимый preparer и освобождение reader-ресурсов

В f022e1e0c8 preparer получил явный режим proof sources: декларации, source root
и обязательный лимит копирования. Он создаёт новый каталог с проверенными
carriers, подписанным source envelope и квитанцией подготовки; исходный physical
job SHA сохраняется. Старый режим вывода одного JSON-файла сохранён.

Реальный migration-a2 выполнил14преобразований и локальное R0-восстановление,
но при завершении Windows-процесса TemporaryDirectory пытался удалить открытые
frames.bin. Его completed terminal не принимается как чистая приёмка. Исправление
регистрирует owner finalizer после временного каталога и закрывает файловые/SQLite
handles перед удалением каталога. [Frozen p18](RecordingPythonProofValidation-20261211-v9.json)
прошёл149из149tests, включая отдельный процесс, который сохраняет оба вида индекса
до завершения интерпретатора. Пропусков и диагностик stderr нет.

[Migration-a3](RecordingLegacyMigrationValidation-20261211-v1.json) прошёл на
исправленном коде:12реальных recognition schema2 и2native probe CSV,
3854samples,14равных scientific audits после локального R0 restore.
Все206исходных файлов (83108692bytes) восстановлены побайтно. Процессы закрыты,
stderr пуст. Schema1 отдельно проверяется контрактными fixtures; неизвестные
исторические диалекты остаются R0. Для нового migration bundle публикация Data4
и повторный анализ опубликованного readback ещё не выполнены.

SDK-f3 завершила полную Linux Release-сборку с capability
recording-proof-sources-v1; compiler/native-test groups закрыты. Для применения
актуальных Python-изменений подготовлен и восстановлен отдельный полный
8-role controller source f022. [Сравнение исходников](RecordingCppSourceEquivalence-20261211-v1.json)
показало точное совпадение2785не-Scripts файлов SDK-e04 и controller-f022,
включая App, Tests, библиотеки, Bin и CMake/dependency inputs. Native runtime
продолжает явно указывать свой настоящий build source e04; controller указывает f022.

Source-input-a1 отказал до native запуска: управляющий сценарий передал
calibration criterion без обязательного Evaluate id. Попытка сохранена как failed.
Source-input-a2 добавляет только известный id post_anchor_target_whole_window_foil_v1
к тем же четырём полям окна и запускает подготовку через новый CLI. Проверка
использует Data4-restored calibrated package и отдельный перенос результата.
Её завершение ещё ожидается. Performance controls-a3 подготовлены для текущего
Python controller f022; все160native jobs остаются невыполненными до закрытия gate.


## Проверки после оптимизации повторного чтения

Source-input-a2 завершился успешно: четыре настоящих Evaluate-задания
Classic/Branch × legacy/nmrec, по702samples/2trials, одинаковые capture digests
и physical revisions внутри каждой пары. Четыре portable audits и проверки
archive inclusion прошли, все native process groups закрыты.

Writer-memory-a5 подтвердил VmHWM delta4.22/7.46/6.40MB для1/4широких
и256узких потоков, включая codec/allocator/readback. Python и C++ writers
получили настоящий ENOSPC в отдельных16MiB tmpfs/private namespaces;
строгий reader отказал, диагностический восстановил предыдущее закрытое
наблюдение. Пиковая память native model import/export этим не измерена.

Frozen p20:151/151Python tests, без ошибок и пропусков, все процессы закрыты.
Предыдущий p19 сохранён с одной ошибкой неподписанного persisted execution
fixture; исправлен fixture, обязательная проверка подписи сохранена.
Job-scoped disk index теперь повторно используется научным аудитом и manifest
summary; физические SHA проверяются при каждом аудите, изменение файла с
возвращённым mtime и переподписанный inventory покрыты regression tests.

Performance-a3 Classic-N0-2000 отклонён: пять пар, +16.85%median wall.
После оптимизации performance-a4 того же профиля:18.065slegacy/18.602snmrec,
+2.97%, порог5% соблюдён. Все обязательные данные и physics совпали.
В исходных пяти парах median full job bytes2802280→976389: экономия65.16%.
Остальные профили, полный Data4 migration readback и окончательная интеграция
ещё не принимаются автоматически по результату одного профиля.


## Последующие проверки и оставшиеся реальные дефекты

Windows SDK-a9 завершена обычной Release-сборкой; native-a5 прошёл32/32,
без failures/skips, процессы закрыты. SDK-a10 не имеет terminal, основной
процесс21440 с creation FILETIME134414483092243837 отсутствует; активных
компиляторов с её путями не обнаружено. Эта попытка не принимается. Новая
SDK-a11 собирается отдельно на4f4bc495a4, Console и все её зависимости,
BUILD_TESTING=OFF; test executable в этой попытке не строится. Запущен
отдельный скрытый controller25284/134414537193151112 с прежним bounded
Windows Job backend для дочерних инструментов. Старые SDK не меняются.

Data4 migration: опубликованы три проверенных объекта, повторно восстановлены
206исходных файлов/83108692bytes,14преобразований/3854samples. Linux reanalysis
и чистый Windows reanalysis-a2 совпали; просмотрены четыре waveform и два
дополнительных LT-detail PNG. Видны фактические input, Soma, LT, threshold,
spikes и отрицательный reset; положительная область показана отдельно.
Предыдущий renderer-a1 сохранил failed strict-stderr gate из-за сообщения
первой сборки Matplotlib font cache; a2 имеет пустой stderr.

SMB-fault-a2 прошёл baseline, задержки только собственных write, short-write+EIO
и ошибку close собственного файла. В close случае footer физически полон,
но recording status invalid и publication недопустима. Общий mount/соединение
не прерывались: это адресная client fault injection на настоящем CIFS.
A1 до создания fixture был отвергнут Main из-за попытки включить SMB write в
local reservation; a2 использует отдельный действующий volume ledger.

Python p22:155/155; p23:158/158, без skips/failures/errors, whole jobs закрыты.
В155 оптимизированы bounded frame cursors и uniform metadata batches с
проверяемым fallback на смешанные tiles. Дополнительные тесты защищают
signed-zero timestamp частей через frames и легальный mixed tiling.
В158 исправлен реальный consumer defect: *_trial_capture.json больше не
считается packet; reserved capture проверяется отдельно по schema/SHA.
Покрыты learned/stopped loaders, physical files/logical members и отказ
повреждённому capture либо другим malformed packets.

Performance-a5 Branch-N0-20000 отклонён:69.758slegacy/73.887snmrec,+5.919%.
После оптимизации metadata reader a6:69.657slegacy/72.867snmrec,+4.609%,
пять пар, все pre-text samples/physical snapshots совпали. Остальная a6
матрица ещё не завершена. Закрытые результаты других версий не подменяют
её полный итог.

Console Train/PostTune E2E: a1 обнаружил ошибку capture/packet loader,
a2 выполнил два matched Classic Train и один PostTune, но управляющая
проверка ошибочно ожидала calibration_status у PostTune execution.
PostTune имеет собственный post_tune_status; это исправлено в свежем a3.
A1/A2 остаются failed. A3 запускает восемь настоящих jobs, сравнивает raw
capture и физические snapshots, переносит результаты и повторяет audits.
Память native import/export оценивается честно как верхняя граница по VmHWM
целого процесса после импорта, расчёта и экспорта, отдельно от8MiB writer.

Ещё не закрыты: полный охват consumers/sinks (включая legacy stock-failure
report paths), отдельные model/metadata/file-count измерения и исторический
корпус; полная performance matrix; финальный source closure, default новых
preparers нового runner, пять no-ff integrations/push и develop sync.


## Проверки stock consumers и новый PostTune runtime

Реальная попытка Producers-a3 выявила missing_post_tune_peak только у nmrec:
MeasureGap читал пустой vector вместо bound reader. Исправление Pulse03a8821
использует NativeRecognitionSampleCursor; новый native ID сравнивает LT/Soma
и отвергает неверные declared counts. Root36d5ec2 закрепляет gitlink и33-й test.
Linux SDK-f4 и Windows SDK-a12 собираются отдельно, с обычными Release flags.
SDK-a11 отменена как superseded: собственный named Job закрыт после проверки
PID/creation identity и членства; все9members закрылись. SDK-a11 не PASS.

Python p24:158/158, skips/errors/failures0, whole process closed. Receipt v14.
stock_failure_reports больше не угадывает CSV и physical glob: общие
iter_probe_packets/probe_trace_path/artifact_scope, потоковый hash artifact;
для recorded report snapshot копируется проверенное namespace с контейнером.

Исторический s07-stock-threshold-pair-normal-a3 восстановлен из Data4 object
6d0820f92c13bf4e91f5b86b7e26da5957dfba991730fca3c64a31858bc71c1c:
12829920archive bytes,1370members,220742212expanded bytes. Original descriptor,
manifest SHA и все member hashes сохранены/проверены. StockConsumer-a1:11/11
реальных тестов четырёх controls, без skips/errors, включая сравнение legacy
CSV и явного standalone nmrec, capture SHA refusal и повреждённые timestamps.

StockConsumer-a2:12tests,1error в новой packed fixture. Fixture ошибочно
поместила aggregate Branch summary67890519bytes в bounded small-member path
с лимитом16MiB. Runtime TrainingJob всегда пишет aggregate summary отдельным
файлом; исправлена fixture, не увеличен memory/read budget. A2 остаётся failed;
свежий a3 должен проверить реальные packets/trace refs как логические members.

Подготовлена a7 matrix:16profiles/160native jobs, пять чередующихся пар, новая
C++ closure Root36d5/Pulse03a8821. Локальный controller последовательно ждёт
живую SDK-f4 binding, затем native33, затем Producers-a4 (8jobs), затемmatrix.
Каждый compute job заново проходит текущий Main/volume admission, CPU3/nice10,
собственные cgroups/каталоги, прежние memory/disk floors. Windows native-a6
ждёт конкретный SDK-a12 supervisor с проверенной creation identity.
Подготовленные или ожидающие gates не считаются passed.

Остаётся проверить source-job proof envelope именно в Calibration/PostTune
Python worker: pipeline Evaluate путь уже принят, но calibration worker ещё
не распаковывает timelearner_recorded_source_job. Полная совместимость всех
новых handoff этим не доказана. Также остаются model/metadata measurements,
полная matrix, финальный default и no-ff integration; full_R1_R4_acceptance=false.

StockConsumer-a3 завершился:12/12,failures/errors/skipped0,all processes closed.
Четыре actual controls совпали для legacy/standalone nmrec/packed packet+refs;
физические CSV/nmtrace members не создавались. Receipt StockConsumer-v2.
Это не заменяет ещё не выполненный full recorded report render/source audit.


## Полная сборка новой Pulse и следующие измерения

SDK-f4 закрылась успешно: обычный Release, Root36d5ec2/Pulse03a8821,
Console и Test_PulseLib_StorageComponents. Подтверждены whole-unit closure
и released Main lease; LinuxSDK-v4. Native33 запущен отдельно на новой сборке,
результат ещё ожидается. Windows SDK-a12 продолжает сборку.

С пяти прошлых performance series a4/a5/a6 независимо считаны все25pairs/
50jobs. IntermediatePerformance-v1 проверяет все pair primaries, порядок,
медианы wall/CPU/RSS/IO, physical counts и полную сумму wire categories.
Сохранены два превышения5%:Branch2k-a4(+5.339%) иBranch20k-a5(+5.919%).
Поздние a5/a6 уменьшили эти показатели до4.163%/4.609%; Classic2k-a4=2.973%.
Whole-job bytes уменьшаются на41.621/46.046/65.157% соответственно.
Для одиночной пробы физических файлов на1больше: это не положительная
проверка many-observation file-count gate. Wire model_objects уже сжаты и
не подменяют измерение expanded native XML deduplication.

Перед полной a7 matrix объявлен ManyObservations-a1: Classic/Branch,
legacy/nmrec,100реальных trials/job,400trials всего. Технические повторы двух
существующих source trials; duration/criterion/frequency/physics сохранены,
меняются только уникальные trial IDs и общий fixed budget200000ticks.
Требуются одинаковые35100samples/job, capture/physics, portable audits,
снижение native bytes/file count. Runtime/code source не меняется.

HistoricalCorpus-a1 работает в отдельном bounded Windows Job: все600реальных
probe CSV/JSON pairs из s07 corpus, dry-run, converter, независимые decoded-bit
и scientific scorer comparisons, R0 restore1370исходных members+converted.
Data4 publication/restore и plots для этого полного корпуса ещё не пройдены.
Частичный progress не выдаётся за acceptance.

Root pre-push отклонил4raw JSON validation inputs (7777846bytes). Пользователь
разрешил пересоздать только два неопубликованных documentation commits.
Сохранена backup/recording/pre-archive-fix-20261211; source/Rdk/Pulse SHAs
не менялись, кодовый Root36d5 остался предком. Новые documentation commits:
d89541ee53d5 и28e15b43a8cb. Полный history guard от опубликованногоfe7dda
прошёл; diff содержит только4raw files→4archive descriptors. Root push ждёт
публикации этих4объектов и SHA readback; ValidationInputArchive-a1 выполняется
между Producer-a4 и остальными gates. Hooks/опубликованная история не менялись.


## Закрытые реальные producer, model и many-observation проверки

Linux native33 прошёл33/33 без failure/error/skip; XML IDs сверены с объявленным
набором, Main released, native/outer groups закрыты. Producer-a4 затем выполнил
все8Train/PostTune jobs. Pre-text capture и физические XML/snapshots совпали
в каждой паре;8portable audits и inventory inclusion прошли. Новая Pulse
устранила actual missing_post_tune_peak. ProducersValidation-v1 и Native-v3.

ManyObservations-a2:4реальных Evaluate jobs,100trials/35100samples каждый,
400trials всего; policy A/B сохранила все данные/physics,4portable audits.
В native subtree Classic:108files/35123736bytes→11/2679106;
Branch:108/32317439→11/2467852. Это89.81%меньше файлов и92.37%/92.36%меньше
native bytes; не whole-job или independent scientific Test claim. A1 не
выполнил физику из-за неверных аргументов measurement controller; сохранёнfailed.

ModelReferenceAccounting проверил persisted transport metadata и execution
inventory всех4nmrec Train/PostTune jobs: каждый действительно хранит8unique
model members, всеstored lengths/SHA совпали. Raw exact repetitions avoided:
ClassicTrain66.05%,BranchTrain67.45%,ClassicPostTune92.22%,BranchPostTune92.23%.
В PostTune основной повтор — class_definitions(25references); graph включает
вложенные identity/storage/cache слои. Коэффициенты относятся к точным
producer-serialized objects до compression; payload compression и trace
учтены отдельно. Отдельный коэффициент private images/caches не выдумывается.

HistoricalCorpus-a1 локально закрыл600/600конверсий и2160600samples,1370original
members восстановлены побитово;596valid/4invalid observations сохранены.
HistoricalData4-a1 опубликовал4objects, заново восстановил все originals и
converted, повторил600scorers и decoded-bit SHA. Всё совпало, Main/volume
leases released; HistoricalData4Validation-v1. Windows plotting-a1 читает
только скачанные SHA-verified опубликованные objects, новый restore и
converted nmrec; визуальная проверка ещё ожидается.

ValidationInputArchive-a1 отказал на threaded git lstat приTasksMax16, до
Data4 writes. A2 ограничил Git preload/index до1thread только внутри своего
процесса и опубликовал4objects; a3 опубликовал и SHA-readback проверил все8input
JSON(11478760bytes). По дополнительному разрешению пользователя пересозданы
три документационных commits:5423ff456d0c,655a32019ab5,003bbf59a2dc. Rootfeature
пushed безforce; code/runtime SHA и опубликованная история не менялись.
Сырые model inputs отсутствуют в этихтрёхкоммитах; GitArtifactPolicy описывает
дальнейшую публикацию только небольших деклараций/квитанций иarchive refs.

Performance-a7 не запустил физику: actor и sdk указывали на один read-resource,
ledger верно отверг duplicate declaration. В новой a8 декларации совпадающие
read/read paths объединены; конфликтующие access modes не скрываются.
A8local BranchN0-2000:+3.126%,BranchN0-20000:+2.490%,BranchN1-2000:+2.280%.
Каждый результат —5alternating pairs/10jobs, все capture/physics совпали;
ещё13profiles иWindowsnative33 ожидаются. Ниmatrix,ниdefault,ниR1–R4целом
пока не приняты. Final no-ff integration/develop sync ещё не выполнялись.

HistoricalData4Plots-a2: fresh restore опубликованных Data4 objects завершён;
1370 originals проверены, шесть контрольных графиков просмотрены. Все четыре
выбранные пробы сохранили valid=false. A1 сохранён как superseded, его whole
Windows Job проверенно закрыт. Квитанция RecordingHistoricalVisualValidation-v1.
Полная приёмка R1–R4 и финальные merge пока не выполнены.

ProjectHistory-a1: 1/1 explicit closed-tree save-point fixture, no skips/errors;
10 logical files / 6 unique contents, all 3 history entries and differing states
preserved. Production R0 create/restore, not GUI SaveProject execution. Whole
Windows Job closed; RecordingProjectHistoryValidation-v1.
Windows native-a7 queued behind actual a6 supervisor handle: 20 existing native
tests for graph boundaries at 2000/20000, attach failure, inherited activity/local
frequency and owner policy at 20000. Declaration is not execution evidence.

Windows SDK-a12: full Release/O2 Console + StorageComponents завершены, whole
build Job закрыт, последняя Root36d5ec/Pulse03a8821. SDKValidation-v3; native33
запущен отдельно и пока исполняется.
Performance-a8: actual readback первых7profiles + all10native closures/profile
и released Main leases проверены. ClassicN0-20000: -1.959%; ClassicN1-2000:
+2.642%. Все7 укладываются в5%; 9profiles остаются.
WireSourceQualification-v1: 63/67 recorded C++ source files unchanged, включая
все20 Rdk wire/contract files из выполненного portable13. Это qualification
по exact bytes, не новый test run. Четыре changed producer/transaction sources
не объявлены покрытыми этим wire receipt.
ModelAnatomy-a2: hashes четырёх actual Train/PostTune inputs проверены; отдельно
посчитаны native_xml, identity, class definitions, 27 derived private classes,
caches и вложенные source_solo/source_recognition. В PostTune два одинаковых
набора private classes; категории canonical projection перекрываются и не
складываются. Actual stored object savings остаются в ModelStorageAccounting.
A1 сохранён: его список nested source keys был неполон; для этой категории
используется только a2. Все собственные Windows Job processes закрыты.

Windows Native-a6: actual 33/33, failures/errors/skips=0. XML IDs совпали с
объявленными33, whole Job закрыт, runtime capture completed. Root36d5ec/Pulse03a8821;
NativeValidation-v3. После закрытия a6 автоматически начался отдельный native20
a7 на той же immutable SDK. Не считать его уже пройденным.
Main read-only recheck 15:20 MSK: Jump12 /home/user/timelearner-refactor свободен
(1slot/24GiB RAM/96GiB disk). Elder всё ещё занят; M40 Main disk budget=0.
Legacy Nmsdk-experiments registry на Jump12 для допуска не используется.

Jump12-a1 отказал до передачи основного пакета: CPU controller не delegated,
cpu.max отсутствует. Whole unit закрыт, Main lease released. A2 явно использовал
affinity CPU31/nice19, RLIMIT_CPU120s, whole cgroup2GiB/32tasks и1800s wall;
CPU quota не заявляется. Запуск выполнен в /home/user/timelearner-refactor с
допуском действующего Main, а не свободного legacy Nmsdk-experiments ledger.
Jump12-a2: 158/158 actual Python tests на source7e6929, no failures/errors/skips;
оба unit закрыты (MainPID0/empty cgroup), обе Main leases released.
Квитанция RecordingPythonJumpValidation-v1. Нативная физика этим не проверялась.

JumpCross-a1: actual C++ writer→Python reader и Python writer→C++ reader,
по5samples, largest history140001, append/prefix replacement/empty reset и
signedzero восстановлены побитово. C++ executable SHA921a7e91… из выполненного
portable-f9 (Rdk82e296a), Python7e6929. System resolved libraries проверены
до/после; loaded-process attestation и scientific/native verdict не заявляются.
Whole unit закрыт, Main lease released. CrossLanguageJumpValidation-v1.
Performance-a8: все8local profiles прошли5%; ClassicN1-20000 ratio0.998148.
Actual80nativeclosures/Main releases проверены collector readback. Начаты
8SMBprofiles, полнаяmatrix иrollout остаются незакрытыми.
Target refs fetched: все origin/dendr_timelearner являются ancestors текущих
feature heads. Root e51baba4, Rdk33e9b664, Pulse48bfa118, Basic2927cad5,
Bin74d1ca74; перед final integration refs проверить снова. Merges не выполнены.

SMB-a8 первый профиль отказал до Main/volume reservation идоnativejobs:
/mnt/disk4tb представлен autofs+effective CIFS, guard ошибочно требовал1row.
Wholegroupзакрыт, leases не создавались; SMBPreflightRefusal-v1. В новых a9
SMB профилях выбирается mount с st_dev фактического archive directory; требуются
cifs иточный //10.245.1.17/disk4tb. Provider0:92/mount581 записан в readback.
Source calculation/writer/workloads не менялись;8local-a8 не перезапускаются.
Первый SMB-a9 BranchN0-2000:5pairs/10jobs, actualpretext+physics равны,
medianratio1.038535(+3.854%), within5. Все10nativegroups/outerclosed, Main и
volumeleases released. Итого9/16profiles accepted;7SMBещёисполняются/ожидаются.

SMB-a9 BranchN0-20000:4completepairs+9nativejobs, pair5legacy не получил
performance snapshot; physical run завершён, но profile не принят. Все9native
groups/outerclosed, Main/volumeleasesreleased. PerformanceCaptureRefusal-v1.
Причина — ready появился послеmonitor poll идоack. ContainedRunner теперь
повторно вызывает monitor на удерживаемом процессе передack (1c2c0082d2).
Native calculation/recording wire не менялись. Atomic race fixture c6766053.
JumpCapture-a1 на c676:161/161 actualpositive tests (158+3realcgroup cases),
noerrors/skips. Старый runner воспроизвёл именно performance_metrics_incomplete
как ожидаемыйnegativecontrol. Wholegroupsclosed/Mainreleased; RaceValidation-v1.
Новый Python actor c676 восстановлен отдельно на Worker4; SDK4 не меняется.
Семь незавершённых SMBprofiles объявлены a10 в freshdirectories, sourceCpp36/
Pulse03/Rdk82 иsignedphysicaljobs прежние. Первые9acceptedprofiles сохраняются
с их исходными source identities; объединённый final report пока не принят.
ProducersData4-a1: R0публикация3objects(2077777bytes), freshrestore483files,
8portableaudits equal иpackagedinventoryequal. Всеbytesпроверены, Main/volume
released. ЭтоR0архивобоихlegacy/new, некоэффициентэкономииnmrec writer.
Квитанция RecordingProducersData4Validation-v1; новыхphysicalрасчётовнет.

Windows native-a7: additional20/20 passed, no skips/errors/failures; actual XML
and complete Windows Job closure verified. WindowsNativeExtendedValidation-v1.
New recording_prepare --matrix preserves all32 physical job signatures and
uses nmrec only in this explicit new preparer; --legacy creates a fresh attempt.
RolloutPreparerValidation-v1: actual168 Python tests (158 recording +10 real
cold-template matrix cases), source89de235e, no skips/errors/failures.
Initial Windows 8.3-path fixture expectation failure is retained in the receipt;
production ArtifactResolver was unchanged.

SMB ClassicN1-f2000-a10: four pairs/ten native jobs, post-native audit refused
artifact_container_changed_during_verification. Wholegroups closed, Main/volume
released; IdentityRefusal-v1. The original metadata tuple was not saved and
is not reconstructed. Actual strict reanalysis is declared in fresh a11.
ArtifactResolver now pins fstat after open and retains SHA/post-read identity/
pinned-frame checks; no automatic retry or weakened immutable-source rule.
Negative control reproduces old pre-open-stat failure. OpenHandleValidation-v1:
Windows170 and frozen Jump12-170 actual tests passed with no skips/errors;
Jump Main released and whole unit closed. An intermediate local run passed
assertions but changed source before final snapshot and was not accepted.
Last ClassicN1-f20000-a10 runs independently; all accepted prior profiles remain
bound to their original source identities. C++/writer/physics are unchanged.

Final performance: all16profiles/80pairs/160nativejobs accepted, max slowdown4.28093%.
Replacement a11 includes exact two-read/strict pair5 recovery, preserving original
failure. Data4 performance metadata: threeobjects103522bytes,146files restored
exact and80pairs revalidated. Wholejob filesizes reduced41.6169..77.2895%;
Probe model snapshots grew0.535..1.673%, reported separately from Train/PostTune
exact-object savings. Allgroups closed/Main+volume released.
Four child target/develop noff merges published and remote SHAs verified; Root
7d739a1c pins accepted gitlinks. All three unchanged gitlinks fetched from origin.
Final source qualification/acceptance/new-preparer default docs prepared; Root
noff publication and final ref readback remain the release operation.
