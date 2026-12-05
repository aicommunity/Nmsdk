# Наблюдённый повторный запрос IsNeedToTrain

Текущий статус05.12.2026: **13 адресных NativeObservedRequest приняты**
в SDK Root`f22cc7115d7b00d7154f9b577415efe736d78c09` /
Pulse`e685563db13be0204510f3da99c666b323513a30`.
[Полный сохранённый результат](RestObserved18Preservation-20261110.ru.md)
разделяет13 PASS этого семейства и отдельный FAIL rest-storage-image
roundtrip. У текущего Pulse`025652b1fbe94094edd2a44328c46ed02aeac9b9`
тело ObserveTrainingRequestAtBoundary совпадает с проверенным.
[Текущая сверка](LegacyControlPropertyCurrentReconciliation-20261205.json)
не подменяет этим полную runtime-матрицу свойств или новую проверку всей
изменившейся службы. Повторный запуск тех же13 случаев без конкретного
противоречия не требуется.

Ниже сохранена постановка исходного кандидата09.11:
Pulse768ff93c5b02796783a59f69ffcdbfa3fe0ed892 был основан на C0 holder f1;
в тот момент приёмки ещё не было, рабочие SDK22ac/4eb не изменялись.

PROPERTY-CONTROL-RISING-001: локальный setter при V2 false→true переводил service в Idle, а connected GetData и SetDataDirect обходили setter. После внешней остановки Finished service не проходил configured autostart predicate. Rdk property implementation не изменяется: Attach/SetPointer остаётся connected-read, не ExternalDataSource writable alias.

## Управляющий контракт

Общий NativeLearnerLifecycle читает request в штатном BeforeCalculate после обработки recognition/finalization phases. Service хранит только transient `observedTrainingRequestLow`; этот флаг не является параметром модели, storage profile или обученным состоянием. Фактически прочитанный false взводит запрос. Постоянный true не создаёт новой сессии; false→true между чтениями без наблюдения false не обещается как обнаруженный переход.

```text
observe request at native owner boundary:
    false: arm an observed-low request; leave active cancellation to native service
    true with no observed-low: do nothing
    true while Idle: disarm; existing configured autostart handles the request
    true while active / physical boundary unavailable / raw delivery pending:
        retain the armed request
    true after Finished at a closed physical boundary with raw notifications drained:
        ResetControl, clear old request intent and reset probe control
        let existing configured autostart begin the next session
```

Общий BeforeCalculate применяется к обоим learner только при ControllerVersion2 и отсутствии NativeEditFailure. Native scheduler рассчитывает children штатно, вложенных Calculate/Reset/Build не добавлено. Existing local setter semantics и явный BeginNativeTraining сохраняются. Никакой общий prototype, порог, C/R, dataset или training target на каждом tick не переписывается. Build/Calculate/Reset продолжают возвращать true; исключение управляющего пути отражается typed InvalidModel diagnostic.

ResetControl/InvalidateTarget снимают transient latch; freshly restored controller не наследует незавершённый input edge. ResetControl сохраняет первоначальные references/family/C0/историю в рамках существующего контракта. Перед новым Start последний certificate остаётся только историческими DATA. Прежняя raw cancellation должна быть полностью собрана до reset; пустая notification queue, нулевая dispatch depth и edit boundary проверяются дополнительно к Finished. Несовместимая конфигурация по-прежнему требует Build. Возможность активации реального ExternalDataSource у этого свойства ещё не доказана и тестами через SetPointer не имитируется.

## Проверки кандидата

В production integration TU добавлены13 cases NativeObservedRequest: один guard test настоящего service; Classic/Branch × connected/direct × CalculateMode0/1; четыре stop-on-first-sample/restart controls. Используются реальные storage profiles, configured cold7, model scheduler и реальные probes. Проверяются отсутствие бесконечного restart при постоянном true, unobserved ABA, новый session number, сохранение исходных source/family/capture epoch, targets после полного capture, байтов первого raw trial и продолжение после частичной отмены. Off не должен создавать C0. Пакеты cold/stopped/warm и request-boundary.json сохраняются через production serializers.

На дату исходной постановки эти13 cases ещё **не были собраны и выполнены**;
их последующая приёмка указана выше. Они не подтверждают сами по себе
C0 present/asymmetric, все Reset/Default/import/retarget и callback/authority
сочетания. Остальные механизмы засчитываются по собственным принятым
[A/L/H1-контрактам](AlgorithmLifecycleAccepted-20261203.ru.md), а не по
одному этому семейству. Исторический кандидат сам по себе не закрывал
export/import mismatch, scorer16, Console Train→Test или научную матрицу.
