# Реализация R1–R4: состояние рабочего дерева

Это исторический срез первого foundation commit. Актуальное продолжение:
[RecordingProgress-20261207.ru.md](RecordingProgress-20261207.ru.md).

Основание: [согласованный план](NeuroModelerRecordingReductionPlan-20261206.ru.md)
и его детализация в чате реализации. Приоритет — скорость; общий формат
NeuroModeler, TimeLearner и UStatistic. R0 существует независимо от новой записи.

## База

Root origin/dendr_timelearner: c4d4ea59c49d62c3f0384cc4334334aaf4fef7e4.
Rdk: 33e9b664306b49ad93d2fd7886c249f1026407fa.
PulseLib: 48bfa11879afeca5c9381e77efbeb2d5236b606b.
Bin: 74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93.
Rdk-BasicLib: 2927cad5a7456b301217b7abb228f12c9a359ea9.

Изолированный Root: C:/Users/Bakhshiev/.codex/worktrees/nm-recording/nmsdk-git.
Рабочая ветка: work/recording/01-policy. Пользовательская autoPreset не переключалась.

## Реализованный фундамент

- recording_policy.py: строгая policy/schema1, обязательные данные,
  адресная диагностика с двумя бюджетами, подписанная оболочка задания,
  отдельная проверка заявленных runtime capabilities.
- trace_io.py: физические frames, bounded zlib level1/raw, SHA256 заголовка
  и исходного payload, последовательность, terminal counters, потоковый индекс.
  Strict reader требует terminal и отсутствие хвоста; диагностический reader
  сохраняет корректный префикс и причину отказа. complete означает целостность
  физического контейнера, а не научную полноту наблюдения.
- test_recording_foundation.py: 12 тестов, включая перебор всех мест обрыва
  и однобайтовых повреждений небольшого контейнера. Выполнены успешно,
  skipped=0. Это автономные проверки формата, не научная приёмка.

Физический frame header: <QHHQQQQII, затем SHA256[32], затем stored payload.
Поля: seqno/type/codec/stream/trial/schema/revision/raw_bytes/stored_bytes.
Magic NMRREC01. Codec0=raw, codec1=zlib. Types1–8 зарезервированы под
семантические записи; их payload-контракт ещё не реализован. Terminal65535
содержит <QQ: число предыдущих frames и сумму их raw_bytes. Верхняя граница
payload1МиБ проверяется перед распаковкой. Спецификация пока рабочая.

## Оставшиеся обязательные этапы

1. Конечный реестр sinks и измеренный корпус. Для каждого sink указать
   файл/владельца/trigger/схему/потребителей/байты. Обязательные группы:
   Branch dynamics; оба audit/PostTune; ProbeEvidenceWriter; recognition JSON;
   UStatistic; ModelArchive; SaveProject/History.xml. Измерения ещё не выполнены.
2. Реализация Rdk RecordingPolicy/TraceSchema/ITraceSink/RecordingSession,
   C++ writer/reader, bounded semantic payloads и cross-language fixtures.
3. Console envelope/capability advertisement, recording status и RunManifest6.
   Сейчас библиотека оболочки не подключена к запускателю: старый runtime
   не объявляется поддерживающим новый формат.
4. Единые ArtifactRef и observation adapters Python, потоковые аудиторы,
   scorer/report builders, явный CSV export.
5. Producers Train/Probe/Calibration/Evaluate и Classic/Branch diagnostic
   adapters; streaming recognition с отдельным sample counter и observation3;
   UStatistic Double/Int, новый RecordingFormat и legacy defaults.
6. Content-addressed model transport с прежними strict native imports;
   упаковка малых observations и save points без потери логических путей.
7. Converter известных legacy схем с dry-run, исходными hashes и R0 provenance.
8. Native regressions18, матрица Classic/Branch×N0/N1×2000/20000,
   lifecycle/IO faults, model roundtrip, Data4 restore, контрольные рисунки,
   пять A/B пар local/SMB и отчёт памяти/скорости/объёма/числа файлов.
9. Только после приёмки включить default для новых jobs; выполнить
   дочерние merge --no-ff/push, затем Root gitlinks/проверки/merge --no-ff/push.
   Согласованные develop синхронизировать merge-коммитами.

Новый recording пока не подключён к физическому расчёту. Этапы R1–R4
не объявляются завершёнными; default не изменён. Полная scientific и native
приёмка и финальные merge остаются обязательными.
