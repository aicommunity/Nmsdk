# Raw identity переносимого recognition observation

Статус: код и fixture подготовлены; native исполнение ещё не подтверждено.
Не означает завершения переноса calibration/PostTune proofs.

`NativeRecognitionContentId` в PulseLib читает существующий vector/stream cursor.
Он вычисляет SHA-256 следующей последовательности bytes. Все counts — uint64
little-endian; number — исходные 8 bytes IEEE754 binary64 little-endian;
text — count UTF-8 bytes, затем эти bytes, без terminator; numbers — count,
затем соответствующие numbers. Boolean — один byte 0 или 1.

1. text `nmrec-recognition-content/schema1`.
2. text request.runId, trialId, sampleId, label, patternHash.
3. count pattern rows, cols; row-major numbers всех элементов pattern.
4. number duration; count maximumSamples; byte reset policy (0 per-trial,
   1 preserve dynamics); boolean recordThresholdPotential.
5. text modelBefore, modelAfter, reason, thresholdPotentialPath,
   thresholdPotentialClass, включая пустые строки.
6. numbers begin, end, closedAt, frequencyHz (четыре отдельных scalar number,
   без общего count); boolean armed, complete, valid.
7. numbers stimulusTimes; numbers spikeTimes; count samples.
8. Для каждого sample: number time, stimulus, ltOutput; только при включённом
   recordThresholdPotential number thresholdPotential; numbers somaPotentials,
   stimulusHistory, spikeHistory, именно в этом порядке.

Signed zero, Inf и payload NaN не нормализуются. Этот digest не подтверждает
научную допустимость: действующий scientific validator сохраняет свои отказы.
Не включаются output callbacks, recording reference, chunk boundaries, codec,
имена файлов, номера stream/trial/seq контейнера. Run/trial scientific identity
в request сохраняется. Semantic identity физической модели не меняется.

Хеширование использует staging buffer 64 КиБ; cursor имеет прежний контракт
точного числа samples и отвергает короткий/лишний stream. Истории читаются
из фактического sample; дополнительных Calculate нет. Стоимость повторного
чтения histories должна войти в A/B после подключения к producers.

В `recording_recognition_reader` добавлен `RawRecognitionContentIdentity`:
independent Python struct-generated golden, vector/stream equality, другой
container/stream reference, signed zero, closure tamper, truncated stream.
Golden payload 341 bytes, SHA-256
`42330fc92a19c9f159b9bbcdbedf6965d75c84aae4ce576ed7e200abd8b29b60`.
Запуск fixture на изменённых исходниках остаётся обязательным.

## Raw context capsule payload

`NativeRecognitionRawContext.h` содержит потоковый codec числовых metadata,
которые JSON может нормализовать. Wire: 8 ASCII bytes `NMRCTX01`; uint64 LE
pattern rows, cols, stimulusTimes count, spikeTimes count; затем binary64 LE
duration, begin, end, closedAt, frequencyHz; row-major pattern и оба массива
event times. Lengths проверяются против уже декодированных request/observation;
reader ничего не выделяет и не меняет размеры по входным counts. Лишние bytes,
неверный magic и обрезание отвергаются. Это payload для tiled Snapshot/capsule,
а не дополнительный самостоятельный формат job.

Reader восстанавливает только исходные bits. Его применение в resolver требует
проверок semantic equality, binding, scientific validation и content ID.
Fixture raw identity дополнен roundtrip контекста и отказами при обрезании,
лишнем byte и неверной форме. Эти новые subcases ещё требуют исполнения;
результат предыдущего frozen contract не распространяется на новые исходники.
