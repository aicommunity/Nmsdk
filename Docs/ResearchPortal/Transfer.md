# Перенос навыка на новый эксперимент с Fig5

## RU

В теме 09 исследователь изменяет амплитуду генератора рядом с началом импульса. В новом задании он должен предсказать, что изменится, если вернуть амплитуду к исходному значению на один такт раньше. Одних результатов расчёта для ответа недостаточно. Исследователь сопоставляет время команды, фактический сигнал и реакцию обеих моделей.

### Как организовать наблюдение

Отдельное испытание 12.03 ожидает участника. Число зарегистрированных наблюдений равно нулю. Сначала прочтите [протокол](Transfer/Protocol.ru.md) и подготовьте чистую очередь. Дайте исследователю только один лист, [F](Transfer/Participant-F.ru.md) или [G](Transfer/Participant-G.ru.md). До открытия графика зафиксируйте прогноз и ожидаемый признак, который мог бы его опровергнуть. Наблюдайте за действиями в браузере и Проектировщике. После завершения зафиксируйте объяснение и фактически оказанную помощь. Отдельно оцените, смог ли участник выполнить повтор из штатного окна.

Для записи скопируйте [пустую форму](Transfer/Record.json) в личный рабочий каталог. Порядок заполнения приведён в [описании полей](Transfer/Record.ru.md). Доступ к [пояснению для наблюдателя](Transfer/Observer.ru.md) и [контрольным измерениям](Transfer/Reference.json) во время выполнения задания изменит условия наблюдения. При знакомстве участника с ответами заранее отразите это в форме. Не помещайте частные записи участников в репозиторий.

### Воспроизводимая проверка

Из корня исходного дерева первую команду выполняют для проверки согласованности материалов и начального состояния формы. Вторая запускает тесты. В третьей укажите путь к заполненной копии.

```text
python -B Scripts/ResearchPortal/transfer_reference.py
python -B -m unittest discover -s Scripts/ResearchPortal -p test_transfer_check.py
python -B Scripts/ResearchPortal/transfer_reference.py --record <record.json>
```

Контрольную серию получили через программный интерфейс диспетчера. Она включает один исходный расчёт, четыре изменённых эксперимента и четыре повтора. Во всех девяти записях проверено по 3 200 тактов. Для каждого повтора восстановлены команды и сопоставлены все девять величин на каждом такте. Каждый повтор совпал со своим первичным расчётом. В отдельной проверке семь намеренно изменённых копий не прошли сверку. Пройдены 12 тестов формы и контрольных данных.

При наличии исходных записей добавьте к первой команде `--bundle <directory> --out <new.json>`. В рабочей серии две независимые сверки, включая проверку после переноса сценария в основное дерево, дали одинаковую контрольную сумму отчёта SHA-256 `66eda67bd3770b23d7b5f1158674e937998fb793106767b08bb33ce502e50155`. Пакет технических записей хранится отдельно от курса. Другая серия получит собственные номера запусков, отметки времени и контрольную сумму.

Состояние пустой формы `pending` означает, что ещё нет наблюдений. Во всех режимах `automaticCredit` остаётся ложным. По содержимому журнала нельзя установить, кто самостоятельно сформулировал прогноз, использовал ли он подсказку и как объяснил расхождение. Итоговое решение и его основания записывает наблюдатель.

## EN

[Study protocol](Transfer/Protocol.ru.md) and [record format](Transfer/Record.ru.md) for a new Fig5 task. Give the participant just one worksheet, [F](Transfer/Participant-F.ru.md) or [G](Transfer/Participant-G.ru.md). Keep the observer notes and reference values separate. Record the prediction before revealing the signal, the actual actions in the browser and Designer, any help and the participant’s interpretation. Keep individual records outside version control.

The technical reference covers nine dispatcher runs of 3,200 ticks each. All four replays matched their original traces. Twelve tests passed and seven altered copies were rejected. The technical client used the dispatcher API. The participant study remains pending with zero observations. The checks above validate recorded data and never award transfer credit.
