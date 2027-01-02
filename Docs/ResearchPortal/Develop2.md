# Интеграция исследовательского портала в develop2

## RU

Работа завершена на develop2 в [согласованном объёме](TechnicalAcceptance.md). [Протокол](Develop2Merge.json) содержит вершины веток перед слияниями, результаты слияний, список проверок и сведения о повторно сверенной серии Iris2022.

### Порядок слияний

| Репозиторий | Коммит слияния в develop2 |
|---|---|
| Bin | `02e21dfb6d` |
| Libraries/Nmsdk-PulseLib | `1142f53b80` |
| Rdk | `27af6a6b60` |
| Nmsdk | `9407cec641` |

Каждое слияние выполнено с `--no-ff`. Сначала опубликованы три подмодуля, затем Nmsdk. Сразу после публикации `integration_check.py develop2 --verify` подтвердил на origin обе родительские версии каждого коммита, неизменность содержимого подмодулей и точное соответствие семи ссылок. Разница Nmsdk с рабочей веткой `0998523627` состоит только из трёх новых ссылок. Отдельное последующее слияние добавляет этот отчёт и состояние реестра. Повторно сверять исходный протокол следует по указанным коммитам, поскольку вершины веток после оформления отчёта меняются.

### Проверки интеграции

В чистой рабочей копии develop2 с закреплёнными подмодулями проверены реестр и отчёты. В папке Scripts/ResearchPortal прошла 71 проверка материалов курса, научных данных, двух пилотов и интеграции. В Packaging прошли 52 проверки сетевых протоколов, структуры поставки, Developer, модульной и автономной установки.

Для повторной сборки Windows Release использовано существующее дерево CMake с исходниками рабочей ветки. Совпадение исходных файлов с интегрированной версией проверено по деревьям Git, включая подмодули. Собраны цели NeuroModeler, NeuroModelerConsole, NeuroModelerPortal, NeuroModelerDispatcher и NeuroModelerCompute. Все 15 выбранных тестов CTest прошли. Для Fig5 проверены сигналы, журнал, расписание, штатный проект и повтор. Для Iris2022 проверены протокол, HTTP, взаимодействие с диспетчером и чтение результатов. Дополнительно кодом develop2 повторно сверена полная сохранённая серия Windows 0.0.0.24, включая 2 100 ответов и 140 значений структуры. Новое полное обучение не запускали.

По [сокращённому порядку](InstallationChecks.md) для неизменившихся компонентов сохранены результаты [обеих платформ](CoherentBuild.md) и [сетевых расчётов](NetworkTrials.md). Новую сборку Linux и установку архивов после слияния не проводили. Описи 0.0.0.25 относятся к исходному архиву поставки. Они не подтверждают выпуск из коммита слияния. Независимая приёмка, чистые системы, публикация и слияние в master в эту работу не входят.

## EN

The three submodules were merged first, followed by Nmsdk. All merges used two parents. The remote audit verified every pin and found no source changes beyond the updated gitlinks. The [record](Develop2Merge.json) identifies the implementation merges before the final documentation update. The 71 content and ledger tests, 52 packaging and network tests and 15 selected CTest cases passed. The Windows incremental build used source-equivalent trees. The complete Iris2022 session was rechecked from retained data. No fresh full training, Linux rebuild, installation, independent review, clean-system trial, release or master merge is claimed.
