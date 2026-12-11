# Пауза реализации R1–R4 по указанию пользователя

Дата: 07.12.2026. Пользователь попросил временно остановиться и сохранить
консистентную точку продолжения. Реализация не завершена, приёмка не объявлена.
Новые расчёты и сборки на время паузы не назначать.

## Git и рабочие каталоги

Изолированный корень:
`C:/Users/Bakhshiev/.codex/worktrees/nm-recording/nmsdk-git`.
Root: `work/recording/01-policy`; Rdk: `work/recording/02-wire`;
PulseLib/BasicLib: `work/recording/04-producers`. Изменения сохранены в этих
feature branches и отправлены в origin. Последний предыдущий root checkpoint:
`7b5666638507480152abb0da030b5fce5e2ba2d7`; текущий pause commit добавляет
Python report/member IO и исправление converter unprepared header.
Точные child heads закреплены gitlinks этого commit:

- `Rdk`: `b0b1903ed38619c347b546ffbc01f065eb52246c`.
- `Libraries/Nmsdk-PulseLib`: `24f829d40ea50b6eb660fa1fb69afd7834f700d1`.
- `Libraries/Rdk-BasicLib`: `4d488d4334dc76ffddd384060c0c5cd617a5b957`.
- `Bin`: `c16b5a3d05a6ea8c2b8fc2cbbf76c2d02ebb1116`.

`origin/dendr_timelearner` и согласованные develop не интегрировались:
необходимые scientific/performance gates ещё открыты. Default — legacy.
Основная пользовательская autoPreset и Axone не изменялись. Единственный
ожидаемый untracked каталог `dependencies/` — собственные glog/gflags для
локальных checks; не добавлять его в Git. Build/cache trees игнорируются.

## Завершённые проверки

- [v17](RecordingTechnicalValidation-20261207-v17.json): 78 Python tests,
  11 C++ contracts, без ошибок и пропусков. Windows MSVC/Qt5 compile checks
  Console jobs, Basic Double/Int templates и native model test translation unit.
  Это не полная Windows SDK и не исполнение новых native model tests.
- [Linux v4](RecordingLinuxValidation-20261207-v4.json): 114 tests на rootd9b3febb,
  без ошибок и пропусков. Main lease освобождена, whole cgroup закрыта.
- [Native18 v2](RecordingNative18-20261207-v2.json) и
  [8 A/B пар](RecordingProbeAB-20261207-v1.json) выполнены ранее на root72b5a846,
  до последних LT/UStatistic/revision/borrowed-history изменений. Не переносить
  этот PASS на новую версию. Пять пар/SMB/performance gate не выполнены.
- [Миграция 88](RecordingMigrationNative88-20261207.json): 29646 samples,
  88 converters dry-run/convert/read/scorer; local R0 restore 529/529 exact files;
  scorer до/после/после restore одинаков. Исходные CSV/JSON bytes сохранены.
  Classic/Branch графики построены напрямую из nmrec, без автоматического CSV;
  два overview просмотрены. LT/threshold/spike графики этим не приняты.
  Data4 публикация и большой исторический корпус ещё не проверены.

В первом migration-native18-a1 один unprepared packet был явно отклонён из-за
пустого baseline и объявленных CSV Soma columns. Это сохранённый отказ,
а не PASS. Исправление использует строго объявленный header только при
observation=null; migration-native18-a2 приняла все 88, complete не фабрикуется.

## Остановленные серверные процессы

На M40 остановлены **только** собственные группы:

- `Recording-SDK-20261207-a7`, unit
  `timelearner-98f26cd1-17d7-4be9-a5bd-65f998ac0649.service`.
  Rootd9b3febb/Rdkd52f6987/Pulse3337f0b/Basic4d488d4.
- `Recording-SDK-20261207-a8`, unit
  `timelearner-f17dfcc5-3401-4826-88fe-c4030daf4828.service`.
  Root7b566663/Rdkb0b1903e/Pulse24f829d/Basic4d488d4.

Ни у одной нет successful terminal. Обе попытки прерваны по запросу паузы;
их partial build logs/source/cache/runtime сохранены, native tests не выполнены.
Kernel/manager closure проверены; две Main leases recovered только после
закрытия точного bound worker и всех descendants. После этого M40 Main reserved
slots/memory/disk = 0. [Квитанции](RecordingPauseClosures-20261207.json).
Чужие процессы, каталоги и leases не затрагивались.

Пути M40 для каждой попытки `ID`:
`/media/user/Data/TimeLearnerRefactor/{source-ID,build-ID,runtime-ID}`,
`controls/ID`, `readbacks/ID`. В controls сохранены request/sources/packets,
`user-pause-20261207.json`, `pause-closure-and-reservation.json`.
Не выдавать наличие executable или partial link за принятую SDK.

На .4 выполнен только read-only опрос: Main свободен; marker Data4 подтверждён.
Новых .4 jobs, публикации или резерва для продолжения не создавалось.
Существующий disk-only ledger публикации:
`/home/user/Nmsdk-experiments/resource-reservations-archive-publication.sqlite3`;
его capacity не менять и не создавать обходной pool. На .8/.14 вычислений нет.

## Точные точки продолжения

1. Прочитать исходный [R0–R4 план](NeuroModelerRecordingReductionPlan-20261206.ru.md),
   [wire/API](RecordingWireApi-20261207.ru.md), [журнал](RecordingProgress-20261207.ru.md)
   и этот checkpoint. Проверить HEAD, tracked status, origin refs всех children.
2. Обновить fleet/Main admission: все серверы выделены дендритному исследованию;
   только отдельные owned dirs, реальные резервы, cgroups, nice10, CPU/memory/disk
   limits, frozen actors, python -B. Доступ .4 разрешён пользователем при аккуратном
   параллельном допуске. Исходные пользовательские деревья не переключать.
3. Собрать новую полную SDK в свежем namespace от текущего exact Git closure.
   Предыдущие a7/a8 не изменять ради исправления нового запуска. Шаблоны requests
   и source packs находятся в локальной cache ниже; framework/tools фиксированы.
4. Выполнить native regression Queue deferred revision/cancel before prepare:
   `NativeRecordingLifecycle/DeferredRevisionReferenceCanQueueAndCancelBeforePrepare`;
   два model-store случая
   `SingleRate/NativeArchive/FactoredTransportPreservesNativeGraphAndRejectsBadObjects/0`,
   `/1`; native18 и новую A/B матрицу на actual LT/readouts/shared UStatistic.
   Проверить streaming recognition reset/preserve, TP/FP/FN/TN, Calibration/PostTune6.
5. Закрыть оставшийся код: embedded composite primary CSV и inline recognition
   proof exports; controller/audit/PostTune adapters; addressed diagnostics
   budgets (сейчас непустой список явно rejected); independent policy flags и
   explicit legacy rollback; model-object packing; SaveProject save-point dedup;
   оставшиеся raw CSV/glob consumers. Привязка UStatistic и LT уже реализована,
   но comprehensive actual runtime acceptance не завершена.
6. Закрыть IO faults, memory/codec/import-export peak budgets, крупные закреплённые
   Classic/Branch/historical corpora, пять alternating pairs local+SMB ≤5% median,
   Data4 publication→restore→reader/scorer/plots и итоговую requirements matrix.
7. Только после полной приёмки — default новых preparers нового runner;
   child merge --no-ff/push dendr_timelearner, root exact gitlinks/build/merge
   --no-ff/push, согласованный develop sync и проверка origin closure.
   Rebase/squash/cherry-pick/force push запрещены.

Локальная cache:
`.structtrain-cache/recording-linux-20261207-a1/`:
`sdk-a7`, `sdk-a8`, `sdk-a7-pause`, `sdk-a8-pause`, `python-a6-readback`,
`migration-native18-a1`, `migration-native18-a2`, `probe-ab-a1-readback`,
`native18-a2-gate`, `native18-a2-readback`. Корпус migration-a2:
`tree/` — оригиналы/packets/converters; `r0/` — closed bundle;
`restored/` — 529 verified files; `plots-Classic/`, `plots-Branch/` — отчёты.
Последний Windows CTest JUnit: `build-recording/recording-v15.xml`;
его 11 binaries не менялись при Python v17. Все checks завершены до pause commit.
