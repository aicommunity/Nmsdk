# Interleaved managed: чтение private mutation receipts /641

Реализован audit_managed_private_receipts в p8_interleaved_receipt_reading.
Сначала для всех получателей повторно проверяются полный physical peer ledger
и numeric journal640. Для каждого шага сопоставляются реальный before/after
Tree SHA и committed receipt; число записей должно совпадать с наблюдаемым
числом собственных delay edits. Проверяются точный schema1 kind, terminal_delays,
committed=true, исходный run_id, fresh session1, собственный порядковый номер,
frequency20000/controller_version2, неизменный receiver SHA, physical change
и false peer_adoption_authorized/native_execution_attested. Полная история
в cohort session должна точно равняться объединению step receipts.
Отсутствующую запись нельзя заменить одним флагом tree_changed.

Это профиль первого fresh managed M4 private обучения текущего native body,
а не универсальный контракт повторного использования/роста контроллера.
Для receiving-bank edits, local methods и последующих session нужны отдельные
явные профили. Serialized receipt не выдаёт полномочия на Native, чужой edit,
изменение общего ствола или перенос certificate. Истинное выполнение всё ещё
должно подтверждаться независимой архивной/процессной provenance.

## Модельное время

Проверены NNeuronAxoneTimeLearner.cpp/BeginPrivateMutation, PublishPrivateMutation
и AxoneArborTrainingBinding.cpp/FinishPrivateStep. Receipt создаётся до записи,
commit не меняет model clock, cohort проверяет непрерывность writer history.
В scientific model helper Reset(arbor,true) обнуляет время каждого Train окна;
Calculate выполняет30001шаг при20кГц. UTime использует microseconds,
DoubleTime=Time/1000000, IncreaseModelTimeByStep добавляет1000000/frequency.
Эти строки также прочитаны из Rdk d59225a760d62de3ebb5843a0355e8130d6d0dc0.
Поэтому для конкретного fixed body закрытый clock равен1500050, а не1500000.
При другой сетке/политике rewind требуется новый протокол, не ослабление
проверки текущего. Модельное время не является временем CPU/Windows.

## Квалификация

Source Root e87f123d26b851f93e537b073632f15ba46ffa5c /
Bin1579bccc9c205d96a3069df91da326c57ecdc6dd,
16source files, packs88136/25078B, server AST/ValidateOnly0errors.
AX641-PrivateReceiptQualification зарегистрирован один раз на .15.
Все42test methods прошли:34schedule/peer/numeric плюс8receipt checks.
Positive synthetic fixtures покрывают1/2/4/8/16получателей. Негативные проверки
отвергают чужие tree/receiver SHA, session/sequence/run, clock/frequency/version,
bank/uncommitted receipt, потерю или лишний noop receipt, расхождение полной
истории и попытку выдавать receipt за Native/peer authorization.
actual_M4_interleaved_Native_read=false; реальные научные receipts этим ещё
не приняты. Модели, Train/Cal/Test, claims и reserves не запускались.

Job Local\AxoneWorker-1fd35943-3091-462e-ab35-5d479d9342dc,
creation134414902247785583/exit134414902278182874,
2GiB/16/1800с, natural0/valid/allclosed/noforce за3.062с.
14compact raw receipts+inventory/attrs сохранены на .15E Reviews/
p8-receipt641-qualification-01 и Root/Bin Attempts/p8-receipt641.

В19:12:18UTC на .15 и19:12:40UTC на .8 подтверждены все14исходных Native
с прежними PID/FILETIME и растущим CPU.629/630/633 иobserver634 живы.
Считать эти живые задачи завершёнными или перезапускать их нельзя.

Следующее: объединить physical/schedule/peer/numeric/receipt reader с полным
fresh-joint/Cal/typed export, квалифицировать единый frozen context, выполнить
исходную научную R2seq/roundrobin пару и её отдельные Test/cold imports.
Новые local interleaved методы, остальная P8, вся основная P7 и10partial P6
не заменяются этими controls. Итоговая цель остаётся открытой.