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

7 C++ contract tests, 36 Python tests, skipped=0. Полный список test IDs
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
2. Подключить runtime capability gate, preparers и RunManifest6;
   дополнить общие resolvers во всех затронутых consumer/snapshot путях.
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
