# Перенос навыка на новый эксперимент с Fig5

## RU

В теме 09 исследователь изменяет амплитуду генератора рядом с началом импульса. В новом задании он должен предсказать, что изменится, если вернуть амплитуду к исходному значению на один такт раньше. Одних результатов расчёта для ответа недостаточно. Исследователь сопоставляет время команды, фактический сигнал и реакцию обеих моделей.

### Как организовать наблюдение

Отдельное испытание 12.03 ожидает участника. Число зарегистрированных наблюдений равно нулю. Сначала прочтите [протокол](Transfer/Protocol.ru.md) и подготовьте чистую очередь. Дайте исследователю только один лист, [F](Transfer/Participant-F.ru.md) или [G](Transfer/Participant-G.ru.md). До открытия графика зафиксируйте прогноз и ожидаемый признак, который мог бы его опровергнуть. Наблюдайте за действиями в браузере и Проектировщике. После завершения зафиксируйте объяснение и фактически оказанную помощь. Отдельно оцените, смог ли участник выполнить повтор из штатного окна.

Для записи скопируйте [пустую форму](Transfer/Record.json) в личный рабочий каталог. Порядок заполнения приведён в [описании полей](Transfer/Record.ru.md). Доступ к [пояснению для наблюдателя](Transfer/Observer.ru.md) и [контрольным измерениям](Transfer/Reference.json) во время выполнения задания изменит условия наблюдения. При знакомстве участника с ответами заранее отразите это в форме. Не помещайте частные записи участников в репозиторий.

### Комплекты для наблюдения на Windows

На Windows 08 в `D:\nm-portal-01\stage15\Media24-01` подготовлены два внутренних комплекта. Передайте только выбранный ZIP. В соседних каталогах есть контрольные данные. В каждом архиве 91 файл, различается только `Task.md`. Включены Проектировщик, консоль, диспетчер и портал 0.0.0.24, библиотеки из Full 0.0.0.21 и две копии исходного Fig5. Python участнику не нужен.

| Файл | Байт | SHA-256 |
| --- | ---: | --- |
| Fig5-F.zip | 44163605 | `da45884e94f35ce5f9a736d869bc06bdf18808ee1b272dc9dcee3b89236eceba` |
| Fig5-G.zip | 44163607 | `27d5e3b8972a3c5d8bcaf4a85a18770c914743e521aa63290d5d5b3df570bbac` |

Проверьте архив командой `Get-FileHash`. В отдельном профиле Windows распакуйте его в новую доступную для записи папку. Откройте в ней три окна PowerShell. В первом запустите диспетчер и дождитесь `READY`.

```powershell
$env:QT_QPA_PLATFORM='offscreen'
.\Service\NeuroModelerDispatcher.exe --workspace "$PWD\queue" --console "$PWD\Service\NeuroModelerConsole.exe" --fig5 "$PWD\Service\Fig5"
```

Во втором запустите Проектировщик.

```powershell
$project="$PWD\Fig5\project.ini"
Set-Location Designer
.\NeuroModeler.exe --scenario designer --config $project
```

В третьем запустите портал.

```powershell
.\Service\NeuroModelerPortal.exe --workspace "$PWD\queue" --port 18725
```

Сверьте адрес с сообщением запуска. В чистом профиле браузера откройте [управление](http://127.0.0.1:18725/#control). Убедитесь, что очередь пуста. Сообщите участнику абсолютный путь к папке `queue` и откройте `Task.md`. После завершения дождитесь окончания расчётов, закройте Проектировщик и остановите портал и диспетчер в их окнах.

### Проверка комплектов

В пробной серии программный клиент отправил вторую команду до подтверждения первой и получил `schedule_pending`. В итоговой серии клиент ждал подтверждения каждой команды на начальной паузе. Из каждого архива выполнены контроль, два интерактивных расчёта и повтор второго по квитанции через локальный интерфейс HTTP. Во всех восьми записях проверены 3 200 тактов, сигнал и маркеры разрядов. Оба повтора совпали с первичными записями по девяти столбцам с допусками [проверки](../../Scripts/ResearchPortal/transfer_reference.py). Отдельно в каждом комплекте проверены два окна Проектировщика на изолированном рабочем столе, два фоновых расчёта и перезапуск диспетчера и портала. Ручной запуск по инструкции и действия участника ещё предстоит проверить.

Описи и протоколы в `C:\nm-portal\stage15\coherent24\windows` хранятся в файлах `media01.json`, `measure01.json`, `measure02.json`, `trial01.json` и `trial02.json`. Они содержат контрольные данные и предназначены для организатора.

### Задержка подтверждения в браузере

Пока исполнитель не подтвердил команду, редактор амплитуды скрыт, продолжение и отмена временно недоступны. После подтверждения проверьте число команд в расписании. Если другую команду добавили из соседнего окна, в редакторе останутся введённые вами значения. Если число команд изменилось неожиданно, уточните у другого исследователя, какую команду он добавил, прежде чем отправлять свою.

Для проверки этого случая используйте `ctest --test-dir <build> -C Release -R "ResearchPortal[.]Schedule[.]Delay[.]" --no-tests=error --output-on-failure`. Нужен настроенный `NMSDK_PORTAL_BROWSER_PYTHON` с Chromium и Firefox. [Сценарий](../../Scripts/ResearchPortal/schedule_delay.py) задерживает только отображение счётчика подтверждений. Диспетчер, консоль, команды и результаты настоящие. Первый клиент задаёт уменьшение амплитуды, пока в браузере введён момент возврата. Затем из браузера отправляют сохранённую команду и продолжают расчёт.

В Windows на версии 0.0.0.24 в обоих браузерах проверены блокировка до подтверждения каждой команды, сохранение черновика и точное исполнение двух воздействий. Для варианта Fb высоты импульсов составили 0,25 и 1. За 3 200 тактов зарегистрировано по одному разряду, у CSNM на такте 2 417, у IaF на такте 2 420. Это инженерная проверка, без участия исследователя.

### Воспроизводимая проверка

Из корня исходного дерева первую команду выполняют для проверки согласованности материалов и начального состояния формы. Вторая запускает тесты. В третьей укажите путь к заполненной копии.

```text
python -B Scripts/ResearchPortal/transfer_reference.py
python -B -m unittest discover -s Scripts/ResearchPortal -p test_transfer_check.py
python -B Scripts/ResearchPortal/transfer_reference.py --record <record.json>
```

Контрольную серию получили через программный интерфейс диспетчера. Она включает один исходный расчёт, четыре изменённых эксперимента и четыре повтора. Во всех девяти записях проверено по 3 200 тактов. Для каждого повтора восстановлены команды и сопоставлены все девять величин на каждом такте. Каждый повтор совпал со своим первичным расчётом. В отдельной проверке семь намеренно изменённых копий не прошли сверку. Проверку формы и контрольных данных дополняет сверка записей технического прогона.

При наличии исходных записей добавьте к первой команде `--bundle <directory> --out <new.json>`. В рабочей серии две независимые сверки, включая проверку после переноса сценария в основное дерево, дали одинаковую контрольную сумму отчёта SHA-256 `66eda67bd3770b23d7b5f1158674e937998fb793106767b08bb33ce502e50155`. Пакет технических записей хранится отдельно от курса. Другая серия получит собственные номера запусков, отметки времени и контрольную сумму.

Состояние пустой формы `pending` означает, что ещё нет наблюдений. Во всех режимах `automaticCredit` остаётся ложным. По содержимому журнала нельзя установить, кто самостоятельно сформулировал прогноз, использовал ли он подсказку и как объяснил расхождение. Итоговое решение и его основания записывает наблюдатель.

### Проверка действий в браузере и Проектировщике

Перед приёмкой проверьте доступность задания на чистой очереди. В дереве сборки с включённым `NMSDK_PORTAL_LIVE_QT_TESTS` и настроенным `NMSDK_PORTAL_BROWSER_PYTHON` выполните следующую команду. Нужны Chromium и Firefox для Playwright и собранные приложения. Путь к дереву сборки укажите вместо `<build>`.

```text
ctest --test-dir <build> -C Release -R "ResearchPortal[.]Transfer[.][FG]$" --no-tests=error --output-on-failure
```

[Сценарий](../../Scripts/ResearchPortal/transfer_rehearsal.py) запускает контроль и два изменённых эксперимента в порядке, предусмотренном в листе участника. Браузер ожидает подтверждения обеих команд до продолжения с паузы. В журнале он проверяет время перед тактом, под графиком — время конца такта. В обоих интервалах проверяются по десять отсчётов сигнала, включая такты перед импульсом и сразу после него. Затем проверяются все маркеры разрядов. В окне фоновых расчётов тест выбирает нужную запись из трёх по номеру, сверяет квитанцию и запускает повтор на паузе. Браузер продолжает именно этот повтор. Сопоставление с первичной записью и сравнение с архивом проверяются отдельно.

В [протоколе для организатора](TransferRehearsal.json) сохранены восемь технических запусков на Windows. Для F использован Chromium, для G — Firefox. Консоль, диспетчер и портал взяты из [сборки 0.0.0.23](CandidateBuild.json). Для управления штатным диалогом использована отдельная тестовая сборка Проектировщика с Qt offscreen. Обе последовательности также прошли в локальном дереве CTest. Вариант G проверяет выбор более раннего из двух изменённых экспериментов. Каждая последовательность начиналась с пустой очереди.

Не показывайте протокол и тестовые каталоги участнику. Сценарий не заполняет формы, не проверяет объяснение исследователя и не засчитывает навык. Физический экран и взаимодействие человека с интерфейсом здесь не оценивались.

## EN

The Schedule.Delay tests in Chromium and Firefox delay only the displayed acknowledgement count. A second client submits the first command while the browser retains a draft. The tests verify control availability, the actual two-command journal and the Fig5 pulse and spike measurements over 3,200 ticks.

Two internal Windows kits contain identical binaries and a single distinct worksheet each. Each archive passed four HTTP runs including a replay, plus a separate two-window queue restart test. The manual setup and the participant study are pending.

The [technical rehearsal](TransferRehearsal.json) checks both worksheets in separate empty queues. Chromium and Firefox submit the runs. A Qt offscreen test build of the Designer confirms the selected receipt and requests a paused replay. The browser resumes the replay and checks the comparison with the primary run separately from the publication archive. No participant was observed or credited.

[Study protocol](Transfer/Protocol.ru.md) and [record format](Transfer/Record.ru.md) for a new Fig5 task. Give the participant just one worksheet, [F](Transfer/Participant-F.ru.md) or [G](Transfer/Participant-G.ru.md). Keep the observer notes and reference values separate. Record the prediction before revealing the signal, the actual actions in the browser and Designer, any help and the participant’s interpretation. Keep individual records outside version control.

The technical reference covers nine dispatcher runs of 3,200 ticks each. All four replays matched their original traces. Twelve tests passed and seven altered copies were rejected. The technical client used the dispatcher API. The participant study remains pending with zero observations. The checks above validate recorded data and never award transfer credit.
