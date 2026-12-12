# Новый runner: политика записи и возврат к legacy

Стандарт выпуска R1–R4 после закрытия correctness/performance/archive gates.
[Акт приёмки](RecordingFinalAcceptance-20261211.ru.md). Требования и первичные источники: [план](NeuroModelerRecordingReductionPlan-20261206.ru.md),
[wire/API](RecordingWireApi-20261207.ru.md), [реестр](RecordingSinkRegistry-20261207.ru.md).

После закрытия release gates стандарт новых заданий нового preparer — nmrec-v1,
deflate1, chunk 1 МиБ, mandatory raw capture без skip/average; адресная покадровая
диагностика выключена. Старый `prepare`, ранее подписанные задания и конфиги
сохраняют прежнюю политику. Никакой существующий job не переподписывается.

## Подготовка новых заданий

Один исходный подписанный Train/Probe/Calibration/Evaluate job:

```text
python -B -m Scripts.StructTrain.TimeLearner.recording_prepare signed-job.json fresh-recorded-job.json
```

Матрица из существующей декларации cold templates:

```text
python -B -m Scripts.StructTrain.TimeLearner.recording_prepare matrix-specification.json fresh-recorded-matrix --matrix
```

Обе команды только готовят данные. Матрица использует прежний физический
prepare_matrix: подписанные inner jobs побайтно/семантически не изменяются,
manifest отдельно связывает physical_job_sha256 и sha256 оболочек. Новая схема
`timelearner_recorded_prepared_matrix/schema1` фиксирует effective policy,
required_runtime_capabilities, runtime_checked=false, effective_model_checked=false,
training_started=false. Проверка runtime/model всё ещё принадлежит runner.
Существующее дерево результата не перезаписывается.

Runtime должен явно поддерживать recording-envelope-v1 и nmrec-v1. Runner
проверяет capabilities до native calculation. Writer failure получает отдельный
recording_invalid и запрещает успешную публикацию обязательных observations,
не подменяя физический результат или научные tolerances.

## Возврат

Создать новую попытку с тем же inner job и явной политикой legacy:

```text
python -B -m Scripts.StructTrain.TimeLearner.recording_prepare signed-job.json fresh-legacy-job.json --legacy
python -B -m Scripts.StructTrain.TimeLearner.recording_prepare matrix-specification.json fresh-legacy-matrix --matrix --legacy
```

Это другой attempt identity. Требуются recording-envelope-v1 и legacy-recording-v1;
проверки состава, прежние CSV/JSON readers и архивные аудиты сохраняются.
Не требуется менять новый формат в существующих контейнерах или старые конфиги.
Дополнительный адресный component state разрешается отдельной строгой `--policy`
со списком адресов и byte/model-time budgets; exhaustion не останавливает
обязательную физическую trace.

## Доступ к данным

Общий ArtifactResolver проверяет SHA/размер обычного файла или member контейнера.
Штатный анализ не создаёт CSV. Для стороннего инструмента явно вызвать
recording_export либо recording_materialize с новым выходом и бюджетом.
Материализованный view не заменяет исходный run manifest и не является новым
native расчётом. Неполный prefix допустим только для диагностики и не создаёт
положительный scientific verdict.
