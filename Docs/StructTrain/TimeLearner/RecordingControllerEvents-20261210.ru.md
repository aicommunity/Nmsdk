# События контроллера на границах расчёта

Console Train и live finalization используют отдельный логический поток
controller_run. Перед началом и после существующего model.Calculate, до
IncreaseModelTimeByStep, read-only адаптер сравнивает состояние, outcome, номер
попытки, model epoch и счётчики reference/observed/composite/terminal journal.
Изменение записывается событием controller_tick_boundary с фактическим временем
AppendEventAt и binary64 timestamp. Причина сохраняется вместе с изменением.

На неизменном тике JSON не строится, числовой текст не форматируется и файл не
открывается. Используется текущий owner/service, без удержания прежнего графа
после recognition import. Дополнительного Calculate и обхода модели нет.
Счётчики JSON проверяются на точную представимость целого до кодирования.

Поток закрывается вместе с job; cancellation/budget/failed execution дают
complete=false и исходную причину. Нулевое число samples здесь означает поток
событий, а не успешно измеренную физическую пробу. Scientific verdict не
создаётся. Прежние bare/explicit legacy jobs этот адаптер не включают.

Это свидетель границы тика, а не заявление о регистрации всех промежуточных
внутренних переходов внутри одного Calculate. Полные физические решения и
редакции модели по-прежнему проверяются через существующие native evidence,
snapshots и transcript. Нативный тест ChangesAndResetUseActualClockWithoutDuplicateTickEvents
скомпилирован Windows; исполнение на полной SDK ещё требуется.

Исходный план: [R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
