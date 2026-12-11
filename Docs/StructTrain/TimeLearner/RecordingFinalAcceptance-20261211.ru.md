# R1–R4: приёмка сокращения записей NeuroModeler

Основание — [исходный план R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Функциональная приёмка, bounded-memory/IO проверки, полная performance matrix
и опубликованное восстановление закрыты. Новый preparer допускается как
стандарт новых заданий нового runner. Git-выпуск связывается с no-ff merge,
содержащим этот акт, и отдельной проверкой опубликованных refs.

## Выполненные требования

| Этап | Реализация и проверенное свойство | Доказательства в этом каталоге |
|---|---|---|
| 0 | Изолированное дерево; реестр физических и логических sinks; источники Classic/Branch и S07/W04 закреплены архивными SHA; пользовательский autoPreset и исследования не изменялись | RecordingSinkRegistry; RecordingArtifactPolicy; RecordingHistoricalData4Validation-v1 |
| 1 | Явная сессия и effective policy, оболочка задания, capabilities до вычисления, recording_invalid отдельно от физического результата; прежние bare jobs сохраняют legacy | RecordingPythonJumpValidation-v1; RecordingCaptureReadyRaceValidation-v1; RecordingRolloutPreparerValidation-v1 |
| 2 | nmrec-v1, little-endian typed values/binary64, bounded chunk/tiling, streaming SHA и индекс на диске, deflate1/none, строгий reader и диагностический prefix | RecordingWireApi; RecordingPortableContractValidation-v1; RecordingWireSourceQualification-v1; RecordingCrossLanguageJumpValidation-v1 |
| 3 | Общие trace_io/ArtifactResolver, legacy CSV и nmrec, потоковые time/peak/event validators, явный export/materialize; source-status и неполнота не превращаются в положительную научную оценку | RecordingRolloutPreparerValidation-v1; RecordingStockConsumerValidation-v2; RecordingLegacyMigrationValidation-v2 |
| 4 | Реальные Train/Probe/Calibration/Evaluate/PostTune, controller events и адресные квоты; streaming recognition и точные histories; UStatistic Double/Int, форма, standalone/shared, Reset | RecordingLinuxNativeValidation-v3; RecordingWindowsNativeValidation-v3; RecordingWindowsNativeExtendedValidation-v1; RecordingProducersValidation-v1; RecordingSourceInputValidation-v1 |
| 5 | Объекты модели по SHA точных сериализованных bytes, shared refs, строгие import/identity и отказы bad/missing refs; обязательные snapshots сохранены | Четыре NativeArchive Factored/Packed Classic/Branch cases в native33; RecordingModelStorageAccounting-v1; RecordingModelAnatomyValidation-v1 |
| 6 | Per-trial packets, controller records и model objects — logical members; управляющие файлы отдельны; explicit materialize; каждая save point сохраняется при точной дедупликации | RecordingManyObservationsValidation-v1; RecordingProjectHistoryValidation-v1; RecordingProducersData4Validation-v1 |
| 7 | Отдельный converter, dry-run/source SHA/roundtrip/receipt; известные probe CSV, recognition1/2 и объявленные UStatistic layouts; неподдержанные диалекты остаются R0 | RecordingLegacyMigrationValidation-v2; RecordingHistoricalData4Validation-v1; RecordingHistoricalVisualValidation-v1 |
| 8 | Пять alternating pairs во всех 16 profiles, +5% gate, раздельные объёмы/CPU/RSS/IO; новый preparer и явный rollback | RecordingPerformanceValidation-v1; RecordingPerformanceData4Validation-v1; RecordingOpenHandleIdentityValidation-v1 |

## Фактический охват

Linux native33 и Windows native33 выполнены на Root36d5ec2a/Pulse03a8821/
Rdk82e296a/Basic4d488d4/Binc16b5a3. В каждый набор входят исходные 18 recording
regressions: семь NativeTrainingService, пять NativePostTuneOwnerPolicy,
два NativeWallSchedule и четыре NativeTrainingTermination. Дополнительный
Windows native20 закрывает GraphBoundary10, OwnerPolicy20k2 и inherited8.
Для каждого набора сохранены точные IDs, observed inventory, testsRun и skipped;
пропусков и ошибок в принятых наборах нет. Эти перекрывающиеся числа не суммируются.

Portable13 и Python132 — отдельная техническая проверка; позднейшие Python158
на Jump12, Python161 с реальными cgroups/negative control race и Windows168
с четырьмя архивными cold templates имеют собственные source identities.
Отрицательные и неудачные попытки сохранены. Повторный monitor перед capture-ack
исправляет потерю OS metrics при позднем ready, не меняет физику или wire.

Память writer: измеренные приращения VmHWM 4218880, 7458816, 6402048 bytes
не превышают 8 МиБ в заявленных wide/narrow случаях, включая codec/readback.
Это не лимит памяти всей модели: native import/export и analysis резервируются
отдельно; performance peak RSS охватывает native процесс с import/export.
EACCES/ENOSPC проверены фактически; slow/short/close/EIO на реальном CIFS —
контролируемая клиентская fault injection, без отключения общей сети исследований.

## Восстановление и графики

Реальные Train/PostTune A/B: восемь jobs; pre-text samples и physical XML равны,
восемь portable audits и packaged inventory прошли до и после Data4 restore.
Опубликованы три R0 objects, восстановлены все 483 исходных файла побайтно.
Calibration и source-input Evaluate проверены отдельно. Many-observation партия:
четыре Evaluate jobs, по 100 trials/35100 samples, physics и counts совпадают.

Исторический S07: 600 conversions, 2160600 samples; все 1370 исходных файлов
восстановлены точно; 596 valid/4 invalid сохранены после повторного scorer.
Отдельная legacy партия: 14 conversions/3854 samples, published restore и scorer
согласованы. W04 BranchDynamics сохранён через R0, не выдан за поддержанный CSV.
Фактические контрольные графики с входами/Soma/LT/threshold/spikes просмотрены;
там, где legacy LT не записан, он остаётся недоступным. Положительные и
отрицательные физические результаты не подменены технической приёмкой формата.

## Ограничения интерпретации

Коэффициенты R0/XZ, trace, model objects и metadata имеют разные знаменатели.
Canonical anatomy категории private images/caches/nested states пересекаются:
их нельзя складывать. Сокращение 108→11 файлов относится к native subtree
100-trial Evaluate, а не к любому одиночному job. PostTune portable output
в отдельных случаях имеет на три физических файла больше из-за управляющих
записей; это не скрыто общим процентом. GUI SaveProject не исполнялся:
проверены действующий FixSavePoint и точное R0-восстановление закрытой истории.

## Производительность, архив и выпуск

Все 16 profiles / 80 alternating pairs / 160 actual native jobs приняты.
Медианное время в каждом профиле укладывается в +5%; максимум +4,281%.
Полный размер файлов задания меньше на 41,617…77,290%; trace меньше на
47,642…82,504%. В простых Probe-снимках model representation, напротив,
увеличилась на 0,535…1,673%; real Train/PostTune object reuse измерен отдельно.
Это не универсальный коэффициент архивного XZ или любых snapshots.
Раздельные CPU/RSS/IO/bytes/files и категории приведены в
[отчёте A/B](RecordingPerformanceReport-20261211.ru.md).

Вспомогательные performance metadata опубликованы тремя R0 objects
(103522 bytes); все 146 файлов восстановлены точно, все 80 пар повторно
проверены. Полные физические Train/PostTune/Calibration и исторические
корпуса имеют собственные Data4 restore proofs, указанные выше.

Исправление initial reader identity фиксирует открытый дескриптор вместо
потенциально устаревшего pre-open stat; SHA, post-read identity и pinned-frame
проверки сохраняются. Windows170 и frozen Jump12-170 прошли без skips/errors.
Negative control воспроизводит отказ прежнего reader. Исходная metadata tuple
неудачного SMB чтения неизвестна; отдельный строгий аудит сохранившихся bytes
и последней пары подтвердил совпадение native close SHA и физики. Неудачный
profile не засчитан benchmark; его fresh replacement прошёл пять пар.

Нативные исходники и сборочные сценарии полностью совпадают с принятыми SDK4/WindowsSDK12;
изменённые Python-файлы связаны со своими фактическими qualification commits.
[Source qualification](RecordingReleaseSourceQualification-20261211-v1.json)
не является новой сборкой или прогоном всех случаев на одном Git SHA.

[Новый preparer и rollback](RecordingNewRunnerRelease-20261211.ru.md)
сохраняют старый prepare, bare jobs и конфиги. Для новой попытки используется
явная --legacy политика; существующие данные не переписываются.
[Git closure](RecordingGitClosure-20261211.ru.md) фиксирует принятые child merges
и точные gitlinks; окончательные origin refs проверяются после публикации
содержащего этот акт Root merge. Сам документ не заменяет Git readback.
