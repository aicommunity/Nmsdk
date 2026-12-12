# Общие объекты моделей в документах задания

Для явной политики nmrec-v1 Console сохраняет job.json и recording-envelope.json
через тот же ModelObjectStore/schema2, что и модельные снимки. Объекты native_xml,
identity и остальные ранее объявленные границы используют SHA точных сериализованных
байтов и единый дисковый словарь запуска. После закрытия контейнера общие Python
и C++ readers восстанавливают исходные подписанные документы полностью.
Идентификаторы физической модели и внутреннего задания не меняются.

Прежние задания, явная legacy-политика и Train preflight сохраняют обычный JSON.
Входные пользовательские файлы не переписываются. Это изменение устраняет копии
в выходных документах Console; оно не объявляет завершённой оптимизацию входных
оболочек и встроенных calibration proofs.

Проверки: NativeRecordingDocuments.JobEnvelopeAndSnapshotsShareExactModelObjects
(синтаксическая сборка Windows выполнена; нативное исполнение ещё требуется) и
PackedModelTransportTest.test_job_envelope_and_model_restore_through_common_loader.
Исходный объём требований: [R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
