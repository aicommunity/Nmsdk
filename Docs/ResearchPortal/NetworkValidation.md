# Проверка восстановления связи и очереди / Recovery and queue verification

## RU

Результат приёмки 10.03 относится к [восстановлению связи](ConnectionRecovery.md) в общем проекте Fig5. [Машинный протокол](ConnectionRecoveryChecks.json) связывает проверки на четырёх машинах, результаты двух переходов между рабочими местами и повторный прогон на локальной Windows. В [исходных измерениях](ConnectionRecoveryEvidence.json) отдельно сохранены состояния процессов, команды, квитанции и контрольные суммы файлов. Скрипт `test_network_recovery.py` сопоставляет 34 записи расчётов и 46 идентификаторов команд.

### Почему проверку повторили

В первой полной серии прошли 143 из 144 проверок CTest. В Firefox при чтении очереди после запуска из окна не подтвердился источник расчёта. Номер запуска сохранился в журнале. Содержимое исходного ответа не сохранилось, поэтому однозначно установить причину этого сбоя нельзя.

В отдельном эксперименте мы задержали пустой ответ, запрошенный при открытии страницы. К моменту его доставки в очереди уже находился приостановленный расчёт с правильными номером, источником и редакцией проекта. Прежняя проверка принимала первый полученный ответ с адреса очереди и воспроизвела сообщение об ошибке.

Теперь проверка учитывает только запросы, начатые после установки наблюдателя. Она сопоставляет объекты запроса и ответа, дожидается окончания передачи и проверяет единственный подходящий расчёт, его состояние, инициатора и источник. Проверка отображения в окне сохранена. Рабочий протокол очереди не менялся.

В Chromium и Firefox принудительная задержка и обычный запуск завершились одинаковыми рядами и четырьмя подтверждёнными воздействиями. Отдельно в обоих браузерах проверены исходный и изменённый варианты модели при запуске из окна. Во второй полной серии прошли 145 из 145 проверок CTest, в том числе 309 тестов Python внутри одной из проверок. В серию впервые включён отдельный сценарий утраты ответа.

### Границы проверки

Смена рабочего места подтверждена между Windows и двумя узлами Linux для двух конкретных расчётов. Проверка с задержкой пустого ответа проверяет механизм наблюдения в браузерном тесте. Она не доказывает устойчивость произвольной сети. Переход на другую машину требует отдельного зарегистрированного удостоверения. Результаты индивидуального обучения при этом не переносились.

## EN

The [acceptance record](ConnectionRecoveryChecks.json) binds the [recovery series](ConnectionRecoveryEvidence.json), two physical workstation transfers and the local Windows regression results. The verifier checks 34 runs and 46 command identifiers.

The initial suite passed 143 of 144 CTest cases. A Firefox check failed to confirm a queue entry's origin. The original response body was unavailable. Delaying an earlier empty response reproduced the same error in a controlled trial. The browser test now correlates completed responses with requests started during observation and still checks the entry, state, initiator, source and rendered view.

Normal and delayed schedule trials in both browsers yielded identical signals, traces and four acknowledged changes. Both native launch trials also passed. All 145 repeat cases passed, including a separate lost-reply case and a verifier with 309 Python tests. Recovery evidence applies to the specified Fig5 model and registered clients. Personal learning records stayed on each workstation.
