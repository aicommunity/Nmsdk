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
