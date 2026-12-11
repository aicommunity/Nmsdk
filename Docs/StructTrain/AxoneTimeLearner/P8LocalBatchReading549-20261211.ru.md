# Независимое чтение применения локальных поправок и дробной памяти

После qualified548 следующий необходимый слой — применение измеренных
increments_s к фактическим private Delay1. Новый audit_batch принимает
отдельно проверенные по сигналам increments и физические before/after ticks
и revisions. Считает fractional proposal, clipping1…12000, округление
floor(x+.5), неизменную четвёртую опору, epoch и факт изменения модели.
В plastic mode дробная память сохраняется даже без изменения integer ticks;
в frozen mode остаётся прежней, хотя кандидат вычислен. Связь с measured
feedback и полными typed images должна подтверждаться вызывающим reader.

549 на .15 квалифицирует два последовательных реальных P5 batch для тех же
teacher/activity × plastic/frozen случаев. Первые4 measured increments
повторно не пересчитываются: берутся из принятого548 с проверкой SHA/closed
proof. Ещё4 следующих полных dense+feedback окна читаются qualified548.
В каждой паре полные typed tree/receiver images сверяются: менять разрешено
только data.value первых3 private Delay1, остальные параметры/источник/
порядок корней/фиксированная опора остаются прежними. Actual next image,
delay_after_ticks, revision и epoch связываются с журналом edit_journal.

8positive batch +24fault controls =32checks. Ошибки: вымышленная retained
fraction, изменение фиксированной опоры и вымышленная resulting revision.
Это проверка reader на сохранённых физических данных, без новых Native,
Train/Cal/Test, compiler, claims или reservations. Производные format fixtures
в собственном внешнем cache≤64MiB, worker2GiB/16/1800с. Primary/SDK не меняются.

549 ещё не принимает whole LocalTrainStream: остаются phase budget,
typed auxiliary feedback context, полный журнал, final certificate, cleanup,
whole Train/Cal/export/Test и interleaved histories. Source549 до фактических
серверных32checks не квалифицирован; live547/541/525/542/527 не меняются.

## Фактическая квалификация

549 принят на .15:AST3/два finite Git packets/ValidateOnly; worker5216,
creation134414252318676247→exit134414252508857766,natural0/valid/allclosed/noforce,
19.0с. Все32checks:8actual batches/24fault controls. Ещё4сохранённых
полных окна/2640088paired scalars прочитаны qualified548; первые4измерения
548 использованы с проверкой SHA. Все unowned typed physics и SDK неизменны.

В этих проверочных P5 teacher_plastic данных первые3delay ticks изменились
40→104→159, фиксированная опора40 сохранилась; fractional states
104.36887409469811→158.75148769747935,epoch0→1→2. В остальных трёх
контролях сохранены40ticks/epoch0 и прежняя fractional memory. Равенство
первых3путей при одинаковых входах/параметрах/feedback сохранено; reader
не вносит скрытого разделения спайков по номерам и не ломает симметрию.
Это проверка на прежних P5 данных, а не научный результат нового P8target7.

Proof865B/SHA63948a8d10b25853637f45d6dd015e2ae6c98bed9865f3aef5c96d1b42d2c8f4;
checks28012B/SHAc0ff7f8fc01342513b6a816644373a8276a3da037d19e92261d2eb7649c6a323.
Приёмка толькоbatch reader; wholeLocalTrainStream/phase/certificate/typed
auxiliary/cleanup и interleaved histories остаются открытыми.
