# R1–R4: рабочая таблица приёмки на 11.12.2026

Основание: [план R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md) и
[реестр sinks](RecordingSinkRegistry-20261207.ru.md). Это рабочая таблица,
не финальный акт. Историческая успешная квитанция не заменяет проверку последнего
замыкания кода. Полная приёмка, rollout и интеграция пока не выполнены.

| Требование | Фактическое доказательство | Что ещё необходимо |
|---|---|---|
| Изоляция, согласованное замыкание | Linux SDK-f4 / Native-f3: Root36d5ec2a, Pulse03a8821; exact closure в RecordingLinuxNativeValidation-20261211-v3.json | Windows SDK-a12 Release/O2 и native33 пройдены; Jump12 actual Python158 пройден. Отдельный Windows native20 исполняется; свежие target refs перед интеграцией |
| Wire/API, explicit session, отдельный status | RecordingWireApi-20261207.ru.md; общий Rdk Recording, проверочные C++ binaries и Python fixtures | RecordingWireSourceQualification-v1: все 20 записанных Rdk wire/contract files побайтно совпадают с выполненными Linux13 contracts. Actual JumpCross-a1: обе стороны C++/Python, history140001 и signed-zero bits проверены; RecordingCrossLanguageJumpValidation-v1. Четыре изменённых producer/transaction файла принимаются отдельно |
| Legacy jobs и явная оболочка | RecordingPythonProofValidation-20261211-v14.json: 158 actual tests, no failures/errors/skips; старые inner signatures сохраняются | На Jump12 повторены 158/158 (RecordingPythonJumpValidation-v1), без skips/errors; rollout только для новых preparers нового runner |
| Mandatory trace без skip/average | Pre-text capture digests реальных producer A/B и many-observation A/B совпадают | Закончить все 16 performance profiles; SMB-a9 high-rate отказал по полноте OS metrics, seven remaining profiles запущены a10 после capture-ready fix |
| IEEE754 bits, integers, Unicode, широкие строки, строгий prefix | Wire fixtures и test_recording_foundation / session / recognition conversion | Финальная сводка точного покрытого набора, без засчитывания отсутствующих fixtures |
| Ограниченная память writer | RecordingWriterMemoryValidation-20261211-v1.json: VmHWM delta 4218880 / 7458816 / 6402048 bytes, включая codec/readback | Указать отдельно память native import/export и Python analysis; не выдавать её за buffer writer |
| IO errors и publication deny | RecordingWriterMemoryValidation: actual EACCES/ENOSPC; RecordingSMBFaultValidation: short write, slow, close failure | Не выдавать client fault injection на CIFS за физический обрыв общей сети |
| Train, Probe, Calibration, Evaluate, PostTune | RecordingProducersValidation-v1, RecordingData4Restore-v1, SourceInputValidation-v1; реальные native jobs | Windows native33 пройден; отдельный native20 исполняется |
| Controller events и адресная диагностика | NativeRecordingController и NativeRecordingDiagnostics в Linux native33; новый owner обходит legacy debug ветви | Финальная сводка policy→sink bindings |
| Recognition streaming и LT | Vector/stream raw-bit digest, calibration/PostTune parity; actual LT plots после Data4 restore | Не обозначать отсутствующие LT legacy CSV как ноль или измеренный канал |
| UStatistic shared/standalone, Double/Int, shape/reset | NativeRecordingStatistic SharedDoubleIntShapeResetAndFailureBoundary и StandaloneSessionsCloseAfterReset прошли на Linux | Windows native33 пройден; сверить финальную сводку |
| Model transport и exact SHA object reuse | NativeArchive Factored/Packed Classic/Branch: 4 actual tests; RecordingModelStorageAccounting-v1 на реальных Train/PostTune | RecordingModelAnatomyValidation-v1 отдельно считает native XML/identity/private derived images/caches/nested sources в четырёх реальных inputs. Это canonical projection, не producer raw storage; пересекающиеся категории не складываются |
| Малые observations и число физических файлов | RecordingManyObservationsValidation-v1: 100 trials/job, 35100 samples/job, 108→11 native files; raw samples и physics совпали | Не обобщать этот native-subtree ratio на весь job или на single-trial profiles |
| История проекта | RecordingProjectHistoryValidation-v1: 3 logical save points, 10 files→6 unique contents, exact restore и атрибуты History.xml | GUI SaveProject не исполнялся; runtime-история не заменялась последним состоянием |
| Явный materialize/CSV export | production recording_materialize / recording_export и Python regressions | Финальная cross-reference фактических IDs и limits |
| Миграция native probe CSV, recognition1/2, UStatistic | Converter dry-run/hash/roundtrip tests; RecordingLegacyMigrationValidation-v2: 14 actual conversions, published restore и plots | Перечислить UStatistic layouts и actual fixture IDs; неизвестные диалекты остаются R0 |
| Закреплённый крупный supported corpus | RecordingHistoricalData4Validation-v1: 600 conversions / 2160600 samples; RecordingHistoricalVisualValidation-v1: 6 reviewed images | Сохранить 596 valid / 4 invalid; графики не дают новый scientific verdict |
| Неподдержанный исторический BranchDynamics | W04 сохранён и восстановлен через R0, exact bytes; не объявлен поддержанным CSV dialect | Включить существующую квитанцию R0 в финальную сводку |
| Пять alternating A/B pairs local и SMB | Performance-a8: 8local-a8 и первыйSMB-a9:9/16 прошли предел 5%; actual owned cgroup следующего профиля жив | Все 16 profiles / 160 native jobs, CPU/RSS/IO/bytes/files и раздельные коэффициенты; полный readback |
| Default и rollback | Bare legacy jobs сохраняют прежний путь; recording_prepare --legacy создаёт новую явную попытку | Финальный default новых preparers разрешён только после всех correctness/performance/archive gates |
| Публикация Git и окончательное замыкание | Feature branches опубликованы; крупные inputs заменены Data4 refs; hooks сохранены | No-ff merges сабмодулей и Root, push dendr_timelearner, согласованный develop sync, проверка доступности всех gitlinks |

Квитанции находятся в этом каталоге. Их полный job_id, test_ids, source closure,
SHA и ограничения являются частью доказательства; сокращённые названия в таблице
не означают, что все проверки выполнялись на одном source commit.
