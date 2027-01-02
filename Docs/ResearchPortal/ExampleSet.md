# Состав штатных примеров NeuroModeler

## RU

В [этапе 14](Progress.md) согласованы 340 проектов. В отдельном автономном комплекте они входят в установку автоматически. В Lite и Full их устанавливает флажок «Примеры проектов». Исследователь может изменить выбор в готовом наборе. Пример разработки на C++ относится к Developer и в число 340 не входит.

### Как считали проекты

Единица учёта — путь к входному файлу проекта относительно каталога программы. Регистр букв сохраняется. [Сопоставление каталогов](Components.md) даёт 68 проектов нейронной лаборатории, 270 различных путей структурного обучения и две модели глазной мышцы. Повторные ссылки из каталога на один файл учитываются один раз.

| Вид установки | В архиве примеров | В общем архиве исходных данных | Всего при выборе примеров |
| --- | ---: | ---: | ---: |
| Только NeuroModeler | 340 | 0 | 340 |
| Lite | 338 | 2 | 340 |
| Full | 338 | 2 | 340 |

Общий архив содержит 11 файлов для Fig5 и Iris2022. Он также нужен вычислительному серверу и диспетчеру. При их выборе без флажка примеров пользователь получает эти два проекта.

### Проверка носителей

[Протокол](ExampleSetEvidence.json) связывает проверки с контрольными суммами [двух автономных](StandaloneEvidence.json) и [четырёх компонентных комплектов](ModularEvidence.json). Повторная сборка автономных комплектов без дополнительного флага дала прежние архивы с точностью до байта. В прежнем отчёте поле `partial` отражает сравнение со старым перечнем 1.2.4.2. Этот отчёт сохранён в исходном виде.

Проверены регистр и состав путей, размеры и SHA-256 всех 1 974 файлов, включая параметры, описания и данные. Их общий объём на каждой платформе равен 45 738 889 байтам. Для Lite сопоставлены обе описи с локальными архивами загрузки. Эти два архива данных одинаковы для обеих платформ. Внешняя загрузка требует отдельного испытания. В [проверке загрузки](ComponentTrials.md) для каждого проекта сопоставлены сообщения консоли и журналы начальной настройки. Расчёт и сохранение проверяются отдельно.

[Сборщик](../../Packaging/standalone.py) прерывает подготовку при изменении согласованных путей. [Автопроверки](../../Packaging/test_example_set.py) также выявляют подмену содержимого и ошибочное назначение компонента. Для повторной проверки из корня репозитория укажите каталоги с Lite.zip и Full.zip, два файла Standalone.zip и каталог с общими архивами данных.

~~~powershell
python -B Packaging/check_examples.py --windows $Win --linux $Linux --windows-standalone $WinZip --linux-standalone $LinuxZip --catalog $Catalog
python -B Packaging/test_example_set.py
~~~

### Исторические проекты MC0-RCN

По решению владельца все 39 проектов остаются в [исходном каталоге Bin](../../Bin/Configs/SpikeSamples/MC0-RCN). В приёмку дистрибутивов они не входят. При проверке путей учитывались также внутренние архивы исходных материалов Developer.

На Windows и Linux консоль проверила по 39 копий командой `--check-config`. В каждой копии было пять штатных файлов. Переводы строк текстовых конфигураций приведены к LF. В одной копии отключён сохранённый флаг автозапуска старой формы сервера. На обеих платформах все 39 проверок завершились кодом 1. Перечни отсутствующих классов верхнего уровня и числа диагностических сообщений совпали для каждой пары. Расчёты не запускали.

В отдельной диагностической сборке Windows с регистрацией библиотеки управления движением проверка MultiComparation аварийно завершилась. В этой пробе интерфейс был исключён из копии. Распространяемая конфигурация библиотеки не менялась. Исправление старых проектов и перенос их связей не входят в текущую задачу.

## EN

The approved desktop collection contains 340 distinct project paths on Windows and Linux. Standalone includes them automatically. Selecting examples in Lite or Full combines 338 projects with two shared profiles, Fig5 and Iris2022. The optional C++ exercise belongs to Developer. All 39 historical MC0-RCN projects remain in the repository only. Both public console builds rejected all 39 diagnostic copies without running calculations. An experimental Windows build with motion control enabled aborted on MultiComparation and was kept separate.

The [offline checks](../../Packaging/check_examples.py) matched all 1,974 files across six media, using the common local payloads for Lite. Default standalone rebuilds produced the exact previously tested archives. The [evidence](ExampleSetEvidence.json) covers the inventory. External delivery, numerical correctness and reopening are separate checks. No distribution is approved for release.
