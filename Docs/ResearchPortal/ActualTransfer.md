# Перенос примеров Actual Installer 1.2.4.2 → Full 0.0.0.18 / Transferring example projects

[English](#en) · [Команды / Commands](#commands) · [Сводка / Summary](ActualTransfer.json)

## RU

### Результат на Windows

На Windows x64 в отдельной установке NeuroModeler 0.0.0.18 с Qt 5.15.2 удалось открыть оба старых проекта, воспроизвести сигналы Fig5 и сохранить изменения в копии проекта при смене состава программы и удалении. **Проверен файловый перенос двух примеров.** Регистрацию установленной версии 1.2.4.2 и рабочие каталоги пользователей испытание не затрагивало.

[Сценарий](../../Packaging/accept_actual_parts.py) использует [проверку старого носителя](../../Packaging/accept_actual.py). На машине подготовки файл Actual Installer 6.5 читали как архив без запуска. Проверили 55 342 718 байт, SHA-256, версию, разрядность и опись из 2 765 файлов. Извлекли только пять файлов Fig5 и шесть файлов Iris2022. Контрольная сумма `review.samples` относится к канонической описи относительных путей и SHA-256 исходных байтов. Изменять окончания строк нельзя.

### Что проверили

* После добавления учебной копии с амплитудой 0,5, примечанием, архивом и старым результатом в исходном дереве стало 19 файлов. Первое копирование создало резервную копию, второе подтвердило её тождественность. При изменении источника либо назначения сценарий отказался перезаписывать файлы. Установка в занятый каталог завершилась ожидаемым отказом `changed` с кодом 65.
* В новой установке `--check-config` принял оба исходных проекта. Для Fig5 [проверка сигналов](../../Scripts/ResearchPortal/smoke.py) сопоставила с опорными данными из `Fig5.dat` по 3 200 тактов CSNM, IaF и PGenerator за 0,4 с при 8 000 Гц. Для Iris2022 проверили только конфигурацию.
* При отсутствии `../Shared/Parameters_00.xml` консоль назвала недостающий файл и вернула код 1. С соседней папкой эта же ссылка сработала. В ещё одной копии параметры положили рядом с проектом и явно заменили ссылку на `Reviewed_00.xml`. Для обоих вариантов уровень генератора на каждом такте равен половине опорного, ненулевых тактов 16. Все три файла сигналов совпали побайтно между вариантами. Для изменённых сигналов нейронов это проверка эквивалентности двух способов размещения, без отдельного эталона физиологической точности. В [прежнем протоколе](DeliveryEvidence.json) версия 0.0.0.3 отвергала существующий соседний файл, а 0.0.0.5 уже читала его. Три суммы версии 0.0.0.18 совпали с `projectTransfer.resolved["0.0.0.5"].sharedTraces`.
* Для профиля `desktop` выбраны Проектировщик и примеры, консоль добавлена автоматически. Проверили состав и контрольные суммы при установке (2 409 файлов), добавлении Developer (2 499) и откате (2 409). Откат вернул исходный состав 0.0.0.18. После него повторно открыли проект с местным файлом параметров. Удаление обеих редакций убрало 4 908 файлов программы. Все 37 файлов в испытательном `Data/Profile/Configs`, исходные данные и резервная копия остались побайтно целы до очистки временного стенда.

### Границы и подготовительные пробы

В первой пробе команда проверки входов превысила предел длины Windows ещё до копирования. Проверку переноса разделили на сверку архива по SHA-256 и сверку извлечённых файлов. Во второй пробе после повторного открытия проекта проверка, рассчитанная на портал, отклонила штатный `NeuroModeler.ini`. Для настольного состава сценарий теперь сверяет оба профиля, включая `NeuroModelerConsole.ini`, побайтно по [правилам запуска](../../App/LauncherProfileLayout.h). Программы остались прежними. Только третья проба прошла целиком за 82,17 с, включая 23 вызова с двумя ожидаемыми отказами.

Перенос осуществлял испытательный сценарий. Автоматический поиск всех данных старой установки, обновление поверх неё, перенос реестра, работа графического интерфейса, совместимость в обратную сторону и установка на чистой системе здесь не проверялись. В реальной работе следует отдельно учесть файлы в папках проектов, лаборатории и структурного обучения в «Документах», а также пути, заданные вручную. До проверки зависимостей запускайте только копии без прежних журналов расчёта. Испытание не даёт разрешения на выпуск.

## EN

**Two projects from Actual Installer 1.2.4.2 opened in a separate Windows x64 Full 0.0.0.18 installation with Qt 5.15.2.** Fig5 reproduced the reference signals. The test preserved edits to a working copy across a change of components, rollback and removal.

The [trial](../../Packaging/accept_actual_parts.py) uses the [legacy reader](../../Packaging/accept_actual.py) on the preparation machine. It reads the Actual Installer 6.5 executable as an archive without running it. The reader checks the length of 55,342,718 bytes, SHA-256, version, architecture and inventory of 2,765 files. It extracts only five Fig5 files and six Iris2022 files. `review.samples` hashes a canonical inventory of relative paths and raw file hashes. Preserve line endings.

### Observations

* A synthetic project with amplitude 0.5, notes, archived files and a previous result brought the source tree to 19 files. Copying created a backup. Repeating the operation confirmed identical contents. The transfer helper refused a changed source or destination. Setup refused an occupied root with `changed` and exit code 65.
* Both original projects passed `--check-config`. For Fig5 the [signal check](../../Scripts/ResearchPortal/smoke.py) compared each of 3,200 ticks of CSNM, IaF and PGenerator with the reference from `Fig5.dat` over 0.4 s at 8,000 Hz. Iris2022 received a configuration check only.
* With `../Shared/Parameters_00.xml` missing, the console named the file and returned 1. The same link worked with the sibling directory present. Another copy used the same parameters beside the project, explicitly referenced as `Reviewed_00.xml`. Both variants reproduced half the reference generator level at each tick, including 16 nonzero ticks. All three recordings were byte-identical across the two locations. This establishes equivalence of the two layouts. No independent scientific reference was used for the modified neuronal outputs. The [earlier evidence](DeliveryEvidence.json) records rejection of an existing sibling file in 0.0.0.3 and successful resolution in 0.0.0.5. The three hashes in 0.0.0.18 match `projectTransfer.resolved["0.0.0.5"].sharedTraces`.
* The `desktop` preset selected Designer and examples, adding the console automatically. The trial checked file sets and hashes after installation (2,409 files), adding Developer (2,499) and rollback (2,409). Rollback restored the original selection within 0.0.0.18. The console reopened the copy with local parameters. Removal deleted 4,908 program files across both selections. All 37 test files under `Data/Profile/Configs`, the source and backup remained byte-identical through removal, before temporary workspace cleanup.

### Limits and preliminary attempts

The first input check exceeded the Windows command length limit before copying. The transfer check was split into archive SHA-256 verification and verification of extracted files. In the second attempt, after reopening the project, a portal-specific runtime check rejected the legitimate `NeuroModeler.ini`. The desktop check now compares both generated profiles, including `NeuroModelerConsole.ini`, byte for byte against the [launcher rules](../../App/LauncherProfileLayout.h). The binaries were unchanged. Only the third attempt completed, in 82.17 s including 23 calls with two expected refusals.

The test harness performed the transfer. Discovery of all legacy data, an in-place upgrade of a registered installation, registry migration, graphical workflows, backward compatibility and a clean system remain untested. Real data may reside in project folders, laboratory and structural training folders under Documents, or manually selected locations. Work on copies with previous logs kept separately while verifying dependencies. The trial does not authorize release.

## Commands

### Подготовка / Preparation

Выполняйте команды PowerShell из корня исходного дерева. Задайте `$Py` как полный путь к установленному Python (при подготовке 3.14, на испытательном компьютере 3.13.5), `$Legacy` как путь к проверенному старому установщику и `$Samples` как новую папку вне дерева исходников. Все пути абсолютные, родительские папки существуют. Первые две команды Python не запускают установщики.

Run PowerShell from the source root. Set `$Py` to an installed interpreter (3.14 for preparation, 3.13.5 for the trial), `$Legacy` to the approved legacy installer and `$Samples` to a new folder outside the source tree. Use absolute paths with existing parents. Neither preparation command runs an installer.

```powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
& $Py -I -B -X utf8 -m unittest discover -s Packaging -p test_actual_parts.py -v
if ($LASTEXITCODE) { throw 'Tests failed' }
& $Py -I -B -X utf8 Packaging/accept_actual_parts.py prepare --legacy $Legacy --samples $Samples
if ($LASTEXITCODE) { throw 'Sample verification failed' }
```

### Испытание / Trial

Из старой версии на испытательный компьютер нужны только 11 файлов из `$Samples`. Сохраните их относительные пути. Для сценария нужны модули Python из `Packaging` и `Scripts/ResearchPortal/smoke.py`. В `$Full` укажите каталог распакованного Full с программой установки, `layout.json` и 12 архивами `payload`. Сверьте носитель с доверенной [описью](ModularEvidence.json) по `media.windows["0.0.0.18"]`. Сумма `full` относится к исходному ZIP по описи. Само испытание повторно сверяет распакованное содержимое. Задайте короткие независимые пути вне исходных данных, носителя и кода для существующей папки `$Scratch` со свободными 3 ГиБ и новой папки отчётов `$Report`.

Only the 11 files under `$Samples` are needed from the legacy release on the trial machine. Preserve their relative paths. Provide the Python modules under `Packaging` and `Scripts/ResearchPortal/smoke.py`. Set `$Full` to the extracted Full directory containing setup, `layout.json` and 12 archives under `payload`. Check the medium against the trusted [inventory](ModularEvidence.json) at `media.windows["0.0.0.18"]`. The `full` hash identifies the outer ZIP by inventory. The trial rechecks its extracted contents. Use short separate paths outside the inputs, media and code for an existing `$Scratch` directory with 3 GiB free and a new `$Report` directory.

```powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$LayoutSha = '4f65897138d818f8f3e136bbe7cfaedcd3c2fd7eac3c99827a326d24dddee12d'
$SetupSha = '32b10b8d2419dc7ddef8bc530f6fa0c93b393bd03b2e4ca5106c64ada5e108bc'
& $Py -I -B -X utf8 Packaging/accept_actual_parts.py trial --samples $Samples --full $Full `
    --scratch $Scratch --work $Report --layout-sha256 $LayoutSha --setup-sha256 $SetupSha
if ($LASTEXITCODE) { throw 'Trial failed' }
Get-FileHash -LiteralPath (Join-Path $Report 'verified.json') -Algorithm SHA256
```

Сверьте полученную сумму с последней строкой вывода этого запуска. В [сводке](ActualTransfer.json) `review.verified` идентифицирует исходный протокол, `review.files` — опись выгруженных свидетельств, `evidence` — отдельные файлы по SHA-256. В новых прогонах сравнивайте составы, отказы, показатели и суммы сигналов. Пути, время и журналы могут отличаться. Храните журналы и личные описи отдельно.

Match the digest to the last output line of the same run. In the [summary](ActualTransfer.json), `review.verified` identifies the recorded trial, `review.files` the collected evidence inventory and `evidence` individual artifacts by SHA-256. Compare selections, refusals, counts and signal hashes across runs. Paths, timings and logs may differ. Keep logs and personal inventories private.
