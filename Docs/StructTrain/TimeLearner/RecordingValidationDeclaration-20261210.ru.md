# Адресная декларация продолжения R1–R4, 10.12.2026

Исходная точка: pause commit86fca1b3f0, child gitlinks из сохранённого checkpoint.
Серверные попытки07.12 остаются interrupted, не PASS. Целевая dendr_timelearner
на момент fetch: roote51baba427, Rdk33e9b664, Pulse48bfa118, Basic2927cad5,
Bin74d1ca74. Исходная цель и все acceptance gates плана сохраняются.

## Ближайшие проверки до интеграции

1. Новая full SDK Qt6/GNU13.3, source closure root86fca1b3 + принятые feature
   gitlinks; one CPU, nice10, 4GiB, 6GiB новых файлов, floor16GiB, Main lease.
   Старый Python runtime отверг изменившуюся libc до spawn (attempt-a1);
   attempt-a2 использует свежий Python runtime manifest, неизменные compiler,
   CMake/make. Все source/namespace/framework guards обязаны пройти.
2. На ней native18, regression
   NativeRecordingLifecycle/DeferredRevisionReferenceCanQueueAndCancelBeforePrepare,
   SingleRate/NativeArchive/FactoredTransportPreservesNativeGraphAndRejectsBadObjects/0
   и /1. Ни отсутствие fixtures, ни compile-only не засчитываются как native PASS.
3. Model transport schema2: exact qCompress objects как members recording.nmrec,
   disk dictionary позиций/SHA; один объект before/after записывается один раз.
   Python tests: test_packed_model_transport (fixed physical count, missing/changed
   refs, rehashed bad lifecycle, truncated container), прежние test_model_transport.
   C++ recording_recognition_reader дополнительно проверяет фактический Console
   writer/Close, отсутствие model-object files и model transport readback.
   Двунаправленный C++↔Python cross-read обязан сравнить восстановленный JSON;
   неверные member/offset/hash и неподдержанные schemas обязаны отказать.
4. Последующая native SDK с model packing: новые IDs
   SingleRate/NativeArchive/PackedTransportPreservesNativeGraphAndWaveform/0 и /1.
   Проверить native import, asymmetric/high-precision graph identity, inputs,
   Soma, model clock и waveform до/после переноса. Тесты пока только добавлены.

Положительные проверки формата не заменяют scientific/performance приёмку.
После закрытия этих адресных gates остаются остальные обязательства checkpoint:
controller/diagnostics/proof primary representation/save-point dedup, полный
producers/readers coverage, local/SMB пять пар, RSS/IO faults, Data4 restore,
финальная таблица требований, legacy default до полной приёмки и no-ff integration.

## Следующий адресный gate: потребители streaming recognition

Обнаружен фактический дефект: NativeCalibrationAssessment, Proposal и
CalibratedState обращались к samples.front()/samples после streaming capture,
который намеренно оставляет этот vector пустым. Общий sample cursor теперь
проверяет объявленное число samples, преждевременный EOF и лишние samples.
Метрики и предложение порога используют тот же источник, что validator.
Canonical observation SHA вычисляется по прежнему inline encoding, но без
создания полного samples JSON array. Wire signed zero остаётся побитовым;
прежняя scientific canonical identity по-прежнему нормализует signed zero.

До следующего native запуска объявлен ID
NativeRecordingCalibration.VectorAndBoundReaderHaveSameAssessments:
2 reset policies × target/foil × три состава фактических событий.
Сравниваются evidence/SHA, TP/FP/FN/TN, criterion и threshold proposal;
пустой/укороченный recorded count отвергается. Это техническая fixture,
не новый физический опыт и не замена реальному native recognition A/B.

Контракт recording_recognition_reader дополнительно проверяет:
ошибку открытия и ошибку Next обязательной trace → recording_invalid,
запрет completed Close и отдельный failure marker с null scientific/physical
verdict; streaming canonical array hash равен materialized hash, включая
пустой массив, Unicode и signed zero. Некорректный placeholder/value отвергается.

## Следующая нативная проверка UStatistic

ID NativeRecordingStatistic.SharedDoubleIntShapeResetAndFailureBoundary.
Фактические UStatisticDoubleMatrix и UStatisticIntMatrix из Storage подключаются
к одному NModel и общей job RecordingSession через RecordingGraphBinding.
Штатный model Calculate сохраняет 1×17, затем 1025×257 элементы обоих типов;
после реального Reset компонентов последовательность продолжается в том же run.
Reader обязан сравнить каждый int32 и binary64 bit, shape revisions, части
широкой матрицы, шесть samples/observations и две причины reset/shape_changed.
Изменение AverageMode в уже подключённом компоненте должно отравить запись,
не вернуть false из Calculate; внешний owner блокирует completed Close.
После выхода обе session aliases отсоединены. До фактического native запуска
compile-only не засчитывать. Standalone и остальные IO fault scenarios остаются
отдельными незакрытыми требованиями.
