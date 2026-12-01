# План рефакторинга TimeLearner

> Действующая политика с 14.11.2026: тяжёлые результаты и полные галереи хранятся в [архиве M40](ExternalExperimentArchive.ru.md), в Git — код, настройки, компактные метаданные и проверяемые `*.archive.json`. Указания ниже о сохранении primary/изображений непосредственно в Git описывают прежний снимок и больше не применяются к новым публикациям. Исходные научные наблюдения и контрольные суммы пакетов сохраняются.

Принят пользователем 25.10.2026. Полная постановка включает код Classic/Branch,
storage physics, измерения, export/import, pipeline и документы. Научный PASS
8/8 не является условием завершения. Нормативные решения: [Decisions](Decisions.ru.md).
Фактическое выполнение: [ImplementationStatus](ImplementationStatus.ru.md).

Уточнение пользователя01.12.2026 к порядку опытов: приоритет моделям без
дополнительной LT-мембраны. Возможное ухудшение из-за задержки и размытия
пиков остаётся гипотезой; LT-варианты не исключаются из матрицы.
Повышение их приоритета требует опровергающих данных соответствующего
семейства. [Условия сопоставимых проверок](ModelProfilePriorities-20261201.ru.md).
Исходный объём плана, допуски и работающие опыты этим не меняются.

Дополнение пользователя 16.11.2026 к этапу 12: поддерживать два отдельных
описания работающих алгоритмов в DOCX для Classic и Branch. Критерий включения
TP ≥ 1 и TN ≥ 2; качество обучения и уникальные foil указывать отдельно.
Группировать сходные алгоритмы в семейства, показывать общую часть, различия
и их подтверждённое влияние. Обязательны формулы, блок-схемы, UML, объяснения,
реальные примеры и несколько уровней детализации. [Источники и порядок
обновления](AlgorithmDescriptions/README.ru.md). Документы актуализировать по
ходу этапов; при конкуренции с экспериментами отложить вёрстку, сохранив
эксперименты приоритетом. DOCX и рисунки хранить во внешнем архиве M40.

| Этап | Изменения | Приёмка |
|---|---|---|
| 0 | --no-ff merge текущих PulseLib, Bin, root в develop; согласовать gitlinks | child commits опубликованы до root, чистая closure |
| 1 | evidence ledger с августа, режимы, property inventory, defect status, script blobs | вывод прослеживается до SHA/path, old/new gates разделены |
| 2 | изолированный deploy root для всех targets; runtime manifest; Reports exception | две сборки не перезаписывают runtime; metadata/ссылки доступны через Git, payload — из проверенного архива M40 |
| 3 | строгая схема analyzer/scorer, IDs, completeness, timestamps, arbitrary N; полные soma/stimulus traces для визуальных отчётов | permutation invariant, malformed/incomplete не дают PASS; все soma и фактические входные импульсы доступны без обрезки |
| 4 | native storage/lifecycle fixtures; graph, caches, dt coefficients, reuse/load/growth | одинаковый effective graph и отклик, без learner-specific wakeup Build |
| 5 | ModelSpec + LearnedSoloState + RecognitionState; полный native export/import | asymmetric/heterogeneous roundtrip, обнаружение потерянных узлов/связей |
| 6 | общий event-driven controller и topology adapters без смены цели | compatibility A/B сохраняет решения на контрольных случаях |
| 7 | valid measured peaks; signed residuals; bounded L/N/R searches; revision invalidation; optional C | no-peak, nonmonotonic, bounds, quantization, C/dt и stale-input tests |
| 8 | idempotent parallel conversion, transactional PostTune, honest threshold calibration | save/load/rollback, реальный threshold confirm, frozen hash |
| 9 | единый root Scripts package, CLI, report/plot generator и адресный config adapter; удалить старые scripts | нет wrappers/альтернативных запускателей; история извлекается по manifest; читаемый visual report строится production-командой |
| 10 | typed ConditionSpec, owned worker leases, fail-closed Git publisher; обязательные visual assets | duplicate/crash/timeout/push-failure tests; отсутствие требуемых графиков не позволяет объявить новый отчёт полным |
| 11 | исторический replay, cold, v1/v2 A/B, order/ITI, режимы и модели; визуальная проверка всех паттернов | полные observations, валидные negative и unresolved отдельно; временные графики всех soma с наложенными реальными входными импульсами в читаемом масштабе |
| 12 | актуализировать root/PulseLib/Bin docs и ClDesc; historical errata | одна поддерживаемая спецификация, нет ссылок на удалённый CLI |

## Физика и lifecycle

Build/Calculate/Reset возвращают true. Build→AfterBuild→Reset и Init→Reset
учитываются в реальной среде. Native scheduler рассчитывает детей; controller не
выполняет вложенный Calculate. Изменения применяются до импульса между пробами.
Probe reset затрагивает plant, а не весь learner. Uniform параметры задаются
storage-образами, learned overlay сохраняется после growth/load. Проверяется
конечный граф, internal indices и derived coefficients, а не только XML readback.

## Математическая цель и алгоритм

CapturedPerInput и фиксированный ref N−1 сохраняются. Default amp abs tolerance
1e-5, relative off, min measurable amp 1e-6, SyncTolerance из config (default .02).
Oscillation/slack/dead-tip exit — BestEffort, а не Exact. Модель времени предлагает
кандидата; отсутствующий пик не заменяется модельным доказательством.

```text
capture finalized valid references on declared initial model
measure reference timing
while declared probe/model/wall-time budget remains:
    select Classic round-robin or Branch reverse input
    collect native full-burst observation
    if invalid: bounded recovery or explicit unresolved stop
    propose legal L; evaluate actual timing
    normalize N0 integer count or N1 bounded positive Rs
    invalidate measurements affected by the edit
    commit input with local certificate
fresh verify all inputs, then record certificate for this model hash
```

Bisection не предполагает глобальной монотонности. При нескольких кандидатах
сначала сравниваются нарушения timing tolerance, затем amplitude tolerance,
суммарный нормированный остаток и стоимость edit. Отсутствие bracket или budget
не доказывают PhysicalInfeasible. N0 хранит реальные amplitudes/repeatability и
полный revision; cap 128 оценивается по остатку. N1 проверяет per-input numerical
bounds и суммарные фактические conductances, без требования общего Rs interval.
C-trim off остаётся обязательным baseline. При trim effective persegment C0 не
заменяется parent scalar/fallback; heterogeneous ratios сохраняются.

## Передача и оценка

Model export, parameter overlay и controller checkpoint различаются. Mid-probe
resume не обещается. Экспорт включает morphology, classes/profiles, links, Ns,
TipRs/C, dt, inhibition, targets, threshold provenance и conversion origin.

```text
export Train state → native construct/import/reset → effective graph readback
→ semantic fingerprint comparison → frozen evaluation
```

RecognitionState вычисляется из immutable solo state; повторный conversion не
умножает Rs снова. PostTune snapshots explicit model state, выполняет candidate
probe и commit либо rollback. Сертификат связан с конкретным hash. Same-Matrix
calibration и независимый frozen Test имеют разные protocol IDs. Candidate
threshold подтверждается реальным прогоном; silent 7/8 не объявляется detection.

## Pipeline и интерфейсы

CLI: inventory, preflight, prepare, train, export, calibrate, evaluate, analyze, report,
publish, history. Import не запускает работу. Новые команды вводятся по мере
реализации; отсутствие команды не маскируется пустым успешным stub.

Разделяются ModelSpec, ProbeSpec/Observation, TrainingCertificate, CalibrationResult,
RunManifest и ConditionSpec. Execution, validity, training, calibration, evaluation
считаются независимо. Полные observation IDs/schema/complete/censored обязательны
для нового verdict. Legacy adapters сохраняют unknown вместо выдуманных данных.

Runner: immutable sources/runtime → preflight → reserve → Train → validate →
export/readback → calibration → frozen Test → strict analysis → Git publication.
Diagnostic Test незавершённого Train маркируется отдельно. Publisher проверяет
каждый child push и reachability до root publication. Исторические scripts
удаляются после миграции; manifest хранит repo/fullSHA/path/blob.

## Проверки и merge

Уточнение пользователя 07.11.2026 к этапам 3/7/8/11: Train измеряет максимум
отклика закреплённого за входом импульса; Test оценивает реакцию на весь паттерн.
Отделить проверку принадлежности отклика от выбора его наибольшего максимума.
Несколько меньших локальных максимумов не делают выбор автоматически
невалидным. Требование «число максимумов равно числу импульсов» — предположение
конкретного метода сопоставления, а не общий физический закон и не общая цель
обучения. Не заменять его безусловным глобальным максимумом при широких окнах.
Убрать раннее завершение измерения по спаду на 15% из нового проверенного
пути: дождаться полного окна. Связанные schema/verifier/readers/references
менять согласованно, сохраняя исторический смысл прежних данных. Test сохраняет
общий максимум как характеристику, а классификацию проверяет по реальным
спайкам, включая late responses. Конкретные файлы, ограничения и адресные
проверки: [PeakMeasurementContractReview](PeakMeasurementContractReview-2026-11-07.ru.md).

Дополнение пользователя 29.10.2026: обязательные визуальные отчёты входят в
приёмку новых экспериментов. Для каждой ожидаемой пробы каждого паттерна и всех
soma нужны крупные временные графики мембранного потенциала с наложенными
фактическими входными импульсами. Полное окно сопровождается увеличенными
фрагментами, достаточными для анализа амплитуд, формы, задержек и узких импульсов.
Мелкая сводная сетка не заменяет индивидуальные читаемые графики.
Проверяемый целевой формат: отдельная панель 1920×960 px и vector SVG/PDF
12×6 дюймов, шрифт не меньше 12 pt; overview дополняется временными zoom-панелями.
На zoom один native timestep должен занимать не меньше 8 px; при длинных
пробах добавляются панели, а не уменьшается масштаб. При общем Y-range,
скрывающем слабый ответ, обязателен подписанный detail с исходными амплитудами.
Приёмка включает открытие реальных рисунков: одного размера файла или DPI
недостаточно для подтверждения различимости импульсов, формы и задержек.
Проверять фактический масштаб отображения: полноразмерные панели доступны
из index напрямую, а уменьшенный preview не заменяет визуальную проверку.
Запись проверки указывает trial/soma/view, формат и масштаб просмотра;
неразличимые детали требуют дополнительных zoom-панелей и повторной приёмки.
Нормативная детализация: [VisualTestReports](VisualTestReports.ru.md).

**Актуализация 14.11.2026:** перед продолжением научного плана вынести результаты
в `/media/user/Data/Nmsdk-StructTrainExpArchive` и заменить историю origin и всех
рабочих копий на локальной машине, Elder, M40, Windows `.8` и ранее использованной
`.14`. Точные данные сохраняются до удаления из Git. Нормативный порядок и
архивный контракт: [ExternalExperimentArchive](ExternalExperimentArchive.ru.md).
Ниже сохранена предыдущая политика 30.10 для прослеживаемости; положения о
compressed primary в Git и запрете переписывания истории больше не действуют.

Прежнее уточнение пользователя 30.10.2026 о хранении: source Git должен оставаться
компактным. В нём публикуются lossless compressed primary data, полные модели,
конфиги, события/метрики, runtime/code manifests и выбранные контрольные figures.
Все требуемые крупные графики по-прежнему строятся, но полный переносимый report
хранится как воспроизводимый кэш на M40. Receipt связывает его с raw hashes,
версией renderer и runtime; потеря cache компенсируется регенерацией из Git.
Наличие только абсолютного пути к утраченным первичным данным не допускается.
Не публиковать полный PNG/SVG/PDF набор каждого implementation gate в source Git.
Уже опубликованная история сохраняется без переписывания. Контракт нового
bundle/extract/regenerate пути и проверки входят в этапы 2/9/10/11/12.

Обязательны Classic/Branch, N0/N1, N=1/2/4/>4, mode0/1, storage/load/reuse/growth,
Neuron structure0/1/2, используемые физические классы/LT/inhibition combinations,
2000/20000 Hz, reset/continuous, Ctrim off/on, все PostTune, malformed observations,
order/ITI, worker crash, suffix binaries и Git push failure. Сборки и experiments
только на серверах через jump, результаты только через Git.

Дополнение пользователя07.11.2026: разрешено попробовать дополнительную
Windows-машину `user@10.245.1.14`, SSH по ключу, исходная копия
`C:/Projects/Nmsdk`. [Изолированная подготовка](WindowsWorkerBootstrap-20261107.ru.md)
не меняет пользовательскую копию и не заменяет обязательную Linux приёмку.
Сначала реальная сборка; допуск к экспериментам — после проверки native runtime,
DLL/provenance и управления процессами. Успешный compile сам по себе не
подтверждает переносимость Linux scheduler, /proc capture или scientific pipeline.

Этапы выполняются в отдельных ветках от develop. Merge после приёмки через --no-ff
в изменённых дочерних repo, затем root. Непроверенный этап не объявляется закрытым.
Новые axonal/nonlinear модели и common A* остаются отдельной научной работой.

## Уточнения по завершённым engineering controls 01.11.2026

Объявленное complete observation window и физически достаточное post-stimulus
окно различать. На N0 controls последние EPSP ещё затухают при закрытии окна;
это не доказывает отсутствие последующих ответов или достижение rest-state.
Для scientific/frozen robustness протокола обосновывать длительность по
эффективной модели и реальным трассам; отдельно проверять late responses.
Не заменять это универсальным числом timestep или требованием всех каналов=0.
Исторический replay сохраняет исходное окно; его расширение относится к новому
протоколу и не отменяет визуальные августовские наблюдения.

До запуска учитывать объём primary data и временных копий вместе со сборкой.
Случай нехватки места normal N0 сохранён как отменённая попытка.512MiB gate
известного engineering corpus не заменяет ресурсные leases полного scheduler.
Разрешение пользователя удалить ненужные логи/сборки выполнено адресно:
[операция и границы](ServerCleanup-2026-11-01.ru.md). Ограничение повторяющейся
диагностики в самих legacy-компонентах остаётся открытым пунктом; maintenance
удаление не означает исправления источника роста логов.
