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
