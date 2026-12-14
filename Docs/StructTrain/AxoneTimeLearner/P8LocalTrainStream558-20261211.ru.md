# Полный поток локальных Train-окон — 558

Общий PhysicalTrainStream выделен из ManagedTrainStream без изменения
физического чтения. Отдельные классы явно разрешают свои методы;
подмена local методом managed не используется. Последовательные local
Train подключены к read_parent, interleaved по-прежнему отклоняется.

LocalTrainStream читает все dense и feedback samples каждого окна,
проверяет полный входной пакет и все физические терминалы, статические
принимающие банки и tree ownership, actual probe и revision. На каждом
LocalPlasticity-окне независимая recurrence548 измеряет все реальные
arrival/feedback edges, состояния следов и increments. Actual следующий
typed tree, а не proposed ticks из журнала, закрывает транзакцию549:
проверяются все batches, fractional carry, epoch/revision, frozen-control
и неподвижный четвёртый путь. После этого557 проверяет полный порядок,
бюджеты, журналы и все финальные residuals.

Исходный feedback context проверяется как четыре typed NAxoneDelay
с единственным stimulus_port feedback_origin и задержкой40ticks.
Teacher — обычный NDatasetMatrix/NPulseGeneratorTransit, одна пачка,
неизменные амплитуда/длительность/ISI и объявленная нормализация только
Frequency/Delay его генератора. Каждый delivered FIFO sample и actual
teacher/receiver origin проверяются по отдельной измеренной трассе.
Сообщения native о каждом lifecycle/identity check не выдаются за
независимый динамический replay.

Если native Finish при физической потере пакета не сохранил последний
журнал local events, это допускается только явной terminal-negative
веткой. Измеренные edges/increments читаются; отсутствующий native
журнал помечается непроверенным и не достраивается. Default feedback
reader продолжает требовать полный журнал. Для этой ветки есть отдельные
форматные controls с намеренно скрытым существующим журналом; первичка
и исходные журналы сохраняются.

Согласованный current sequential coordinator, его roster/presentations,
отсутствие временных helpers и native cleanup flags проверяются отдельно.
Физика после cleanup требует следующего fresh joint/full archive graph.
Квалификация на прежнем single-receiver P5 не утверждает исполнения
современного P8 coordinator/cleanup и не является новым P8 обучением.

558 на .15: OwnedWorker2GiB/16/14400с, производные≤64MiB.
Все4 P5/50мс teacher/activity×plastic/frozen истории:512paired windows,
480actual learning batches,337931264paired scalar values. Перенос P5→P8
формата меняет только заголовки/порядок столбцов/lossless framing,
с сохранением всех числовых tokens/binary64 и исходных metadata identities.
Исторический report profile явноlegacy557. Временные закрытые projection
и форматные fixture файлы удаляются только в собственном выходном каталоге
после проверки; исходный запечатанный архив не меняется.

Дополнительно4withheld-journal positive format controls и24fault controls:
feedback mode, typed FIFO delay, fixed reference edit, missing feedback,
omitted journal policy и phase mismatch. Полный accepted547 managed50
Train/freshjoint/Cal/export/freeze читается снова, без модели, и его
результат должен полностью совпасть с прежним независимым JSON.
Итого9positive +24negative =33checks; seal P5/восемь SDK до/после неизменны.

Код/протокол публикуются до запуска; source558 до AST/actualrun не принят.
Native/компилятор/Train/Cal/Test/новые claims/reserves не запускаются.
Действующие525/527/551/554/555 не меняются. Full P8 открыт, P7 отложен.
