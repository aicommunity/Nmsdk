# Доступность справки / Help coverage

## RU

Проверка 11.01 относится к [реестру этапа 02](Inventory.md) и дополнениям, сделанным при разработке портала по редакцию `cd331b805d` включительно. Сначала определяем, откуда исследователь может открыть описание. Затем проверяем адрес и содержимое. Для выборки команд дополнительно проверяем действие в программе. [Руководство](Manual.md) содержит последовательности действий, ограничения и протоколы отдельных серий.

| Начало работы | Что проверено | Как повторить проверку |
| --- | --- | --- |
| Содержание руководства и поиск в портале | Из оглавления каждого языка достижимы 36 страниц с 292 именованными адресами и 10 иллюстрациями. В портале доступны 395 заголовков русской редакции. | `check_manual.py`, `guide_bundle.py`, [чтение в браузере](OtherToolsEvidence.json) |
| Параметры запуска | Проверены 45 различных написаний, включая регистр, и 67 назначений с учётом программы. Для одинаковых ключей назначение зависит от запускаемого файла. | [Запуск и справка служб](StartupEvidence.json), `test_gui_start.py`, `test_service_start.py` |
| Меню Проектировщика, Нейронных экспериментов и Структурного обучения | 367 мест объявления дают 408 записей по окнам. Помощь сопоставлена с 159, 114 и 103 командами соответственно. Ещё 15 команд без размещения, 13 скрытых и 4 отключённых сохранены в реестре. | [Сопоставление команд](CommandHelpEvidence.json), [проверка состояний формы](FormDeclarationEvidence.json) |
| Дополнительные окна | В восьми формах из 104 объявлений 62 имеют назначение, обработчик и место вызова, 2 отключены и 40 не размещены. Отдельно проверены 35 полей диалогов расчёта и 243 привязки инспектора и инструментов. | [Диалоги расчёта](ManualEvidence.json), [инспектор](ToolsHelpEvidence.json), [связи и описание класса](OtherToolsEvidence.json) |
| Тип компонента и его свойство | 325 из 327 регистраций, две исключены из открытой части. Для 9 680 привязок видны 668 описаний конкретного типа, 6 087 общих для семейства и 2 925 унаследованных. Тексты словаря русские при обоих языках окна. | [Пять свойств в штатном окне](ComponentHelpEvidence.json), [сверка всего словаря в браузере](ComponentWebEvidence.json) |
| Карточка проекта и окно описания | 340 вариантов двух каталогов ведут к 338 проектам. Среди 849 нерезервных строк исходного реестра 236 совпадают с ними. Читатель Qt проверил все 951 различных описаний на пяти машинах. | [Чтение Markdown](ProjectTextsEvidence.json), `test_inventory_reach.py` |

При проверке меню F1 должна открыть нужную тему и оставить выбор команды за исследователем. Протоколы по [Проектировщику](DesignActionsEvidence.json), [схеме](DiagramHelpEvidence.json), [окнам](WindowHelpEvidence.json), [нейронным экспериментам](LabHelpEvidence.json), [обучению](TrainingHelpEvidence.json) и [общим элементам](SharedHelpEvidence.json) показывают, где это проверено в самой программе. Динамические действия и дополнительные поля подсчитаны отдельно. Общие элементы встречаются в нескольких окнах, поэтому складывать строки таблицы нельзя.

### Воспроизведение и ограничения

Из корня исходников выполните следующие команды. В последней строке укажите каталог собственной сборки с включёнными проверками. Для браузерных сценариев требуются установленные Chromium и Firefox для Playwright. Подготовка и команды по отдельным разделам приведены в [руководстве](Manual.md).

```text
python -B Scripts/StructuralTraining/check_manual.py
python -B Scripts/ResearchPortal/guide_bundle.py
python -B Scripts/ResearchPortal/test_inventory_reach.py
python -B Scripts/ResearchPortal/test_additional_forms.py
ctest --test-dir build -C Release --no-tests=error -R "^ResearchPortal[.](Guide[.]|Components[.]|Ledger$|Verifiers$)" --output-on-failure
```

Запись о полноте означает, что для доступных позиций установлены пути к описаниям. Проверка адресов использует реестры, исходники и файлы справки. Испытания окон проводились в Qt без физического экрана. Открытие каждого проекта, исполнение каждой команды и проверка всех значений свойств в расчёте в этот результат не входят. Для чтения Markdown использован QTextBrowser. Отображение в WebEngine и работа исследователя за компьютером требуют отдельной проверки.

В резерве остаются 92 строки реестра проектов. В строке 310 отсутствуют два файла модели, что отмечено в самом описании. У 37 вариантов нет привязки к теме, у пяти тем нет привязки к публикации. Подтверждение научного вывода, проверка повтора и сверка первоисточника относятся к 11.02 и 11.03. Чтение справки не даёт отметок курса.

## EN

Check 11.01 traces the eligible [stage 02 inventory](Inventory.md) and later additions through revision `cd331b805d` to [the guide](Manual.md). Each native language has 36 reachable pages, 292 named anchors and ten illustrations. The portal indexes 395 Russian headings. The [startup check](StartupEvidence.json) maps 45 distinct spellings to 67 program-specific destinations.

The [command matrix](CommandHelpEvidence.json) accounts for 408 window-specific rows at 367 source sites. It links 376 commands and records 32 unplaced, hidden or disabled actions. Eight additional forms have 62 mapped actions, two disabled and 40 unplaced. The [component reference](ComponentWebEvidence.json) covers 325 registrations and 9,680 property bindings. Two registrations and 92 project records remain outside the public scope. The Russian dictionary is shared by both native languages.

The [Markdown reader](ProjectTextsEvidence.json) checked 951 distinct texts across five hosts. Row 310 lacks two model files. The checks above combine static inventories with sampled live Qt actions and browser navigation. They do not establish that every project runs, that every definition is scientifically valid or that WebEngine and human users have been tested. Source review and reproduction limits belong to 11.02 and 11.03. Reading help earns no course credit.
