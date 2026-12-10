# Реестр sinks R1–R4

Основание: [исходный план R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Состояние реализации и незакрытые проверки: [журнал](RecordingProgress-20261207.ru.md).
Это реестр обнаруженных записей; наличие строки не означает завершённый перенос.

| Sink / владелец | Trigger и состав | Потребители и назначение | Текущий перенос |
|---|---|---|---|
| `EvidenceWriter`, Console Train/Probe | `onPrepared`, каждый `onSample`, `onObservation`; фактические time/stimulus/Soma, события входов, packet | native_evidence, learned/composite evidence, probe diagnostics; обязательная физическая trace | Общая RecordingSession; legacy CSV сохранён. Per-trial packet и `.nmtrace` — logical members при новой политике |
| `ConfiguredNativeEvidenceSinks`, Classic/Branch | callbacks физического executor, включая reference/candidate/stopped evidence | training proof, package/state readers | Точки callbacks сохранены; запись не задаёт частоту расчёта |
| `NativeRecognitionTrialExecutor` | После children: stimulus/Soma/LT output, опциональный старый LT potential, сырые истории | Общий C++ validator, recognition_metrics, threshold calibration, PostTune | Schema3 со ссылкой, общий vector/streaming validator. Schema1/2 сохранены |
| `RecordRecognitionTrial`, Console Evaluate/Train calibration | Каждый sample; граница каждого trial | Тот же C++ validator и Python RecordedFrames | Истории кодируются segmented deltas; writer не удерживает предыдущие массивы. Добавлены отдельные LT potential/output/threshold streams и availability mask; полная native проверка этих новых readouts ещё нужна |
| `UStatistic` DoubleMatrix/IntMatrix | Штатный capture при ACalculate; Reset закрывает последовательность; изменение shape | statistic_traces и export; пользовательские числовые ряды | Независимый RecordingFormat. Тип и shape сохраняются, standalone/shared session API есть; job scoped traversal подключает запросившие raw-format компоненты графа и отсоединяет при любом выходе; actual graph runtime ещё требует native проверки |
| Branch `AppendTrainingDynamicsSample` | `EnableDebug && IterationActive`; каждое обращение, head/every, optional `BuildAuditComponentStateSnapshot` | Dynamics/audit tools; смесь обязательной динамики и диагностики | Старый `TimeLearnerTrainingDynamics.log`; необходимо разделить numeric/events и адресную диагностику |
| Classic/Branch `AppendTrainingIterationAudit` | Reset, завершение/изменения итерации; `EnableDebug || EnableTrainingAudit` | `TimeLearnerTrainingAudit.log`, audit consumers; controller decisions и параметры | Найдены реальные writers обоих owners; перенос событий не завершён |
| Classic PostTune debug | Несколько inference/free-run/mid-probe точек; `posttune_mid_dbg.txt`, `/tmp/posttune_infer_mid_dbg.txt` | Техническая диагностика | Требуется адресный budget и исключение безусловного `/tmp` из новой политики |
| Branch PostTune debug | Free-run/inference точки; `/tmp/posttune_freerun_dbg.txt` | Техническая диагностика | Требуется адаптер новой политики |
| Classic/Branch SelectivityLog | Старые PostTune/inference результаты, `SelectivityLog/results.csv`, terminal flag | Исторические selectivity readers | Диалект отдельно от обязательной probe trace; не объявлен поддержанным converter |
| `NClassifierDynamicsRecorder` | Signals в порядке подключений, model_time; append/truncate и Reset | Classifier CSV tools; header включает фактические source component/property paths | Инвентаризирован. Отдельный legacy producer, не смешивать с UStatistic SaveMode |
| `ModelArchive.cpp`, Console snapshots | Обязательные start/end и изменившийся revision; native XML, identity, class definitions, storage images, graph | Строгие native import/model identity и Python state/transport readers | Transport с SHA точных сериализованных объектов; C++/Python codec cross-read проверен на Classic. Добавлена schema2 упаковка objects в nmrec members; codec cross-read пройден. Новые native roundtrip/packing cases ещё требуют исполнения |
| Console execution/terminal/job/manifest | Границы задания и публикация | Runner, collectors, publisher, portable audit | Управляющие записи остаются отдельными; RunManifest6 opt-in содержит recording bindings |
| Малые per-trial/controller JSON | Закрытие наблюдения/решение контроллера | Evidence/recognition collectors | Per-trial и composite JSON подключены к logical-member API; перенос controller writers и всех оставшихся metadata ещё нужен |
| `UApplication::SaveProject`, `FixSavePoint` | Каждый save добавляет `save_point_N` (UserName/UserId/Time); текущие Project/Model/Parameters/States и History.xml записываются при сохранении | GUI/RPC project load и история сохранений | History.xml содержит отдельные логические save points. Устранение точных повторов содержимого должно сохранить каждую точку; не заменять историю последним состоянием |
| `UFileLogSink`, RLOG/debug messages | Сообщения и уровни журналирования | Операционная диагностика | Остаётся текстовым message sink; singleton не используется для рядов |

Исходники: `App/NeuroModelerConsole/TimeLearnerProbeEvidenceWriter.h`,
`TimeLearnerRecognitionRecording.h`, `TimeLearnerRecording.h`;
`Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearner{,Branch}.cpp`,
`Core/TimeLearner/Native{Probe,RecognitionTrial}.cpp`, `ModelArchive.cpp`;
`Libraries/Rdk-BasicLib/Core/UStatistic.{h,cpp}`;
`Rdk/Core/Application/UApplication.cpp`.

## Закреплённые измерения

Архив recording18: descriptor
`Reports/StructTrain/TimeLearner/s03-native-trace-recording-normal-a1/primary.tar.gz.archive.json`.
SHA контейнера R0 `e0be9f70fbb55949007510f7a2c5503217386ae706452a032bee0734ee3221c8`,
835002 байта. Восстановлены 299 regular files, 15907312 байт:

| Категория | Файлов | Исходных байт | Ограничение интерпретации |
|---|---:|---:|---|
| Trace CSV | 88 | 1526901 | Classic/Branch native18; не крупный performance-корпус |
| JSON всех назначений | 195 | 14327821 | Включает packets, runtime/process и proof; это ещё не раздельный итог моделей и metadata |
| XML | 2 | 27800 | Fixture и runtime input, не весь размер native моделей |
| Сообщения / build/test logs | 14 | 24790 | Включены сохранённые неуспешные проверки |
| Отдельный component state | 0 обнаруженных отдельных файлов | — | Не означает отсутствия embedded component state; размер ещё не выделен |

Classic native package отдельно закреплён descriptor
`Tests/Integration/Data/NativeWindowPackage6Classic/learned-state.json.qz.archive.json`:
source object SHA `d58ce13f3759a9e7c38f65c2cdb3059bb7ddccbd152d7e4144564c1efa36b234`,
323020 qCompress bytes; decoded 4812359 bytes,
SHA `1c8d50628e7eea87c2bad230428526000802ec73e9627bd5d7d7f414bb69e05c`.
По измерению exact-content refs 2172250 raw bytes соответствуют 1838462 unique bytes.
Transport C++ 341809 bytes, Python 341816 bytes: на этом примере меньше R0 он не стал.

Branch и крупный исторический корпус, раздельные component/model/metadata итоги,
local/SMB пять чередующихся A/B пар ещё не измерены. Эти строки нельзя считать
закрытыми по результату небольших codec fixtures или прежней native18 приёмки.

## Контракт сегментированных историй

`Event` с `kind=event_history_segment` содержит `history` (`stimulus_history`
или `spike_history`), boolean `reset`, точные целые `offset`, `total`,
`binary64_le` — lowercase hex исходных IEEE754 binary64, и actual event timestamp
из общего `AppendEventAt`. Первый сегмент замены имеет reset=true и offset=0.
Добавление начинается с текущей длины; сегменты идут без пропусков и пересечений.
До sample/EndObservation каждый сегментированный массив должен быть закончен.
Пустой reset имеет total=0 и пустой payload. Изменение прежнего префикса, включая
signed zero, вызывает замену. Старый `raw_event_histories` reader поддерживается.
Объём event ограничивается chunk; writer хранит два счётчика и два SHA, не копии
предыдущих histories. Память научного reader и native event history учитывается
отдельно от дополнительных буферов sink.
