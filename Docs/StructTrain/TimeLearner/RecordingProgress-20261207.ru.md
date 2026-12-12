# Реализация R1–R4: промежуточный технический срез

Основание: [согласованный план R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Это состояние реализации, не полная приёмка и не разрешение включить default.
Проверенные исходные SHA приведены в [первом срезе](RecordingImplementationStatus-20261207.ru.md).
Пользовательская autoPreset не переключалась. Ветка dendr_timelearner
Rdk-BasicLib создана от закреплённого gitlink и опубликована; branch hint
добавлен в .gitmodules. Интеграционных merge непроверенного выпуска нет.

## Реализовано

- Rdk: RecordingPolicy, TraceSchema, ITraceSink, RecordingSession,
  ChunkTraceWriter/Reader, FileRecording с Unicode-путями и эксклюзивным
  созданием файлов. Закрытие проверяет контейнер и каждую запись индекса.
- Синхронный nmrec-v1: zlib level1/raw, SHA256 header+raw payload,
  terminal counters, фактические binary64 timestamps, float64/int32,
  tiled samples/snapshots. Матрицы имеют компактные dimensions/row-major.
  Registry схем ограничен 256 streams и 128 КиБ сериализованной metadata;
  превышение явно инвалидирует запись. Предел RSS ещё нужно измерить.
- Python: строгая policy и подписанная оболочка, физический и семантический
  reader, корректный диагностический префикс без положительного verdict,
  единый адаптер native probe CSV/nmrec и явный CSV export.
- Console: opt-in Train/Probe/Calibration/PostTune/Evaluate; общий job sink.
  Legacy default сохранён. Адресная компонентная диагностика пока отвергается
  до расчёта; недействующие параметры не принимаются молча.
- PulseLib: отдельный sample counter, callbacks вместо накопления native vector,
  общий vector/streaming validator. Внешнее observation3 хранит ссылку;
  старые observation1/2 и публичные встроенные proofs сохранены.
  Истории записываются при побитовом изменении, включая знак нуля.
- UStatistic: независимый RecordingFormat, DoubleMatrix/IntMatrix,
  shape revisions, Reset без смены run identity, standalone/shared session API,
  отказ raw mode при averaging/skip/manual настройках. Ошибка записи отражается
  в RecordingState и не превращается в false lifecycle-метода.
- Общий модельный transport: объекты точной сериализации по SHA256,
  qCompress/zlib level1, checked refs и ограниченная распаковка; C++ и Python
  раскрывают объект до прежних строгих native import/model identity проверок.
  Console применяет его явно в новой политике; legacy модельные файлы прежние.
- Converter: явные native probe CSV, UStatistic time-values/index-time-values,
  recognition observation1/2; dry-run, SHA источника, receipt, повторное чтение
  и проверка числовых битов. Конверсия не выдаёт себя за native execution.
- Аудит записи проверяет exact artifact closure, подпись оболочки, job binding,
  policy, lifecycle, статус и счётчики. Копирование источника сохраняет весь
  проверенный namespace с объектами и контейнером.

## Фактические технические проверки

7 C++ contract tests, 46 Python tests, skipped=0 (локальная проверка v4). Полный список test IDs
формирует recording_validation.py. C++ compile checks охватывают четыре
Console job translation units, UStatistic Double/Int instantiation,
recognition executor/validator, calibrated proof encoders и ModelIdentity.
Это не полная сборка SDK и не 18 native recording regressions.

Дополнительный Linux-only suite test_owned_python_job запущен на Windows:
testsRun=19, skipped=0, 4 failures и 11 errors (включая subtests). Он не прошёл:
проверки используют /proc, st_blocks, POSIX paths и symlink privileges.
Его результат не включён в положительные 36; нужен реальный запуск Linux.

Продолжение: на .4 из отдельного замороженного каталога b74f7ed2a51a…
выполнены все 67 tests (36 recording + 12 legacy statistic + 19 owned Python),
skipped=0, failures=0, errors=0. [Фактические IDs и результат](RecordingLinuxValidation-20261207.json).
Cgroup ограничена 1 ГиБ/64 tasks; wall 4,90 с, все процессы закрыты,
Main reservation освобождена. Единственный stderr process_error — ожидаемый
отказ повторной записи result.json в
test_cli_from_another_directory_preserves_source_and_refuses_output_collision.
Он просмотрен вместе с исходником теста; scientific verdict не выдавался.

На архивном Classic-пакете source SHA
1c8d50628e7eea87c2bad230428526000802ec73e9627bd5d7d7f414bb69e05c
(4 812 359 исходных байт) выполнены C++ → Python и Python → C++ transport
roundtrip с одинаковым semantic hash. 9 ссылок соответствуют 7 уникальным
объектам: 2 172 250 raw referenced bytes против 1 838 462 unique bytes.
C++ transport с объектами — 341 809 байт; Python — 341 816. R0-qCompress
исходника — 323 020 байт: преимущества над R0 по размеру на этом случае нет.
Native import этого восстановленного пакета ещё не выполнен.

## Оставшиеся обязательства до выпуска

1. Завершить реестр sinks и измерения Classic/Branch/исторического корпуса
   раздельно по trace, component state, моделям, metadata и сообщениям.
2. Выполнить native end-to-end проверку подключённых runtime capability gate,
   recording_prepare и RunManifest6. Дополнить resolvers во всех consumer/snapshot
   путях и композицию с checked-file-source.
3. Реализовать фактические LT potential/output/threshold readouts и источники
   каналов без добавления LTMembrane и без дополнительных Calculate.
4. Подключить controller events, Branch dynamics и реальные Classic/Branch
   audit/PostTune sinks, адресные diagnostic budgets и привязку UStatistic
   из графа к общей сессии. Проверить каждую новую настройку на sink.
5. Общий ArtifactRef, пакет малых logical members, disk index и materialize;
   уменьшить число per-trial файлов и учесть SaveProject/History save points.
   Текущие отдельные model objects ещё нужно упаковать, это не конечный R4.
6. Полная сборка Windows/Linux; native18 и обязательная физическая матрица,
   model roundtrip heterogeneous/asymmetric, streaming peaks/plateaus,
   lifecycle и IO faults; зафиксировать testsRun и skipped.
7. Пять чередующихся A/B пар local/SMB, RSS/CPU/IO/размер/число файлов,
   Data4 publish → restore → scorer → plots и просмотр контрольных графиков.
8. Только после всех ворот включить default для новых preparers нового runner;
   дочерние merge --no-ff/push, точные root gitlinks, проверки замыкания,
   root merge --no-ff/push и согласованная синхронизация develop.

Физические решения, поиск, порядок расчёта детей, частоты и критерии
распознавания не меняются. Корректные FP/FN и отрицательные исходы поиска
сохраняются результатами. Существующий R0 сохраняет исходные байты и provenance.


## Продолжение реализации 7 декабря

Индекс проверенных frames и закрытий observations перенесён из Python-словарей
в видимые временные файлы: устранены предел 65536 frames и рост RAM по их числу.
Проверены 70000 записей и закрытия trials в несовпадающем порядке.

Основной native probe audit теперь обрабатывает samples за один проход;
plateau и isolated-window состояния сохраняются между chunks. На архиве
SHA e0be9f70fbb55949007510f7a2c5503217386ae706452a032bee0734ee3221c8
сравнены 88 проб и 328 мутаций: ноль различий результата и причины отказа.
[Квитанция сравнения](RecordingStreamingProbeParity-20261207-v2.json).
Это повторный анализ старых данных, а не новый прогон native18.

Runner принимает явную recording_policy или заранее подписанную оболочку.
До запуска проверяет help capabilities recording-envelope-v1 и nmrec-v1,
требует contained process, отклоняет неподключённые diagnostics и комбинацию
с checked-file-source. Старые jobs/default не меняются. Manifest6 сохраняет
policy, attempt identity, контейнер/index и проверенные счётчики; при отсутствии
положительного audit статус остаётся unverified. Повторный аудит проверяет
оболочку и замыкание. Новый recording_prepare пока только opt-in.

Миграция UStatistic получила int32, явные units и dimensions, row-major.
Тест 280000 целых значений проходит через несколько chunks; timestamp -0
сохранён побитово. Unknown units/shape, fractional integer и overflow дают отказ.
C++ и Python model store повторно используют существующее сжатое представление,
если распакованные точные байты совпали; stored hash относится к фактическому
представлению. Проверены альтернативные deflate-представления.

[Техническая проверка v4](RecordingTechnicalValidation-20261207-v4.json):
46 Python + 7 C++ tests, failures/errors/skipped=0. Это не полная приёмка SDK.
Полная сборка M40 ведётся в собственных source/build/runtime каталогах:
одна закреплённая CPU, nice=10, MemoryMax 4 ГиБ и Main reservation.
Попытка a3 остановилась на 66%: проекция PulseLib не содержала Deploy/Include.
Ошибка сохранена; a4 включает Deploy библиотек. Задания исследования не менялись.


Сегментированные истории recognition подключены к writer/reader C++ и Python.
Writer хранит count+SHA двух префиксов, добавляет изменившиеся элементы частями,
при изменении прежних битов выполняет явный reset. Устранены копии предыдущих
историй в recording adapter и риск одного event больше chunk. Сами исходные
native histories и одна реконструированная научная проба относятся к отдельному
бюджету execution/reader. Sample callbacks executor пока получают временные vectors.
[Двунаправленная проверка](RecordingHistoryCrossLanguage-20261207.json): пять
samples, история до 140001 элементов, append/prefix rewrite/clear/signed zero.
[Проверка v5](RecordingTechnicalValidation-20261207-v5.json): 48 Python + 7 C++,
нет failures/errors/skipped. Фактический [реестр sinks](RecordingSinkRegistry-20261207.ru.md)
содержит также неподключённые legacy writers и ограничения измерений корпуса.


Recording/native-service boundary теперь удерживает исключения нового sink
в RecordingStatus. Внешние Train/Probe/Evaluate/Calibration loops проверяют его
на границе native tick; ошибка IO не становится false из lifecycle компонента.
При доступном назначении пишется отдельный подписанный recording-failure.json
с recording_invalid, причиной и без физического/scientific verdict. Manifest6
сохраняет recording_invalid и запрещает положительную публикацию. Проверены
fault boundary, отдельный physical_result=null и независимый Python golden hash.
Подпись использует прежний CanonicalModelDataSha256: чистая функция вынесена
из ModelIdentity.cpp в CanonicalModelData.cpp без изменения её байтового алгоритма.
Изолированные C++ checks теперь выбирают Qt5/Qt6 явно; Windows Qt5 повторно собран.
[Проверка v7](RecordingTechnicalValidation-20261207-v7.json): 49 Python + 7 C++,
нет failures/errors/skipped; записаны также SHA трёх contract executables.
Полная native IO fault/physics матрица остаётся обязательной до выпуска.


Полная Linux SDK сборка Qt6/GNU13.3 на M40 завершилась на замыкании
root b74f7ed2a51aca12d2c1ff27d170591c66e11d4f (Rdk105562ac, Pulse6535dc5,
Basic368670d, Binc16b5a3). Оба targets Console/StorageComponents собраны;
source/framework/actor guards прошли. На этом runtime выполнены все 18
recording regressions: testsRun=18, skipped=0, failed=0, JUnit time=73.282 s,
полная cgroup closure, Main lease освобождена. [Квитанция](RecordingNative18-20261207.json).
Native inventory повторно проверил 88 физических packet/CSV pairs и 6 aliases;
138 пар trial/Soma доступны для графиков. data_complete=false сохраняется из-за
заданных отрицательных/незавершённых наблюдений; это не замена их результатов.
Две stderr-строки — ожидаемые runtime provenance из ConsoleLikeInit.cpp;
они просмотрены по фактическому исходнику. Это legacy/default native gate,
а не новая nmrec A/B приёмка и не полная сборка более поздних изменений.

На .4 повторён набор из опубликованного c47c5483: все 80 Python tests
(49 recording + 12 statistic + 19 owned Python), skipped/failures/errors=0,
6.75 s, memory limit 1 ГиБ. [Результат](RecordingLinuxValidation-20261207-v2.json).
Резерв Main освобождён, процессы закрыты. Ожидаемый stderr от collision-test
совпадает с прежним проверенным отрицательным CLI сценарием.

Начата инфраструктура R4: Python append_member и semantic reader для type8,
точные raw bytes, части с offsets и SHA, уникальные пути в дисковом SQLite,
общий ArtifactRef для обычного файла и nmrec member, дисковый cache проверок
и явный materialize. Проверяются изменённые binding/bytes, missing parts,
перестановки/дубли, источник короче/длиннее и изменение CRC при сохранённых stat.
[Техническая проверка v8](RecordingTechnicalValidation-20261207-v8.json) содержит
56 Python tests и прежний неизменённый C++ JUnit v7. C++ member API/readback,
подключение producers/consumers и уменьшение числа файлов ещё не выполнены;
это инфраструктурная часть, а не завершённый R4.


C++ common API получил AppendArtifact и ArtifactMemberReader. Метаданные type8
содержат path/sha256/source_status; payload parts имеют offset/total/meta length.
Уникальность logical paths обеспечивается временной дисковой hash table,
расположенной в каталоге job. Память списка путей не растёт с числом members.
Close проверяет все member bytes/SHA/границы/итоговый счётчик вместе с frame index.
Двунаправленный [cross-read](RecordingMemberCrossLanguage-20261207.json) проверил
2003 members (1200016 bytes), пустые и Unicode-данные, большой member и отказы
при missing/repeated/interleaved/content-changed/duplicate-path frames с новыми
корректными frame SHA. Fixture имеет ровно два физических файла после Close.

В Windows contract CMake явно включён /utf-8 и добавлен hex assertion пути.
Первоначальные символы замены в выводе оказались code-page отображением stdout:
сырые UTF-8 bytes исходного и нового контейнера совпадают. Предыдущий контейнер
также прошёл независимую hex-сверку; данные не были повреждены.
[Проверка v9](RecordingTechnicalValidation-20261207-v9.json): 57 Python + 8 C++,
нет failures/errors/skipped. C++ consumers, рабочие producers и публикация
logical members ещё не подключены. Полная scientific/performance приёмка впереди.


R4 producer/consumer checkpoint: Evaluate per-trial JSON, Train/Probe packets
и `.nmtrace`, composite group/index JSON и точные CSV mirrors публикуются как
members общего контейнера только при явной новой политике. Train/Probe до
выбора terminal prefix используют один дисковый spool; после успешной упаковки
он удаляется, при сбое сохраняется для диагностики. Legacy путь прежний.
Общий scoped resolver обслуживает JSON loaders, recognition metrics,
learned/stopped/characterization auditors и composite primary mirrors.
Readback/copy переносит контейнер один раз без автоматического materialize.
Проверяются namespace collisions, подпись execution и каждый member binding.

В C++ добавлен TraceSemanticReader: проверка policy/schema/trial lifecycle,
типов и размеров tiles, точных timestamp bits между частями, snapshot parts,
event timestamps, observation/run counters, members и duplicate JSON keys.
FileRecording::Close использует его до публикации. Новый CTest
`recording_semantic_reader` отвергает 16 semantic mutations с пересчитанными
frame SHA/footer. [Проверка v11](RecordingTechnicalValidation-20261207-v11.json):
63 Python и 9 C++ tests, без failures/errors/skipped в этом объявленном наборе.
Отдельный `test_composite_primary` локально: 12 passed, 1 error — Windows
WinError1314 при создании symlink. Этот сценарий не засчитан как пройденный;
требуется выполнение на Linux вместе с обновлённым исходным замыканием.

UStatistic: явное подключение общей сессии проверяет raw settings до записи;
замена владельца закрывает прежнюю собственную сессию. Ошибка raw averaging,
skip/interval/manual settings и IO делает общую сессию invalid, сохраняя
успешный возврат lifecycle метода; Double/Int template compile проверен.
Автоматическое подключение компонентов графа к job ещё не реализовано.

Полная приёмка R1–R4 не объявлена. В частности, composite native archive пока
содержит embedded CSV, proof export распознавания сохраняет inline массивы,
LT readouts/адресная component diagnostics и project save-point dedup впереди.
Нужны обновлённая полная SDK/native проверка producers, scientific A/B матрица,
пять пар local/SMB, измерение памяти и Data4 restore. Default остаётся legacy;
интеграционные merge --no-ff в dendr_timelearner ещё не выполнялись.


Следующий checkpoint: [v14](RecordingTechnicalValidation-20261207-v14.json) —
70 Python + 11 C++ tests, failures/errors/skipped=0. Добавлены disk ordinals
полных SHA model revisions и [двунаправленный cross-read](RecordingRevisionCrossLanguage-20261207.json).
RecordingGraphBinding подключает raw UStatistic к общей сессии, закрывает
observations до EndRun и снимает привязку при любом выходе. LT readout сохраняет
actual potential/output/threshold с mask доступности без дополнительного Calculate.
Отсутствующий сигнал имеет unavailable source и NaN ordinate, а не физический 0.
Interleaved streams используют общий ограниченный пул batches. Эти новые native
пути проверены contracts/Windows syntax; полная SDK/native проверка ещё впереди.

Python probe reader разделяет один verified disk index между logical observations;
100 trials больше не вызывают 100 полных проходов контейнера. Добавлен явный
recording_materialize с бюджетом и receipt; Calibration/PostTune runner поддерживает
опциональную оболочку и manifest6. Их реальный native end-to-end ещё не принят.
Добавлены два native model-store roundtrip теста (2000/20000 Hz); пока пройдена
компиляция, исполнение не засчитывается. Default остаётся legacy.

На предшествующем замыкании root72b5a846/Rdkf2a81a69 выполнены полная Linux SDK,
[107 Python tests](RecordingLinuxValidation-20261207-v3.json), повторные
[18 recording regressions](RecordingNative18-20261207-v2.json) и
[8 native A/B пар](RecordingProbeAB-20261207-v1.json): 158408 samples каждого
протокола совпали по binary64 после legacy CSV decode, physical packets и expanded
snapshots совпали. Это не сравнение до текстового экспорта и не пять performance
пар: на отдельных high-rate cells время хуже 5%, gate не пройден. Число файлов
на одно-trial jobs выросло 7→9; уменьшение файлов на крупном корпусе ещё не доказано.
Все собственные remote groups закрыты и Main leases освобождены; чужие исследовательские
задачи не изменялись. Полная R1–R4 приёмка и интеграционные merges остаются впереди.


[Linux v4](RecordingLinuxValidation-20261207-v4.json) на rootd9b3febb:
114 tests, skipped/errors/failures=0; источник восстановлен в отдельный actor,
SDK source не использовался одновременно для записи сборки и Python проверки.
После whole-cgroup closure Main lease освобождена. Stderr collision fixture
проверен как ожидаемый отрицательный CLI результат.

[Техническая v15](RecordingTechnicalValidation-20261207-v15.json): 73 Python +
11 C++ tests. LT consumer получает paired float64/int32 observations из общего
дискового индекса, проверяет actual timestamp bits, source bindings и обе closure;
unavailable не превращается в 0 и не даёт положительный scientific verdict.
Изменение external potential source закрывает LT segment и открывает следующий.

Исправлено преждевременное требование готовой recording reference в recognition
Queue: actual model revision известен только после подготовки. Добавлена native
регрессия cancellation before prepare (пока Windows syntax, выполнение ожидается).
Новый synchronous borrowed-history callback исключает временное копирование полных
stimulus/spike histories в каждом recorded native sample; старый vector path сохранён.
Сегментированный encoder сравнен на одних исходных bits через vector и getters:
контейнеры побайтно одинаковы, включая reset, signed zero и широкую историю.
Полные proof JSON exports пока остаются отдельным незавершённым направлением.


Пауза 07.12.2026 по явному указанию пользователя. Изменения зафиксированы в
feature branches; незавершённых интеграционных merges нет. Точка продолжения,
версии, проверки, cache paths и незакрытые обязательства:
[RecordingPauseCheckpoint-20261207.ru.md](RecordingPauseCheckpoint-20261207.ru.md).
Обе собственные SDK build groups a7/a8 остановлены, whole-cgroup closure проверена,
Main leases освобождены. Их partial outputs сохранены без SDK/native PASS.
[v17](RecordingTechnicalValidation-20261207-v17.json): 78 Python + 11 C++;
[88 migrations](RecordingMigrationNative88-20261207.json) с 529 exact local restores.
Probe report loader читает nmrec и logical CSV members через общий streaming IO;
явный portable report копирует бинарный контейнер вместо автоматического CSV.
Data4 publication/performance/последняя native scientific матрица ещё впереди.
