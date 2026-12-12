# Явный возврат к legacy для нового задания

Неподписанные и прежние native jobs продолжают работать по прежнему контракту.
Для нового задания с явно указанной legacy-политикой:

```text
python -B -m Scripts.StructTrain.TimeLearner.recording_prepare job.json recorded-legacy.json --legacy
```

Preparer создаёт новый файл исключительно, не перезаписывая источник или
существующее задание. Внешняя timelearner_recorded_job/schema1 включает
неизменённый подписанный inner job и nmsdk_recording_policy/schema1:
format=legacy, codec=none, chunk_bytes=buffer_bytes=0, diagnostics отключены.
Флаги состава обязательных наблюдений остаются true. Нулевые binary budgets
не являются заявлением о нулевой памяти старых writers.

Runtime обязан объявить recording-envelope-v1 и legacy-recording-v1.
Отсутствие capability вызывает отказ до расчёта. Console сохраняет envelope,
затем использует прежние producers; RecordingSession, контейнер, двоичный индекс
и binary recording-status не создаются. Старые averaging/skip настройки legacy
не переписываются. Состав и physical identity inner job сохраняются; effective
policy входит в отдельную attempt identity нового RunManifest6.

Статус legacy_validated означает только прохождение прежнего полного аудита
CSV/JSON и closure файлов. Он не выдумывает binary counters, число samples
или научный verdict: соответствующие поля recording summary остаются null.
Проверяются SHA и размер каждого regular artifact, точное множество путей,
отсутствие symlinks и смешанного binary output. Научные выводы остаются
результатами прежних scientific validators.

Объявленные проверки: test_recording_foundation (подпись/capability/препарер,
исключительное создание и отказ binary writer), test_recording_run (summary,
distinct attempt identity и изменение CSV), recording_recognition_reader
(фактический C++ envelope decoder/BeginJobRecording и отсутствие binary files).
Последующий native A/B должен дополнительно сравнить unwrapped legacy,
explicit legacy и nmrec на одном подписанном inner job. Новый preparer принят как стандарт новых заданий нового runner; прежний prepare и bare jobs сохраняют legacy. См. RecordingNewRunnerRelease-20261211.ru.md.
