# Включение recorded jobs в проверяемый архив

Устранён отказ artifact_bundle для RunManifest/schema6 всех трёх производителей:
native pipeline, calibration и PostTune. Сохранена поддержка прежних schemas,
включая contained calibration/PostTune schema2. Diagnostic-evaluate schema6
имеет тот же режим включения исходных байтов, что и другие новые native jobs.

Дополнительно проверяются effective policy, attempt identity, наличие обоих
input job/envelope, объявления контейнера и индекса, их реальные размер/SHA
в независимо прочитанном архиве и обязательные metadata закрытого recording.
Проверка связывает recording summary с байтами; она не заменяет строгий reader,
проверку process provenance или scientific validators.

Явная legacy-политика сохраняет прежние данные и не получает binary counters.
Незавершённые и recording_invalid попытки могут сохраняться для provenance:
включаются их фактические исходные байты, полнота и счётчики не выдумываются.
Scientific verdict у квитанции включения всегда null.

Пять RecordedArchiveInventoryTest охватывают все три вида manifest,
diagnostic-evaluate, legacy/failed attempts, rehashed удаления обязательных
inputs/terminal metadata и подмену policy/identity/counters/member bindings.
Публикация и восстановление настоящего recording A/B задания ещё требуются.
Исходный план: [R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
