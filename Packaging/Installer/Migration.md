# Переход с Actual Installer 1.2.4.2 в Windows

## RU

Для зарегистрированной версии 1.2.2.0 [отдельно проверен перенос двух штатных проектов](../../Docs/ResearchPortal/RegisteredUpgrade.md). Номер версии в заголовке этого руководства относится к архиву 1.2.4.2.

### До перехода

Установите новый выпуск в отдельный каталог. Мастер поддерживает обновление установки с собственным журналом версий. Старая установка Actual Installer к таким установкам не относится. Автоматического преобразования её проектов и удаления старой программы нет.

1. Завершите расчёты и остановите фоновые процессы. Просмотрите все открытые проекты, включая скрытые окна. Явно сохраните правки параметров, схем, связей, заметок и материалов обучения. Для сомнительного состояния создайте отдельную копию через «Сохранить как» и проверьте её. Копирование каталога не сохраняет изменения, оставшиеся в памяти.
2. Запишите версию программы, активные каналы, используемые библиотеки, местоположение проектов и результатов. Проверьте проектный каталог, папку данных программы и собственные каталоги вне установленного дерева. Образцы в старой папке Configs также могут содержать ваши правки. Сравнение с чистым комплектом по именам файлов недостаточно.
3. После закрытия окон и освобождения файлов сделайте отдельную резервную копию старого дерева, всех внешних зависимостей и архивов. Сохраните общую структуру родительских папок и контрольные суммы файлов. Проверьте чтение копии и совпадение сумм с оригиналом. Для общей папки параметров отметьте все использующие её проекты. Разберите абсолютные пути, ссылки, сетевые пути и каталоги вне копируемой области до дальнейших действий. Для файлов по ссылкам требуется отдельное решение владельца.
4. Не меняйте старый каталог, его ярлыки и регистрацию до проверки результата. Не подмешивайте в новую установку прежние исполняемые файлы, динамические библиотеки, сценарии запуска, профили с автозапуском и программы удаления. Храните отдельно сведения о происхождении и лицензиях внешних компонентов.

### Перенос и проверка

1. Установите проверенный комплект Full по [инструкции мастера](README.md) в ещё не существующий каталог. Выберите отдельную личную папку данных вне старого дерева, новой установки и резервной копии. Учитывайте место для всех трёх копий, установленных версий и их рабочих файлов. Сообщение о занятом каталоге означает отказ от записи. Не освобождайте его удалением содержимого.
2. Создайте рабочую копию проекта с новым именем. Сохраните её настройки, описание, интерфейс, файлы моделей, параметров и состояния каждого канала, наборы входов и другие используемые документы. Отделите прежние результаты, истории, журналы и архивные записи от путей записи нового расчёта. В частности, файл с прежним именем в папке StatisticLog может быть перезаписан. Проверьте также параметры автосохранения и пути вывода компонентов.
3. Проверьте все ссылки из копии. Для имени файла без каталога загрузчик моделей и параметров использует папку проекта. В тестовой версии 0.0.0.3 ссылка `../Shared/Parameters_00.xml` через `--launch console` не открывалась, хотя файл был на месте. В исправленной версии ссылка с каталогом проверяется относительно `project.ini` и рабочей папки при открытии. Второй вариант сохранён для прежних проектов. Если существуют два разных файла, открытие прерывается даже при совпадении их содержимого. Проверьте происхождение обоих файлов. Для переноса между системами разделяйте каталоги символом `/` и точно соблюдайте регистр имён. До запуска убедитесь, что даже при ошибке адреса программа не обратится к оригиналу. При необходимости на **другой рабочей копии** поместите проверенный файл рядом с project.ini под новым свободным именем, исправьте только соответствующую ссылку и повторите проверку. После такого переноса файл становится самостоятельным. Прежняя связь нескольких проектов с общей версией теряется. Когда она необходима, согласуйте общий каталог и проверьте каждую связь отдельно.
   Во время работы с открытым проектом выбранный путь сохраняется. Смена рабочей папки процесса не переключает файл параметров. Если файл исчезнет или обнаружится второй подходящий файл, сохранение будет отклонено. Не рассчитывайте на запоминание прежнего выбора после закрытия. Проверка `--check-config` открывает временную копию с отключённым автосохранением. При недоступной временной папке исправьте условия запуска и повторите проверку. Для серверных заданий продолжают действовать требования к составу передаваемого проекта.

4. В PowerShell укажите абсолютные пути к проверенному носителю, новой установке, данным и рабочей копии. В примере `$Pin` — заранее полученная независимо и проверенная SHA-256 файла layout.json. Сначала выполните проверку без расчёта.

```powershell
$Setup = Join-Path $Medium 'NeuroModelerSetup.exe'
$Launch = @('--launch','--root',$App,'--data',$Data,'--target','win-x64-qt5','--approved',$Pin)
& $Setup @Launch console '--' --check-config $ProjectIni
if ($LASTEXITCODE -ne 0) { throw 'Проверьте журнал и зависимости копии' }
```

5. Сверьте число каналов и компонентов, входные данные, локальные изменения, схему и важные свойства. При отсутствии класса остановитесь и выясните, какой выпуск его предоставляет. Успешное чтение конфигурации не устанавливает совпадение расчётов. Для неизменённого примера Fig5 в новой копии с пустой папкой вывода выполните короткий расчёт. Эта длительность относится только к Fig5.

```powershell
& $Setup @Launch console '--' -c $Fig5Ini -s -t 0.4 -x
if ($LASTEXITCODE -ne 0) { throw 'Расчёт копии Fig5 не завершён' }
```

Сопоставьте времена и значения PGenerator, CSNM и IaF на всех 3200 тактах с контрольной записью для этого примера. Для изменённой модели нужны собственные ожидаемые значения. Для профиля Iris2022 отдельно проверьте исходные входные данные. Открытие этого проекта не означает повторения серии обучения.

### Повтор и возврат

Если источник изменился во время переноса, прекратите работу и зафиксируйте новую согласованную редакцию. При повторном переносе сравните набор путей и контрольные суммы. Идентичную копию можно оставить без повторной записи. Любое отличие нужно разбирать отдельно, включая правки только на принимающей стороне. Используйте новое имя и не объединяйте каталоги вслепую.

При неудаче сохраните диагностику и новые результаты, закройте новую программу и проверьте неизменность старых данных. Для возврата к 1.2.4.2 используйте сохранённую прежнюю установку с проверенной отдельной копией прежнего проекта. Изменённые новым выпуском файлы могут иметь другой формат. Команда rollback относится только к предыдущей редакции внутри нового мастера. Для удаления новой установки предварительно проверьте сохранность личных данных и просмотрите план remove из инструкции мастера. Отдельная папка данных остаётся у владельца. Старую установку удаляют отдельным решением после проверки резервных копий. Её деинсталлятор может затронуть файлы внутри старого дерева.

### Повторение испытания на двух архивных примерах

[Проверка форматов 1.0, 2.0 и 2.1](HistoryValidation.md) отдельно проверяет чтение моделей, каналов и настроек временного каталога.

Эта проверка предназначена для сборочной машины. Она не читает пользовательские проекты. Переменная `$Legacy` задаёт путь к проверенному файлу `NeuroModelerQt-1.2.4.2.exe`. Проверяется точная копия с SHA-256 `f2c16819103670b086953cdb2a7efee8d033ff13013cab326eaf4c70335cfcde`. Из неё как из архива читаются пять файлов Fig5 и шесть файлов Iris2022. Старые программы не запускаются. Подготовьте независимо подтверждённые суммы нового испытательного архива Full и индекса, а также новый каталог результата за пределами исходного дерева.

```powershell
& $Python -B -X utf8 Packaging/accept_actual.py --legacy $Legacy --full $Full `
    --full-sha256 $FullSha --approved $Pin --out $Trial
```

По умолчанию требуются чтение существующего общего файла из соседней папки проекта и подтверждение 16 активных тактов с уровнем 0,5. Для воспроизведения зарегистрированного отказа 0.0.0.3 используется отдельный параметр `--replay-03`. В этом режиме воспроизводится ошибка чтения, а сигнал с уровнем 0,5 проверяется на второй копии после явного переноса параметров. Успешный повтор ошибки не подтверждает её исправление.

## EN

A [separate Windows trial](../../Docs/ResearchPortal/RegisteredUpgrade.md) covers two examples from a registered 1.2.2.0 installation. This guide uses the 1.2.4.2 archive.

### Moving from Actual Installer 1.2.4.2 on Windows

Install the new release side by side. The new setup can update an installation that has its own version history. It cannot convert the previous Actual Installer installation, migrate projects automatically or uninstall the previous release.

1. Finish calculations and stop background jobs. Check open projects, including hidden windows. Explicitly save parameters, diagrams, connections, notes and training data. If needed, use Save As and check the new copy. Changes still in memory are absent from a directory backup.
2. Record the version, active channels, libraries and locations of projects and results. Look for changes to bundled examples in Configs and for working directories outside the installation. Matching filenames do not establish that the contents match.
3. Close the applications and make a separate backup of the old tree, external inputs and archives. Preserve the common parent layout. Record and compare file hashes and check that the backup can be read. Identify all users of shared parameters. Review absolute paths, links, network paths and references outside the copied tree with the owner before proceeding.
4. Leave the old installation, shortcuts and registration intact. Keep old executables, DLLs, startup scripts, profiles with automatic startup and uninstallers out of the new program directory. Record the origin and license of any required external component.
5. Follow the [setup instructions](README.md) to install a reviewed Full package in a new directory. Choose a separate private data directory outside both installations and the backup. Allow space for the backup, working copies and installed versions. An occupied destination should stop the installation. Never empty it to make setup continue.
6. Make a separate working copy with a new name. Include the description, interface, models, parameters, state files for each channel, datasets and supporting documents. Preserve old results and logs separately from active output paths. Recordings in StatisticLog may be overwritten. Check automatic saving and all component output locations.
7. Review each reference before opening the copy. A bare model or parameter filename resolves inside the project directory. In trial 0.0.0.3, `../Shared/Parameters_00.xml` failed through `--launch console` even though the file existed. The updated loader checks paths with a directory against the project and the original working directory. A distinct file at both locations is ambiguous, even with identical contents. Review both sources. Use forward slashes and exact case across platforms. The selected location is retained for the open session. Missing or competing files block a save. Every new opening re-evaluates the paths. `--check-config` requires temporary space and disables autosaving in its private copy. Server jobs keep their own input restrictions. Check that the copy cannot write back to the original. On **another working copy**, you can put a verified parameter file next to project.ini under a new unused name, adjust that one reference and check again. A local copy loses its previous sharing relationship. When sharing is required, review the common folder and each reference separately.
8. For the PowerShell commands above, set `$Medium`, `$App`, `$Data` and `$ProjectIni` to absolute paths for the reviewed medium, new installation, data folder and copied project. Set `$Pin` to the independently approved SHA-256 of layout.json. Start with `--check-config`. Check the reported counts, actual inputs, diagram and local changes. If a class is missing, identify the required edition and stop. A successful configuration check alone does not establish numerical agreement.
9. Use the second command only for a fresh unchanged Fig5 copy, with `$Fig5Ini` pointing to its project.ini and an empty output directory. Compare times and values for PGenerator, CSNM and IaF at all 3200 ticks against the reference. For modified projects choose expectations that reflect those changes. For Iris2022 verify the dataset separately. Loading the configuration does not reproduce the training series.

### Retry, rollback and removal

Stop if the source changes while being copied. Establish a new consistent revision. A second transfer can reuse a byte-identical copy after comparing paths and digests. Review any differences, including changes made only in the destination. Use a new directory and avoid automatic merges.

If the transition fails, save diagnostics and new results, close the new application and verify that the original files remain intact. To return to 1.2.4.2, use the retained earlier installation and a verified copy in the earlier format. Files saved in the newer version may be incompatible. The setup rollback command only selects an earlier slot of the new installation. Check your backup and review the removal plan before removing the new application. Keep personal data in the separate directory. Removing the earlier application requires a separate decision and a verified backup, since its own uninstaller may affect files in the original installation tree.

Use the [historical format checks](HistoryValidation.md) to verify model references, channel handling and temporary storage separately. The optional Windows trial above reads only 11 sample files from a pinned installer as data. It requires the shared parameters to load and produce the expected signal. Use `--replay-03` only to reproduce the known 0.0.0.3 failure and verify the explicitly relocated copy. This does not certify migration of an existing installation.
