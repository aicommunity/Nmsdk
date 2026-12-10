# nmrec-v1: реализованный wire/API

Рабочая спецификация к [исходному плану R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Статус приёмки и ограничения находятся в [журнале реализации](RecordingProgress-20261207.ru.md).
Этот документ описывает текущий формат; он не объявляет полную scientific/performance приёмку.

## Контейнер и индекс

Magic — восемь ASCII bytes `NMRREC01`. Все целые wire-поля little-endian.
Не записываются ни C++ structs, ни padding. Запись состоит из 52 bytes header,
32 bytes SHA-256 и stored payload. SHA считается над **header + raw payload**.

| Смещение header | Тип | Значение |
|---|---|---|
| 0 | uint64 | seqno, начиная с 0 |
| 8 | uint16 | record type |
| 10 | uint16 | codec: 0 none, 1 zlib/deflate |
| 12 | uint64 | stream_id |
| 20 | uint64 | trial_id |
| 28 | uint64 | schema_id |
| 36 | uint64 | model_revision ordinal |
| 44 | uint32 | raw payload bytes |
| 48 | uint32 | stored payload bytes |

Default raw chunk — 1048576 bytes. Writer использует zlib level 1 и выбирает
none, если сжатие не уменьшает payload. Reader ограничивает обе длины до
выделения памяти, проверяет размер распаковки, конец codec stream, SHA и seqno.
Заголовок run объявляет более низкий effective chunk bound, если он задан.
Синхронный writer держит отдельный ограниченный batch активного stream; общий
бюджет делится между активными streams с резервом на wire/codec и schemas.
На границах observations/events выполняется flush с освобождением capacities.
Это предотвращает сжатие каждого sample при чередовании обязательных потоков.
Фактический peak RSS и codec reserve проверяются отдельно до выпуска.

Индекс `.nmrec.index` содержит пары `<uint64 seqno, uint64 file_offset>` по
16 bytes; первая запись указывает на offset 8. Terminal frame включён в индекс.
Индекс производится последовательно и полностью проверяется при Close.
Полный SHA контейнера и индекса находится в execution/artifact inventory.

## Типы записей

| Type | Payload и назначение |
|---|---|
| 1 | JSON BeginRun `{identity,recording}` либо EndRun `{terminal,samples,observations[,artifacts]}` |
| 2 | JSON schema: channels, value_type, rest_convention; для матрицы dimensions/layout |
| 3 | JSON identity начала физического trial |
| 4 | Один или несколько sample tiles |
| 5 | JSON event; фактическое время сохраняется дополнительно как `time_binary64_le` |
| 6 | Snapshot part: `<uint64 offset, uint64 total>` и точные bytes |
| 7 | JSON EndObservation: complete, valid, reason, sample_count и metadata |
| 8 | Точный logical artifact member, см. ниже |
| 65535 | Terminal payload `<uint64 preceding_frame_count, uint64 preceding_raw_payload_bytes>` |

У BeginRun/EndRun нулевые stream/trial/schema/revision. Stream/schema ordinals
совпадают и вводятся последовательно, от 1. Trial ordinals общие для всех
потоков, от 1; Reset открывает следующий trial внутри того же run. Revision
постоянна в пределах trial. BeginTrialWithRevision связывает полный lowercase
SHA-256 модели с дисковым ordinal: одинаковый SHA повторно получает тот же номер.
Полный SHA сохраняется в model_revision_sha256 и проверяется обоими readers.
Probe и recognition передают actual model revision; 0 означает неизвестный
revision, в том числе для общего standalone matrix stream. Номер записи
не используется для восстановления semantic identity.

EOF, закрытый QFile и физический terminal не заменяют EndObservation/EndRun.
Отсутствующее наблюдение не становится complete. Complete/valid/censored
поступают от native executor; wire reader не присваивает scientific verdict.

## Samples, события и snapshots

Sample tile имеет uint32 byte length, затем `<uint64 row, binary64 time,
uint64 element_offset, uint64 total_elements, uint32 element_count>` и значения.
Длина этой внутренней части без значений — 36 bytes. Тип значений задаёт schema:
IEEE754 binary64 или signed int32. Row начинается с 0 в каждом trial. Части
одной строки не могут иметь пропусков, пересечений или разных timestamp bits.
Reader не собирает широкую строку для проверки её полноты.

Вектор имеет channel metadata `{name,units,source}` для каждого значения.
Матрица имеет один channel, 1–8 положительных dimensions и `layout=row-major`.
Типизированные int32 не преобразуются через double. Смена shape вводит новую
schema/stream; прежнее наблюдение закрывается с фактической причиной.

Signed zero, NaN payload и infinity сохраняются в binary64 payload побитово.
Допустимость таких значений определяют прежние scientific validators.
Для события `time_binary64_le` содержит 16 lowercase hex symbols фактического
binary64. Поле JSON time совпадает с ним для finite и равно null для nonfinite.
Часы не восстанавливаются по частоте и tick ordinal.

Snapshot parts сохраняют точные bytes; reader проверяет offset/total и закрытие
последней части. Полнота native model import остаётся отдельной проверкой.

## Logical members и ArtifactRef

Type 8 имеет нулевые stream/schema/revision, а trial содержит member ordinal.
Payload: `<uint64 byte_offset, uint64 total_bytes, uint32 metadata_bytes>`,
metadata и bytes части. Metadata есть только в первой части и содержит ровно
три UTF-8 строки: `path`, `sha256`, `source_status`. SHA относится к исходным
member bytes. Части одного member непрерывны; межчастное чередование запрещено.
Пустой member имеет одну запись. Terminal EndRun содержит итоговый artifacts.

Пути относительные, без пустых сегментов, `.`/`..`, backslash, colon/control
characters; UTF-8 path ≤4096 bytes. Дубли запрещены. C++ writer/reader хранят
точные пути во временной дисковой hash table в каталоге job; Python использует
SQLite с ограниченным cache. Индексы восстанавливаются из проверенного потока.

Python `artifact_ref.ArtifactResolver` проверяет обычный файл либо member с
container binding, member ordinal, byte count, SHA, source_status и позицией.
Проверяются весь контейнер и lifecycle, затем каждый выбранный frame против
дисковой таблицы SHA. Подмена frame с пересчитанным SHA и сохранённым stat
не проходит проверку уже закреплённого источника.

`artifact_context.artifact_scope` разделяет один индекс между path-based
потребителями job; после выхода он закрывается. Ничего не materialize автоматически.

## API и controlled IO failure

`RecordingSession`: RegisterStream → BeginTrial → AppendSample/AppendEvent/
AppendSnapshot/AppendArtifact → EndObservation → EndRun. Сессия передаётся явно.
`IRecordingSessionClient` поддерживает scoped attachment компонентов; job
закрывает их наблюдения перед EndRun и снимает привязку при любом выходе.
UFileLogSink остаётся механизмом сообщений.

`ChunkTraceReader` проверяет wire. `TraceSemanticReader` проверяет lifecycle,
schema, tiles, snapshots, events и members. `ValidatedTraceReader` объединяет
обе проверки и имеет явный diagnostic prefix mode. `FileRecording::Close`
проверяет данные и индекс перед возвратом вызывающему job.

Ошибки записи poison-ят сессию. Native callbacks возвращают физическому
исполнителю управление, а внешний job проверяет status на безопасной границе
тика. При доступном output сохраняется signed recording-failure.json с
`recording_invalid=true`, причиной и null physical/scientific result.
Ошибка записи не становится lifecycle false или положительной публикацией.

Policy объявляет buffer ≤8 MiB и chunk ≤1 MiB. Схемы ограничены 256 streams и
min(128 KiB, buffer/8) metadata bytes. Замеры фактического peak RSS, codec reserve
и приёмка всех меньших buffer settings остаются обязательными gates.

## Явный экспорт

CSV: `python -B -m Scripts.StructTrain.TimeLearner.recording_export --help`.
Дерево точных members:

```text
python -B -m Scripts.StructTrain.TimeLearner.recording_materialize JOB_DIRECTORY \
  --output NEW_DIRECTORY --maximum-bytes EXPLICIT_BYTE_BUDGET
```

`--include-files` добавляет физические artifacts и исходный execution.json.
Квитанция по умолчанию — соседний `NEW_DIRECTORY.receipt.json`; она появляется
только после проверки всех bytes/SHA. При ошибке остаются незавершённое дерево
и `.pending` receipt. Никакой исходный файл не удаляется.

Материализованное дерево является export view для обычных инструментов.
Приёмка исходного native run выполняется по исходному контейнеру: наличие
одновременно member и физической копии в native output по-прежнему отвергается
как неоднозначная публикация. Экспорт не является повторным native выполнением.


## LT readouts и borrowed recognition histories

`recording_readouts.iter_lt_readouts(resolver, container, physical_trial_id)`
возвращает actual samples и отдельный закрывающий status каждого LT segment.
Float64 поток potential/output/threshold связан с int32 availability stream;
mask bits 1/2/4 обозначают наличие соответствующего native сигнала. Отсутствие
передаётся как None в convenience values и NaN в точных raw_values; источник,
sample phase и external potential source сохраняются в metadata. Пары проходят
проверку точных timestamp bits и одинакового terminal status. Результат не
содержит собственного scientific verdict. Iterator требуется исчерпать.

`NativeRecognitionEventHistoryView` заимствует count/getter исключительно на
время synchronous callback. Sink не сохраняет getter и не копирует полные
матрицы histories в NativeRecognitionTrialSample; delta encoder хранит только
счётчики/SHA и bounded parts. Vector callback и schema1/2 остаются совместимыми.
Queued reference может быть пустой до onPrepared; unarmed cancellation получает
собственную явную неполную observation, без фиктивных samples или model revision.


## Model transport schema2: объекты в общем контейнере

При новой RecordingSession Console WriteModel сохраняет точные qCompress bytes
как logical members `model-objects/<raw-sha256>.qz` общего recording.nmrec.
Физические .qz files не создаются. Дисковая dictionary хранит только позиции,
размер и stored SHA; повтор объекта повторно использует тот же ArtifactRef.
При другой сжатой representation того же raw SHA следует явный отказ, а не
молчаливое изменение уже выданной ссылки. Dictionary/spool удаляются при
успешном Close; execution перечисляет model objects как logical members.

Envelope nmsdk_model_transport/schema2 сохраняет schema1 payload root/references/
source_sha256. Каждый object reference дополнительно содержит полный
nmsdk_artifact_ref/schema1 (nmrec-member), source_status=model_object. Raw object
SHA и stored object SHA проверяются независимо. Обычная schema1 с физическими
qz files по-прежнему читается; native model identity не меняется.

C++ ArtifactContainer полностью проверяет wire и semantic lifecycle перед
доступом к members. Имена, позиции и SHA frames индексируются на диске в явно
переданном scratch directory. Повторный доступ проверяет закреплённые frame SHA,
точные name/ordinal/position/length/member SHA. Размер проверяется до allocation.
ModelObjectStore.Decode(schema2) требует scratch; Console передаёт каталог
верхнего job-файла, принадлежащий запуску, отдельно от каталога source model.
Временные файлы закрываются и удаляются после import, исходные bytes не меняются.
Дополнительная память native import/export остаётся отдельным job reserve.

Python ModelObjectEmitter использует дисковый SQLite dictionary и append_member;
resolve_model_transport использует общий ArtifactResolver и scoped index.
Двунаправленный codec cross-read и негативные position/hash проверки находятся
в RecordingPackedModelCrossLanguage-20261210.json. Это не native physics PASS.
