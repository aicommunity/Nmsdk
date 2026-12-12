# Адресная нативная проверка распознавания

Продолжение [плана R1–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Recording-RecognitionAB-20261210-a1 использует неизменённый SDK-a5 и отдельный
Python actor c93753c5. Первый адресный случай — сохранённый Classic native
package schema6, original SHA-256
1c8d50628e7eea87c2bad230428526000802ec73e9627bd5d7d7f414bb69e05c.

Поддерживаемый physical_data_projection создаёт отдельный DATA1 с прежним
графом и signed source boundary. Проверка истории обучения не заявляется.
Затем настоящий native importer выполняет identity conversion и roundtrip
DATA2. Ни сертификат обучения, ни калибровка этим действием не создаются.

На DATA2 выполняются два задания с одним внутренним job: explicit legacy
и nmrec-v1. Четыре trials: target/foil × reset_per_trial/preserve_neuron_dynamics,
каждый 0,15 с, максимум1000 samples и4004 общих ticks. LT potential запрашивается
из существующего графа; добавление LTMembrane и дополнительные Calculate
не предусмотрены. Сравниваются все binary64 samples, Soma/LT/output, полные
stimulus/spike histories, metadata, временные критерии и TP/FP/FN/TN.

NativePerformanceCapture проверяется на реальных процессах export/evaluate.
Это одна пара, не пять пар приёмки производительности. CPU/RSS/IO берутся
перед capture-ack; поздний teardown не измеряется. Источник private fixture
не объявляется крупным Classic/Branch корпусом.

Каталоги control/jobs/readbacks отдельные. Main:1slot/3GiB RAM/512MiB disk;
outer cgroup1GiB, native2GiB, максимум384MiB новых выходов, floor16GiB,
nice10, CPU10; параллельная SDK-a6 сохраняет CPU11. Все процессы и leases
закрываются отдельно. Результат до readback не объявляется.
