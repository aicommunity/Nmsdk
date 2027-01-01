# NeuroModeler Research Portal

## RU

В [сводке по 17 этапам](Progress.md) приведены результаты проверок, ссылки на отчёты и оставшиеся задачи.

[Исправления и результаты экспериментов](ResultChanges.md) сопоставлены отдельно для последующего исследования. К разбору приложена [таблица всех 634 числовых расхождений](SavedDifferences.csv) в сохранённых проектах Windows и Linux.

Исходную версию, работу над курсом, проверку статей и управление расчётами объединяет [реестр](plan.json). Он содержит 17 этапов. Для каждого этапа указаны ответственное направление, обязательные предшественники, условия приёмки и отдельные проверки. Состояние этапа меняют только после проверки результатов. [Исходные версии](baseline.json) фиксируют вершины develop2 и master до начала работ.

[Отчёт исходной проверки](Baseline.md) и [результаты по сборкам](BaselineChecks.json) описывают первый этап.

[Инвентаризация](Inventory.md) связывает возможности и справку с каталогами проектов и библиографией.

[Проверка двух архивов](Archives.md) и [сверка авторских данных](SourceCheck.json) отделены от самостоятельных расчётов.

[Запись эксперимента](ExperimentRecord.md) связывает снимок проекта с каналами, воздействиями и результатом.

[Команды трёх окон](GuiCommands.md) и [проверка генерации описаний](ComponentChecks.md) уточняют состав работ по справке. [Справка по расчётам](Manual.md) описывает поиск в портале и вызов из меню, диалогов и консоли. [Сводка проверки справки](ManualCoverage.md) показывает охват реестра и ограничения.

[Первый разбор Fig5](Portal.md) открывается локально. [Методическая проверка](Fig5Method.md) объясняет критерии измерения и интерпретации. [Отчёт этапа 04](PortalValidation.md) содержит результаты проверок серверов и браузеров.

[Диспетчер и независимый расчёт Fig5](Dispatcher.md) описывают запуск, повторное подключение и численную проверку. [От публикации к собственному эксперименту](ArticleRoutes.md) показывает, где найти результаты Fig5 и Iris2022 в текущей редакции.

[Список открытых окон](Desktop.md) показывает, как различать процессы NeuroModeler и рабочие области внутри одного приложения.

[Создание копии](ProjectCopy.md) показывает, как сохранить текущие параметры и графики Fig5 с проверкой исходного проекта после копирования.

[Конфликт версий на диске](Disk.md) разбирает, как сохранить оба варианта эксперимента, если два окна открыли один проект или используют общий файл параметров.

[Изменение амплитуды](Designer.md) позволяет проверить правку в обоих направлениях и разрешить конфликт между браузером и Проектировщиком.

[Совместная проверка](Live.md) прослеживает обе правки одной ячейки в одном сеансе и после перезапуска диспетчера.

[Повторное открытие и смена номера канала](Reopen.md) показывает, как отличить смену проекта от изменения редакции и избежать правки соседнего канала.

[Проверка сохранения](Saving.md) помогает различить текущее значение, записанную редакцию проекта и независимую копию, а также восстановить квитанцию после потери ответа.

[Входной сигнал Fig5](FixedInput.md) показывает, какие амплитуды допустимы для расчёта и как обнаружить первое расхождение с заданием.

[Фоновый расчёт по снимку Fig5](Background.md) позволяет изменить амплитуду, передать несохранённую редакцию в очередь и проверить, какой сигнал поступал на входы нейронов.

[Очередь в Проектировщике и браузере](NativeQueue.md) связывает три задания с окнами, из которых исследователь запускает, продолжает и отменяет расчёты.

[Пауза между тактами Fig5](DesignerSteps.md) показывает, как продолжить расчёт на той же модели и проверить, что ни один такт не пропущен и не выполнен дважды. Описана проверка механизма в приложении Qt.

[Расчёт в открытом Проектировщике](ApplicationRun.md) связывает команды программы и портала. В четырёх сериях проверяются полная запись, остановка после первого импульса и выход до начала вычислений.

[Открытие копии Fig5 из портала](Opening.md) показывает, как различать три одноимённых проекта, восстановить связь после перезапуска диспетчера и по результатам расчёта проверить выбор экземпляра.

[Восстановление связи с Проектировщиком](Recovery.md) помогает установить, какую команду приняла программа при потере ответа браузером. Разобраны открытие копии, сохранение файлов и подготовка расчёта.

[Две консоли Fig5](LabSession.md) помогают различить скрытое окно лаборатории и независимое задание в очереди, а затем сравнить записи по именам столбцов.

[Управление одним запуском из двух интерфейсов](LabControl.md) позволяет передавать шаг, паузу, продолжение и остановку между лабораторией и браузером и проверять, какое действие приняла программа.

[Сохранение при выходе из другого окна](LabExit.md) показывает, как отличить прерванную запись от эталона и проверить её после повторного открытия.

[Черновик структурного обучения](TrainingSave.md) помогает различить внешнюю правку файла и повторное открытие проекта при сохранении из скрытого окна.

[Два способа запуска Fig5](Integration.md) сопоставляют запись в Проектировщике с расчётом по снимку и сводят результаты проверок этапа 06.

[Команда, такт и отсчёт](TickJournal.md) показывает, почему изменение амплитуды в ходе импульса проявляется на следующем фронте и какие события нельзя восстановить по графику.

[Расписание воздействий](WorkerSchedule.md) сопоставляет принятые и исполненные команды в фоновом расчёте Fig5.

[Управление одним расчётом из двух окон](ScheduleDelivery.md) показывает, как разделить четыре команды между браузером и Проектировщиком и проверить их исполнение.

[Изменение амплитуды в открытой модели](DesignerSchedule.md) сопоставляет четыре варианта запуска и показывает, что запишется при отмене до первого такта.

[Повтор расчёта по архиву](WorkerReplay.md) связывает первичную квитанцию с повтором в консоли и поясняет, как определить первое расхождение.

[Повтор в Проектировщике](DesignerReplay.md) показывает, как продолжить расчёт из другого интерфейса и сверить команды в порядке их исполнения.

[Повтор фонового расчёта](QueueReplay.md) позволяет сравнить результат с первичным экспериментом и архивом публикации.

[Два импульса в эксперименте Fig5](Fig5Pilot.md) связывают измерения по архиву и в лаборатории с пятью вариантами интерактивного расчёта.

[Практикум исследователя](Course.md) открывает девять независимых тем и отдельно учитывает числовые ответы и практические действия.

[Проверка действий в двух интерфейсах](Practice.md) поясняет, когда можно перенести запись из окна программы и что подтверждают консоль и сервер.

[Выбор компонентов](Components.md) описывает отдельный установщик NeuroModeler, изменяемые наборы Lite и Full и сверку штатных примеров. [Испытание каждого флажка](ComponentTrials.md) включает проверку начальной настройки моделей. [Проверка сохранённых проектов](ProjectReopening.md) показывает, как меняется структура при коротком запуске. [Графики двух примеров](ExamplePlots.md) показывают, как сверить реальные значения после повторного открытия. [Сверка 340 проектов](ExampleSet.md) охватывает все три вида поставки на Windows и Linux. [Проверка веб-разделов](WebParts.md) охватывает все семь сочетаний курса, публикаций и управления. [Испытание Lite и Full](Modular.md) показывает, какие архивы получены и что сохранилось после смены состава.

[Проверка графических модулей Qt](QtDeployment.md) устанавливает, какой файл использует приложение на каждом рабочем столе.

[Занятие 10 в установленном Developer](InstalledPractice.md) связывает прогноз, расчёт, изменение класса и проверку сохранённого результата. [Проверка Developer в Windows](WindowsDeveloper.md) помогает заранее проверить совместимость компилятора и библиотек.

[Повторная сборка Developer в Linux](DeveloperRelink.md) показывает, как различить изменение амплитуды и сдвиг сигнала на один такт.

[Практикум C++ с отдельным комплектом инструментов](DeveloperTools.md) описывает сборку и проверку двух вариантов источника импульсов, передачу проекта и повтор расчёта.

[Запуск после отключения установочного носителя](InstalledLauncher.md) показывает, как воспользоваться установленной программой на Windows и Linux, повторить эксперимент Fig5 и проверить сохранность результатов.

[Один комплект для трёх выпусков Ubuntu](LinuxStartup.md) описывает установку, запуск Проектировщика, расчёт Fig5 и границы проверки в минимальном окружении.

[Переход между версиями](EditionTransfer.md) описывает отдельную установку, обновление Full, возврат к прежней версии и сохранность журнала в браузере. Для [проектов из 1.2.4.2](ActualTransfer.md) проверен перенос файлов в новую установку. Для [двух проектов из зарегистрированной версии 1.2.2.0](RegisteredUpgrade.md) сопоставлены расчёты до и после обновления Full на Windows.

[Проверка сборок 0.0.0.21](CoherentBuild.md) связывает исходные файлы, программы, три варианта поставки и результаты проверки семи проектов.

[Сокращённый порядок проверок](InstallationChecks.md) определяет, когда достаточно автотестов, когда нужна установка и как выбрать семь проектов.

[Установка и восстановление](Delivery.md) показывает, для каких сборок проверены запуск, обновление и сохранность результатов. [Ведомость](DeliveryEvidence.json) связывает архивы с измерениями и отмечает ограничения чистых систем.

[Измерения Fig5](RecorderCost.md) сопоставляют время расчёта и расход памяти с записью данных и без неё. Для обоих режимов проверены точки графиков IaF и CSNM.

[Прямые расчёты между рабочими местами и серверами](NetworkTrials.md) показывают, как проверены остановка службы, восстановление задания и независимый повтор.

[Практикум C++](Developer.md) связывает прогноз сигнала с регистрацией компонента, отладкой и расчётом на другой машине.

[Проверка заданий и разборов](LessonReview.md) показывает, как по архивным данным уточнены ответы в курсе и сравнения реализаций в публикациях.

[Независимая проверка публикаций и курса](IndependentReview.md) описывает подготовку материалов научного рецензента, методиста и наблюдателя и раздельную проверку записей.

[Протокол проверки переноса навыка](Transfer.md) разделяет прогноз исследователя, выполнение незнакомого эксперимента и объяснение результата. Наблюдатель выдаёт участнику только один лист задания.

[Чистые сборки справки для Windows](GuideWindows.md) проверяют обе локализации штатного окна и запуск Fig5.

[Разбор публикаций](Science.md) объединяет задания по данным 12 работ, измерение N02Size и самостоятельную тему о кабельной модели. [Проверка научных заданий и состава портала](ScienceReview.md) показывает границы сделанных выводов и перечень доступных материалов.

Если установлен раздел «Публикации», в блоке «Материалы и справка» тем 04 и 05 есть прямые ссылки на разборы. В теме 04 сравните время первого разряда с моментом максимума по рисунку 5 (28.01). В теме 05 сначала выясните, какие решения изменились при одинаковом числе ошибок (30.01). Затем [сопоставьте задержки при одинаковой структуре](IrisPairs.md) внутри одной пары проектов (30.05). Ссылка под заданием возвращает к соответствующему упражнению или к началу темы. При переходе в той же вкладке сохраняются черновик ответа и текст вывода. После перезагрузки текст вывода теряется. Ответ в разборе публикации не засчитывается как выполнение упражнения курса.

[Последовательное обучение Iris2022](IrisSources.md) сопоставляет опубликованные итоги с ответами на отдельные объекты и изменениями структуры нейрона. [Практикум](IrisPractice.md) показывает сравнение режимов, расчёт с паузами и запуск отдельной контрольной серии. [Порядок проверки](IrisVerification.md) охватывает исходные сигналы, ответы и повторный расчёт. Отдельно проверено [восстановление при прерывании записи](IrisStorage.md). В [итогах второго пилотного эксперимента](IrisPilot.md) сопоставлены десять полных серий и результаты изменения условий расчёта. Отдельно приведены [три дополнительные серии на Windows и Linux](IrisReplications.md). В [задании 30.05](IrisPairs.md) сравниваются входные задержки и решения при заданной структуре нейрона.

[Проверка вычислительной среды](ComputeEnvironment.md) объясняет, как проверить классы выбранной сборки до первого такта и сопоставить два варианта Fig5 с разным числом сегментов. В [руководстве по выбору сервера](ServerSelection.md) приведены примеры настройки и результаты переключения между машинами. [Общий проект Fig5](SharedProject.md) показывает, как два исследователя сравнивают свои варианты модели и повторяют расчёты друг друга. В [руководстве по восстановлению связи](ConnectionRecovery.md) описаны сверка команд и смена рабочего места. [Итоги проверки связи и очереди](NetworkValidation.md) включают разбор сбоя в Firefox.

### Порядок разработки

В Nmsdk, Bin, Rdk и Nmsdk-PulseLib используется ветка `feature/neuromodeler-research-portal`. Основанием служит свой коммит develop2 в каждом репозитории. Четыре другие библиотеки остаются на закреплённых ревизиях. Если потребуется их менять, сначала создайте такие же ветки от проверенных develop2.

Ветки задач создавайте от соответствующей рабочей ветки. Выполняйте `git merge --no-ff` сначала в затронутых подмодулях, затем в Nmsdk с обновлением ссылок. В файле `.gitmodules` указана master. Для проверяемой сборки используются конкретные коммиты. В чистой копии выполните `git submodule update --init --recursive` без флага `--remote`.

После каждого проверенного слияния в рабочую ветку выполните `python -B Scripts/ResearchPortal/progress.py --quiet --sources`, затем `python -B Scripts/ResearchPortal/sync_feature.py --push`. Сценарий сверяет с `origin` ветку `feature/neuromodeler-research-portal` и закреплённые версии подмодулей. Он отправляет подмодули первыми и подтверждает удалённые коммиты до отправки Nmsdk. При расхождении истории разберите изменения и повторите проверку. Для одной только сверки опустите `--push`. Код возврата 2 означает, что есть изменения для отправки.

После приёмки всех работ на этапе 15 следует слияние в develop2. После проверки совместной сборки develop2 на этапе 16 следует слияние в master и повторная проверка на этапе 17. На каждом переходе обязателен отдельный коммит слияния в каждом изменённом репозитории. Публикация комплектов выполняется отдельно.

### Контроль выполнения

Команды выполняются из корня Nmsdk. Для сценариев сопровождения нужен Python 3.10 или новее. В приложение, диспетчер и веб-сервер эти сценарии не входят.

```sh
python -B Scripts/ResearchPortal/progress.py --sources
python -B -m unittest discover -s Scripts/ResearchPortal
python -B Scripts/ResearchPortal/progress.py --quiet --require 15
```

Первая команда проверяет реестр, происхождение веток и соответствие рабочих копий подмодулей коммиту Nmsdk. Вторая запускает тесты контроля выполнения и численной сверки. Третья возвращает ошибку, пока этап 15 не принят. Для проверки конкретного слияния используйте `--repo ПУТЬ --merge ИТОГ ПРЕЖНЯЯ_ЦЕЛЬ ИСТОЧНИК` с полными идентификаторами коммитов.

Для каждой проверки используйте одно из состояний `planned`, `running`, `review`, `passed`, `failed`, `skipped`, `missing`, `blocked`. Для ошибки, пропуска, отсутствия данных или блокировки нужно указать причину в поле `reason`. В состояниях review, passed и failed укажите в `evidence` путь к файлу JSON в поле `file` относительно этой папки, коммит проверяемой версии в `revision` и `sha256` файла после преобразования CRLF в LF. Проверяются состояние, список покрытых проверок, коммит, путь к отчёту и его контрольная сумма. Отчёт должен называть версию, среду, способ проверки, ожидание, результат и ограничения.

Только после всех успешных обязательных проверок и приёмки зависимостей добавьте этапу `"accepted": true`. Изменившийся отчёт требует сверки. При изменении модели, кода проверяющей программы или условий эксперимента сохраните прежний протокол, снимите приёмку затронутых этапов и повторите их проверки.

### Проверка исходной сборки

[Инструкция сборки](../Build-Windows.md) описывает подготовку Windows и Linux. Для изолированной проверки можно выгрузить из Git выбранные файлы согласованной исходной версии. В экспорт включены только необходимые для этой проверки исходники, ресурсы и данные. Это внутренний архив. Он не предназначен для распространения. В сборке из архива без Git встроенная строка версии может иметь значение `unknown`. Сохраняйте контрольную сумму архива и его `Docs/ResearchPortal/baseline.json`.

```sh
python -B Scripts/ResearchPortal/export_baseline.py ../baseline.tar.gz
python -B Scripts/ResearchPortal/smoke.py --runtime ../build/runtime/Release --out ../fig5-check
```

Обёртка `Scripts/ResearchPortal/build_linux.py` выполняет сборку обеих программ и численную проверку в новом каталоге Linux. Она принимает `--source` с путём чистого репозитория либо `--archive` с путём внутреннего архива и `--archive-sha256` с его контрольной суммой. Задайте `--qt 5` или `--qt 6`, число параллельных задач через `--jobs` и новый каталог через `--out`. При отсутствии Ninja используется Make.

Для второй команды укажите каталог со штатными исполняемыми файлами и новый каталог отчёта. Нужны доступные библиотеки Qt и модуль платформы offscreen. Сценарий запускает консоль и Проектировщик на разных копиях проекта Fig5. Он проверяет все 3 200 тактов входного воздействия и выходов двух моделей, а также неизменность исходного проекта. Номера тактов, стимул и признаки разряда должны совпадать точно. Для текстового представления времени и непрерывных сигналов применяется абсолютный допуск 10⁻¹² в единицах записи, чтобы учесть округление при выводе. Логи и результат сохраняются в каталоге отчёта. Визуальная приёмка и интерактивный эксперимент с изменением стимуляции выполняются отдельно.

---

## EN

The [progress summary](Progress.md) links to the evidence for completed checks and lists outstanding work by stage.

[Fixes and experimental outcomes](ResultChanges.md) records the effects and limits of each comparison for a separate study, including [634 differences in saved values](SavedDifferences.csv) between Windows and Linux.

The [ledger](plan.json) tracks 17 stages, their prerequisites, acceptance criteria and checks. The [baseline](baseline.json) records the original Git commits. Use a task branch from the common feature branch in every affected repository. Merge with `--no-ff` in submodules first, then update the root pointers. Promote the accepted feature to develop2, verify it, then merge develop2 into master and verify again.

After each verified integration merge, run `python -B Scripts/ResearchPortal/progress.py --quiet --sources` and `python -B Scripts/ResearchPortal/sync_feature.py --push`. The latter checks the branch `feature/neuromodeler-research-portal` against `origin`, pushes the pinned submodules first and verifies their remote tips before pushing Nmsdk. Resolve any divergence before retrying. Omit `--push` for a read-only comparison. Exit code 2 indicates pending updates.

Run the commands above from the SDK root with Python 3.10 or later. A valid ledger may still contain unfinished work. Use `--require 15` to enforce acceptance before integration. Completed, failed and reviewed checks need a relative evidence path and an LF-normalized SHA-256 digest. Skipped and unsuccessful checks cannot satisfy acceptance.

The [background Fig5 guide](Dispatcher.md) covers the dispatcher, console, portal and recovery tests. [From an article to a personal run](ArticleRoutes.md) describes the current Fig5 and Iris2022 links.

The [calculation guide](Manual.md) describes help in the portal, native dialogs, menus and console. See [help coverage](ManualCoverage.md) for the scope of the checks.

The [desktop guide](Desktop.md) explains how to distinguish processes from windows and verify the read-only local connection.

[Conflicting file revisions](Disk.md) shows how to keep independent edits when processes share a project or a channel file.

The [project copy guide](ProjectCopy.md) explains how to preserve live model and Watch edits in a separate Fig5 project.

The [live Designer exercise](Designer.md) covers a bidirectional parameter edit and conflict handling.

The [shared session check](Live.md) follows both edits in one real Qt editor through a dispatcher restart.

[Reopening and channel order](Reopen.md) tracks delayed commands across identical projects and a change of channel index.

The [save exercise](Saving.md) separates live edits, saved revisions and independent copies, including receipt recovery after a lost reply.

The [fixed Fig5 exercise](FixedInput.md) checks the active input limits and the first unexpected stimulus sample.

The [Designer snapshot exercise](Background.md) sends an unsaved Fig5 revision to the background queue and checks the actual signals after a later edit.

The [shared queue exercise](NativeQueue.md) covers submission, resume and cancellation from the Designer and browser.

The [opening exercise](Opening.md) distinguishes three Designer instances with the same project name, checks reconnection and verifies which copy produced a trace.

The [recovery exercise](Recovery.md) covers a lost reply when opening a copy, saving a project or preparing a calculation.

The [two-console exercise](LabSession.md) tracks a hidden laboratory and a separate queue worker across a dispatcher restart and compares both traces by column name.

The [laboratory control exercise](LabControl.md) follows one worker across both interfaces and checks command receipts, an interrupted trace and the independent queue.

[Exit and recovery](LabExit.md) covers a hidden laboratory, recovery after a failed write and a fresh reading of the stopped trace.

[Structural Training drafts](TrainingSave.md) covers external file edits and reopening the same project while a training editor is hidden.

[Stage 06 acceptance](Integration.md) compares execution in Designer with an independent run from the same unsaved input.

[Commands and samples](TickJournal.md) explains how Fig5 applies changes at tick boundaries and why the output alone cannot establish that every command ran.

[Scheduled writes in the console](WorkerSchedule.md) compares planned and confirmed changes in a background run.

[One worker, two clients](ScheduleDelivery.md) shows how to schedule four writes in Designer and the browser and verify their application.

[Amplitude changes in an open model](DesignerSchedule.md) compares the four execution options and checks cancellation before the first tick.

[Replaying an archive](WorkerReplay.md) explains how to verify the primary receipt, run the console again and locate the first difference.

[Replay in Designer](DesignerReplay.md) covers switching clients and comparing the actual order of recorded changes.

[Replaying a background run](QueueReplay.md) distinguishes comparison with the primary from comparison with the published archive.

[Two pulses in Fig5](Fig5Pilot.md) connects archive and laboratory measurements with five interactive experiments.

[The research course](Course.md) offers nine independent topics and tracks answers separately from practical actions.

[Practice evidence](Practice.md) explains separate checks for the browser, desktop, console and remote services.

[Component selection](Components.md) covers the standalone installer, editable Lite and Full presets, and the example inventory. [Individual selections and project checks](ComponentTrials.md) include a review of initialization warnings. [Saving and reopening](ProjectReopening.md) compares the exported graphs. [Example plots](ExamplePlots.md) compares the actual Watch samples before and after reopening. [The approved example inventory](ExampleSet.md) covers all 340 projects across six media. [Web sections](WebParts.md) covers all seven combinations of course, publications and control. [Component media trials](Modular.md) document the actual downloads and retained selections.

[Qt deployment tests](QtDeployment.md) verify the module loaded by each desktop platform.

[Lesson 10 in an installed Developer](InstalledPractice.md) covers predictions, calculations, modified code and saved results. [Windows Developer checks](WindowsDeveloper.md) test the compiler and libraries before extraction.

[Rebuilding Developer on Linux](DeveloperRelink.md) compares a change in amplitude with a one-tick shift.

[C++ lesson with a separate Linux tool set](DeveloperTools.md) covers two component variants, project exchange and repeated calculations.

[Build verification for 0.0.0.21](CoherentBuild.md) relates the source snapshot, programs, three editions and results for seven sample projects.

[Starting without installation media](InstalledLauncher.md) covers the installed Windows and Linux launcher, Fig5 and data preservation.

[One build for three Ubuntu releases](LinuxStartup.md) covers installation, Designer, Fig5 and the limits of testing on minimal systems.

[Edition transitions](EditionTransfer.md) covers separate desktop installations, Full updates, rollback and browser history. The [1.2.4.2 transfer](ActualTransfer.md) checks two archived projects. A [Windows Full update trial](RegisteredUpgrade.md) compares signals for two projects copied from a registered 1.2.2.0 installation.

[Installer test selection](InstallationChecks.md) separates quick checks, integration and release acceptance.

[Installation and recovery](Delivery.md) links the [trial evidence](DeliveryEvidence.json) to package versions and describes the clean-system limitations.

[Fig5 measurements](RecorderCost.md) compare timings, peak memory and Watch curves with and without Recorder output.

[Direct network trials](NetworkTrials.md) cover service restart, reconnection and independent local results.

The [C++ exercise](Developer.md) traces a pulse source from a prediction to registration, debugging and a remote run.

The [internal review](LessonReview.md) documents the archive checks, course corrections and comparisons across implementations.

The [independent review procedure](IndependentReview.md) separates scientific review, teaching review and observation of researchers.

The [transfer study protocol](Transfer.md) separates prediction, a new experiment and interpretation. The observer hands the participant just one task sheet.

[Clean Windows help builds](GuideWindows.md) verify both desktop languages and Fig5 startup.

[Publication exercises](Science.md) cover 12 works, the N02Size measurements and a separate cable model example. See the [exercise and portal review](ScienceReview.md) for the evidence and its limits.

With Publications installed, topics 04 and 05 link to studies 28.01, 30.01 and [30.05](IrisPairs.md). Use the link below a study to revisit the course. A same-tab visit preserves the draft and reflection. Reloading clears the reflection. A study decision grants no course credit.

[Sequential training in Iris2022](IrisSources.md) compares published totals with individual responses and structural changes. The [exercise](IrisPractice.md) covers the alternative control, native pauses and an independent browser launch. [Verification](IrisVerification.md) covers the underlying signals, responses and a new pair of runs. See also [request recovery](IrisStorage.md), [the second pilot](IrisPilot.md) and [three further runs](IrisReplications.md). [Task 30.05](IrisPairs.md) compares input timing and individual decisions for fixed structures.

[Compute environment](ComputeEnvironment.md) covers the live registry, the negative fixture and two independent Fig5 variants. [Server selection](ServerSelection.md) describes the configuration and the cross-host checks. The [shared Fig5 project](SharedProject.md) covers independent queues, comparison and repeat runs. [Connection recovery](ConnectionRecovery.md) covers lost replies and switching workstations. [Queue verification](NetworkValidation.md) includes the Firefox failure and its controlled reproduction.

The [in-app exercise](ApplicationRun.md) covers two simultaneous Designer processes, pause and resume across interfaces, partial cancellation and exit before the first step.

The [native step exercise](DesignerSteps.md) checks model time, component execution and the first sample after a pause in the open Qt Designer.

The internal baseline source export excludes Git history. Record its digest and original commits with each build. The smoke check runs the console and offscreen Designer on separate copies of Fig5 and compares all seven signals against the reference. It does not assess interactive controls or visible layout.
