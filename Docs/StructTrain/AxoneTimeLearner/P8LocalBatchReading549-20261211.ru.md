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
