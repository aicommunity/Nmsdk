# R1–R4: таблица приёмки выпуска 11.12.2026

Функциональный объём принят: 20/20 требований проверок закрыты. Пункт Git-выпуска связывается с опубликованным Root merge, содержащим этот акт, и readback origin refs. Подробные source identities, test IDs, counts и границы доказательства — в квитанциях; перекрывающиеся наборы не суммируются.

| Требование | Фактическая приёмка и границы | Доказательство |
|---|---|---|
| Изоляция и замыкание | Полные SDK Linux/Windows; все child merges сохраняют trees | [RecordingReleaseSourceQualification-20261211-v1.json](RecordingReleaseSourceQualification-20261211-v1.json) |
| Wire/API и отдельный status | Little-endian typed nmrec-v1, lifecycle, seqno/hash/terminal; strict/prefix | [RecordingWireApi-20261207.ru.md](RecordingWireApi-20261207.ru.md) |
| Legacy и capabilities | Прежние inner signatures; wrapper/capability отказ до calculation | [RecordingOpenHandleIdentityValidation-20261211-v1.json](RecordingOpenHandleIdentityValidation-20261211-v1.json) |
| Mandatory raw capture | Никакого skip/average; pre-text bit digests всех 80 пар равны | [RecordingPerformanceValidation-20261211-v1.json](RecordingPerformanceValidation-20261211-v1.json) |
| Bits/целые/Unicode/wide/prefix | Portable13 и actual cross-language Jump; специальные значения не превращают scientific invalid в valid | [RecordingCrossLanguageJumpValidation-20261211-v1.json](RecordingCrossLanguageJumpValidation-20261211-v1.json) |
| Память writer | VmHWM delta 4218880/7458816/6402048 <=8MiB, включая codec/readback | [RecordingWriterMemoryValidation-20261211-v1.json](RecordingWriterMemoryValidation-20261211-v1.json) |
| IO и publication deny | Фактические EACCES/ENOSPC; real CIFS slow/short/close/EIO; client injection, не отключение сети | [RecordingSMBFaultValidation-20261211-v1.json](RecordingSMBFaultValidation-20261211-v1.json) |
| Train/Probe/Calibration/Evaluate/PostTune | Реальные A/B producers8, source-input4, calibration4; Linux33/Windows33+20 | [RecordingProducersData4Validation-20261211-v1.json](RecordingProducersData4Validation-20261211-v1.json) |
| Controller и диагностика | NativeRecordingController и NativeRecordingDiagnostics; фактические clocks и quotas | [RecordingLinuxNativeValidation-20261211-v3.json](RecordingLinuxNativeValidation-20261211-v3.json) |
| Recognition streaming/LT | Vector/stream cursor, exact history segments, masks; actual LT plots reviewed | [RecordingData4Restore-20261211-v1.json](RecordingData4Restore-20261211-v1.json) |
| UStatistic | Double/Int shape/reset, standalone/shared, incompatible raw settings rejected | [RecordingWindowsNativeValidation-20261211-v3.json](RecordingWindowsNativeValidation-20261211-v3.json) |
| Модельные объекты | Четыре Factored/Packed Classic/Branch cases; точные SHA reuse; anatomy отдельно | [RecordingModelStorageAccounting-20261211-v1.json](RecordingModelStorageAccounting-20261211-v1.json) |
| Мелкие файлы | 100 trials/job: 108→11 native files; управляющие записи отдельны | [RecordingManyObservationsValidation-20261211-v1.json](RecordingManyObservationsValidation-20261211-v1.json) |
| История проекта | Все три logical save points/атрибуты/States восстановлены; 10files→6contents; GUI не исполнялся | [RecordingProjectHistoryValidation-20261211-v1.json](RecordingProjectHistoryValidation-20261211-v1.json) |
| Export/materialize | Явные команды и бюджеты; не автоматический CSV; source bytes не изменяются | [RecordingWireApi-20261207.ru.md](RecordingWireApi-20261207.ru.md) |
| Converter | Probe CSV, recognition1/2, time-values/index-time-values UStatistic; float64/int32, explicit width/shape/units | [RecordingLegacyMigrationValidation-20261211-v2.json](RecordingLegacyMigrationValidation-20261211-v2.json) |
| S07 historical | 600 conversions/2160600samples, all1370 original files, 596valid/4invalid и шесть просмотренных графиков | [RecordingHistoricalData4Validation-20261211-v1.json](RecordingHistoricalData4Validation-20261211-v1.json) |
| Неподдержанные диалекты | W04 exact R0 restore; не выдан за новый supported CSV adapter | [RecordingSinkRegistry-20261207.ru.md](RecordingSinkRegistry-20261207.ru.md) |
| Performance и Data4 | 16/16profiles, 80pairs/160jobs, все<=+5%; metadata146files restore exact и все пары revalidated | [RecordingPerformanceData4Validation-20261211-v1.json](RecordingPerformanceData4Validation-20261211-v1.json) |
| Новый default/rollback | Новый explicit preparer default nmrec; прежние prepare/barejobs legacy; новая --legacy попытка | [RecordingNewRunnerRelease-20261211.ru.md](RecordingNewRunnerRelease-20261211.ru.md) |
| Git-выпуск | Child target/develop no-ff опубликованы; Root containing-merge/ref readback завершает выпуск | [RecordingGitClosure-20261211.ru.md](RecordingGitClosure-20261211.ru.md) |

[Итоговый акт](RecordingFinalAcceptance-20261211.ru.md) сохраняет ограничения: client fault injection не является физическим отключением SMB; project-history fixture не является GUI run; разные source commits не выдаются за один полный повтор. Корректные FP/FN, invalid observations и budget/search statuses сохранены.
