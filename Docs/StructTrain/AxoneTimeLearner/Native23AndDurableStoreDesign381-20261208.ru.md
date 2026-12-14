# Следующие исполняемые шаги после первой сборки380

## Native23: сохранить штатный backend

Не требуется новый kind в OBSERVATION_COUNTS/Run-Server15NativeGate ради23
проверок. Готовый `Scripts/StructTrain/TimeLearner/native_gate.py::run_native_gate`
поддерживает specification7: точные полные test IDs, Windows Job, limits,
worker_lock и cooperative runtime capture. Существующий
`Operations/retained-postcal-import-359/run-postcal-cold366.py` показывает
прямое использование этого API для scoped native extension.

Для новой версии нужен собственный контроллер приёмки, который:

1. Дожидается настоящего полного закрытия build380, проверяет его proof,
   owner/Job, новые объекты,23 реально слинкованных IDs, materialized source,
   consumed headers и перенесённые124 inputs. Наличие exe само по себе
   не достаточно. Текущий dispatcher381 не выдаёт такую приёмку.
2. Формирует отдельный runtime manifest по фактическому exe/DLL roster,
   compiler/cache и старой tracked closure686. В build_flags сохраняет
   scoped compiled root9475c9f5/Pulse7e24 и точные closed build records.
   Полный текущий SDK не заявляется пересобранным.
3. До моделей публикует новый воспроизводимый протокол/recipe с точными
   bytes закрытого runtime, конфигами379 и IDs из протокола380; выполняет
   немодельный preflight. Живые P6 и её fence не меняет; для модельной
   стадии использует штатный host-slot/worker lock и quantity reservation.
   Пример ожидания слота — first-reference-pipeline347, строки244–253.
4. Создаёт единственный permanent first-native claim. Запускает только
   указанные23 проверки и сохраняет все первичные наблюдения/JSON/XML,
   limits, loaded files, stderr/stdout и факт естественного закрытия Job.
   Старые полные21/7 и build373 не повторяет. После начала Native23 весь
   набор не перезапускается ради metadata или отдельного отказа.
5. Независимо читает все23 JUnit cases и все реальные физические окна,
   разделяя12 pure projection checks, Cal fixtures и три own-feedback
   controls. Не считает23 checks равными23 научным экспериментам.
   Сверяет фактические профили379, полные события источника, собственный
   Output/origin/delivered, rule/edit journals и свежие joint readouts.
   Cal NoGap/rejection/confirmation и OutsideTolerance сохраняет.
   Полный M4/20кГц Cal/Test этим не заменяется.

## Durable writer: использовать существующий строгий parser

`NativeRecognitionObservationValidation.h` уже содержит
`ParseNativeRecognitionObservation(text, independentlyExpectedRequest)` и
`DecodeNativeRecognitionObservation(object, independentlyExpectedRequest)`.
Они проверяют полные samples/events, field sets, частоту/длительность,
паттерн, identity, raw threshold potential и полное соматическое описание.
Общий JSON-декодер заново писать не нужно.

Следующий файловый store должен записывать каждое наблюдение получателя
отдельно, через `NativeRecognitionTrialJson`, не удерживая всю историю
матриц в памяти. Один joint result уже содержит всех получателей данного
окна; callback пишет их последовательно. Память остаётся ограниченной одним
joint window и одной primary matrix, как требует Cal376.

Ссылка на закрытое окно должна включать SHA manifest. Manifest хранит
receiver IDs, SHA/размеры индивидуальных файлов, phase/ordinal и исходные
идентичности окна. Сначала пишется собственный staging, затем публикуется
закрытое окно; существующие научные файлы не перезаписываются. Частичный
или отрицательный capture тоже сохраняется, даже если его нельзя загрузить
в строгий calibration-proof path. Ошибка записи/чтения не вызывает нового Train.

ExpectedRequest нельзя брать из проверяемого JSON и передавать его же
parser как независимый дизайн. До Queue/Calculate нужен отдельный каталог
декларированных requests, построенный из config и presentation Cal.
Сейчас Queue Cal376 строит эти requests внутри: runId `config/phase/receiver`,
trialId `window<ordinal>`, sample/label/patternHash, duration=endTick/frequency,
maximumSamples=endTick+1, full physical soma и raw LT potential. Следующая
версия должна предоставить этот точный request наружу через чистую общую
функцию или presentation, чтобы writer и компонент использовали один
контракт. Это будущая явная API-доработка; замороженный target380 с7e24
не меняется.

Проверки нового store должны включить реальный round-trip сохранённого
наблюдения и отказы на порче bytes/SHA/receiver/request, пропуске файла,
дубликате window и попытке повторной записи. После первого инженерного
runtime нужен настоящий M4/20кГц положительный Candidate/Confirmation,
затем замороженная Test и cold replay в рамках полного P8.
