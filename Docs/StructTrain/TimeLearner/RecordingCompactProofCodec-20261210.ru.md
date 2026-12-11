# Компактный codec calibration proofs

Статус: подготовлен код API, исполнение на изменённой версии ещё не подтверждено.
Store/resolver пока не подключены к рабочим job producers. Default остаётся legacy.

PulseLib вводит `NativeRecognitionProofResolver::Bind(reference, request,
observation)` — явную read-only зависимость импорта. Store выделен отдельным
интерфейсом. Возвращённый recording обязан иметь reader и точную reference,
а write callbacks запрещены. Нет глобальных корней или регистрации сессий.

Portable samples_ref/schema2 содержит ровно kind, schema_version, content_id.
Content ID проверяется по фактическим samples и метаданным после независимого
декодирования request и строгой scientific validation. Файловые позиции в таком
ref запрещены. Codec compact matrix добавляет kind=native_calibration_matrix,
schema_version=2. Compact calibrated package/proof получает schema2; старый
schema1 выводится прежним путём без store. Compact observation остаётся schema3.

`NativeRecognitionTrialJsonWithReference` строит только metadata, в том числе
для legacy vector input. Полные samples/history JSON arrays не создаются.
`DecodeNativeCalibrationMatrix` предоставляет тот же строгий codec внешним
потребителям матриц. Отсутствие resolver у compact package даёт явный отказ.

Для полной реализации ещё требуются disk object index, перенос foreign capsule,
подключение input context к jobs, Python consumers и фактические roundtrip tests.
Настоящая запись не закрывает эти требования и не объявляет новую capability.

Попутно исправлены два места бюджета в NativePostTuneTransaction: поиск и
final verification теперь учитывают NativeRecognitionSampleCount, включая
recordedSampleCount при пустом legacy samples. Сложения защищены проверкой
остатка бюджета. Физические настройки, поиск и критерии не меняются.

Ближайшая объявленная проверка: recording_recognition_reader (новый golden
raw identity, vector/stream, signed zero, file-position rejection, truncation)
и syntax build recording_console_syntax на точных исходниках. Затем обязательны
native compact matrix/package import roundtrip, missing/corrupt content и
PostTune budget legacy/stream parity; отсутствие исполнения не считается pass.

## Продолжение реализации

Read-only resolver передаётся явно через PrepareNativeRecognitionState,
Classic/Branch ImportNativeRecognitionState и ReplaceNativeRecognitionState,
InstallNativeRecognitionState и transaction scope. Scope удерживает shared
context; старые вызовы без resolver сохраняют прежний путь. Finalization-entry
и source-file job context ещё требуют отдельного подключения.

NativeThresholdGridSpec получил отдельные proofStore/proofResolver. Их включение
требует recordingFactory и resolver до расчёта. Threshold report получает schema2,
PostTune report — schema4 с source_report_schema и recording_representation.
Матрицы и calibrated package тогда идут через compact codec. Без store прежние
схемы и inline output сохраняются. Рабочие jobs store пока не передают.

RestoreRawContext — read-only операция resolver для исходных binary64 clocks,
pattern и event metadata, которые JSON может нормализовать (например -0).
После неё проверяются неизменность semantic metadata, reader binding и counts,
повторная scientific validation и raw content ID. Это не разрешает менять
план опыта или его результаты. Реальный capsule adapter ещё не реализован.

Объявлен новый native ID:
`NativeRecordingProofs.CompactMatrixRejectsMissingChangedAndWritableSources`.
Fixture проверяет JSON serialization, два trials, compact/legacy parity,
восстановление raw контекста, signed-zero tamper, missing content, write callbacks
и изменение semantic context. Он не рассчитывает нейрон и не выдаёт certificate.
На момент этой записи ID ещё не исполнялся; одной syntax build для его приёмки
недостаточно. Бюджет PostTune также требует проверки на реальном controller.
