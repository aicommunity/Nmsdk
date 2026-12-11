# Полная последовательность локальных предъявлений — 556

Новый `p8_local_journal_reading.py` проверяет недостающую часть будущего
локального reader: весь порядок CapturingReferences→LocalPlasticity→
FinalVerification, бюджеты, счётчики фактических окон/наблюдений,
уникальные trials, каждый журнал и переход epoch/revision/delay,
сохранение дробного состояния между партиями и frozen-control.
Финальные residuals пересчитываются по четырём исходным и четырём свежим
финальным наблюдениям; учитываются MissingInitialReference,
InvalidObservation и честные OutsideTolerance/Exact. Положительный
сертификат не требуется для принятия отрицательного результата.

Досрочный физический отказ допускает только последний неполный journal
entry с соответствующей причиной; он не разрешает пропустить окна
посередине или заимствовать финальный сертификат. Числа потенциалов
сохраняются в условных единицах. Допуски амплитуды складываются как
absolute + relative·abs(reference), согласно FinalVerification.cpp.

Квалификация выполняется на .15 в OwnedWorker2GiB/16/1800с,
выходы≤16MiB. Используются четыре уже закрытых50мс P5 истории
physical_teacher/receiver_activity × plastic/frozen из принятого548.
Читаются все Train metadata каждой истории, максимум128 на случай,
с проверкой исходных stored/raw hashes и typed identity components.
Перед и после проверяется весь исходный seal P5 и восемь SDK repositories.
Планируются4positive histories +9semantic faults на каждую =40checks:
phase, пропуск journal, бюджет, счётчик наблюдений, plasticity,
terminal revision, повтор trial, события вне plastic phase, сертификат.

Это проверка всего метаданного журнала и финальных residuals.
Она не утверждает повторного чтения dense/feedback всех окон,
независимого пересчёта каждого batch из измеренных событий или проверки
вспомогательных typed feedback images/cleanup. Для них остаются
квалифицированные548/549 и будущая интеграция LocalTrainStream.
Не подменять phase helper полной научной приёмкой нового P8 локального опыта.

Native, новые модели, compiler, Train/Cal/Test, claims и reserves не запускаются.
Source556 до серверных AST и40actualchecks не принят. Действующие525,
527,551,554,555 не изменяются. P8 продолжается прежде P7.
