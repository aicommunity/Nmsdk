# Запуск установленного NeuroModeler

## RU

После [установки](../Installer/README.md) выберите действие в мастере либо используйте `NeuroModelerSetup --launch` в терминале. Отдельная программа `NeuroModelerLauncher` принимает те же параметры. Общая библиотека проверяет установленную версию, готовит отдельную рабочую копию и удерживает сеанс, пока открыто приложение и запущенные им дочерние процессы. В это время переключить версию или удалить установку нельзя. Сначала сохраните результаты и завершите работу приложений.

### Запуск без носителя

В новой установке 0.0.0.20 программа запуска размещается в корне выбранного каталога. Установщик можно закрыть и отключить носитель. При первом запуске сохраните контрольную сумму описи и при необходимости идентификатор выбранного состава. Для этой пробы контрольные суммы опубликованы в [отчёте разработчика](../../Docs/ResearchPortal/InstalledLauncher.md) и [описи испытаний](../../Docs/ResearchPortal/InstalledLauncher.json). Сверьте также SHA-256 самой программы запуска. Не берите подтверждение выпуска из файла `current` или из проверяемой копии.

Предположим, что в Standalone папка программы называется NeuroModeler, а личная папка рядом с ней называется NeuroModelerData. В Linux подставьте в переменную `PIN` подтверждённую сумму описи Standalone для Linux. Откройте Проектировщик следующей командой.

```bash
NM="$HOME/NeuroModeler"
DATA="$HOME/NeuroModelerData"
"$NM/NeuroModelerLauncher" --root "$NM" --data "$DATA" --target linux-x64-qt6 --approved "$PIN" --edition base gui -- --scenario designer
```

В Windows для той же задачи задайте переменную `$Pin` с подтверждённой суммой Standalone для Windows и выполните команды в PowerShell.

```powershell
$NM = Join-Path $HOME NeuroModeler
$Data = Join-Path $HOME NeuroModelerData
& "$NM\NeuroModelerLauncher.exe" --root $NM --data $Data --target win-x64-qt5 --approved $Pin --edition base gui -- --scenario designer
```

Чтобы проверить консоль, замените `gui -- --scenario designer` на `console -- --version`. Если уже работали из мастера, укажите ту же личную папку, чтобы сохранить доступ к проектам и настройкам. Для Lite или Full с той же платформой замените контрольную сумму и добавьте перед названием программы `--activation ID` с подтверждённым составом. Если установлен Developer, вместо `--edition base` используйте `--edition developer`. Для установки только разделов портала выберите `portal -- --port 0` и откройте напечатанный локальный адрес. Не запускайте диспетчер, пока не проверите очередь.

Для [практикума C++](../../Docs/ResearchPortal/DeveloperTools.md) выберите Developer, а для чтения занятия в браузере добавьте курс. Скопируйте `program/Developer/PulseExample/Example01` активной версии в личную папку. Для обычной роли `gui` учебный класс отсутствует. Чтобы открыть копию с зарегистрированным источником, укажите сумму модульной описи в `PIN`, подтверждённое значение `activation` в `ID` и полный путь к скопированному файлу `project.ini` в `CONFIG`.

```bash
"$NM/NeuroModelerLauncher" --root "$NM" --data "$DATA" --target linux-x64-qt6 --approved "$PIN" --edition developer --activation "$ID" developer-gui -- --scenario designer --config "$CONFIG"
```

Для консольной проверки замените окончание с `developer-gui` на `developer-console -- --check-config "$CONFIG"`.

При смене версии запись в корне не заменяется. В каждой версии с новой программой запуска есть также проверяемый экземпляр `versions/ID/program/NeuroModelerLauncher` (в Windows с окончанием `.exe`). При обновлении со старой установки, в которой отсутствует файл в корне, используйте экземпляр соответствующей активной версии после проверки контрольной суммы. Аргумент `--root` по-прежнему указывает на корень установки. Подробнее см. [границы проверки](../../Docs/ResearchPortal/InstalledLauncher.md).

### Команда

```text
NeuroModelerSetup --launch --root DIR --data DATA --target ABI --approved PIN [--approved PIN]... [--edition base|developer] [--activation ID] ENTRY -- [ARGUMENTS...]
```

DIR — уже установленная программа. DATA — новое имя отдельной личной папки в существующем доступном пользователю каталоге либо ранее созданная папка. Оба пути абсолютные. Варианты ABI — win-x64-qt5, linux-x64-qt5, linux-x64-qt6. PIN — одобренная независимо от комплекта контрольная сумма SHA-256 исходного layout.json. Доверенный вызывающий код передаёт допущенные суммы. Изменяемый локальный список версий не предоставляет такого доверия. При разных выпусках допустимо передать несколько одобренных значений. Параметр `--edition base` или `--edition developer` сверяет наличие Developer. Для описи версии 3 передайте также `--activation ID`. Значение `activation` возвращает команда `check --json` с параметрами установки. Мастер передаёт его автоматически. Изменение набора другим процессом после просмотра плана прерывает запуск до создания рабочей копии, даже если версия и наличие Developer остались прежними.

Для Linux задайте в `SETUP` путь к проверенному мастеру, в `NM` и `DATA` абсолютные пути к установленной программе и личной папке. Для запуска Проектировщика выполните следующую команду.

```sh
"$SETUP" --launch --root "$NM" --data "$DATA" --target "$ABI" --approved "$PIN" gui -- --scenario designer
```

Команда диспетчера может сразу продолжить прежнюю очередь. Применяйте её после проверки оставшихся заданий. Для работы в браузере запустите вторую команду в другом терминале с теми же переменными. Передавайте `@default` буквально. Мастер не останавливает процессы, запущенные вручную.

```sh
"$SETUP" --launch --root "$NM" --data "$DATA" --target "$ABI" --approved "$PIN" dispatcher -- --workspace @default --console @default --gui @default --fig5 @default --iris2022 @default
"$SETUP" --launch --root "$NM" --data "$DATA" --target "$ABI" --approved "$PIN" portal -- --port 18724 --workspace @default
```

| ENTRY | Программа |
|---|---|
| gui | NeuroModeler |
| console | NeuroModelerConsole |
| portal | NeuroModelerPortal |
| dispatcher | NeuroModelerDispatcher |
| compute | NeuroModelerCompute |
| developer-gui | NeuroModeler в варианте Developer |
| developer-console | NeuroModelerConsole в варианте Developer |
| developer-compute | NeuroModelerCourseCompute |

Каждый вызов выбирает одну строку. Вместо ENTRY и последующих аргументов можно подставить одну из следующих строк.

```text
gui -- --scenario designer --config "Мой проект/project.ini"
console -- --check-config "Мой проект/project.ini"
dispatcher -- --workspace @default --console @default --gui @default --fig5 @default --iris2022 @default
portal -- --workspace @default --port 0
```

Для управления запустите диспетчер и портал отдельно с одинаковой папкой DATA. Значение @default у параметров --gui, --console, --fig5, --iris2022 выбирает файлы проверенной рабочей копии. Для --workspace это DATA/Workspace. Для отдельной вычислительной службы укажите её собственные файл конфигурации и каталог очереди. Запуск программы не настраивает сеть и не даёт разрешения другому компьютеру.

Пути штатных параметров, в том числе --config, -c, --check-config и --workspace, разрешаются относительно исходной рабочей папки. Аргументы передаются непосредственно процессу. Для конфигурации проекта требуется обычный существующий локальный файл без ссылок в проверяемом пути. Передавайте короткие параметры отдельно. Открывайте личную копию проекта. Запуск служебного исполнителя и генерация описаний компонентов ограничены. Коды 65, 74 и 75 у самого Launcher означают отказ в подготовке, ошибку файловой системы или процесса и занятость. После успешного запуска возвращается код основной программы.

### Данные и границы

* Сессия сохраняет общую блокировку .use с начала чтения установленной версии до выхода программы и её потомков. На Windows процесс помещается в Job при создании, на Linux используется PR_SET_CHILD_SUBREAPER. До освобождения сессии обновление, откат и удаление требуют закрыть программы. Остановки процессов установщиком нет.
* Перед запуском проверяются исходная версия, затем все файлы DATA/Runtime/ID, где ID содержит контрольную сумму описи и суффикс b или d. Для схемы 3 в эту сумму входит и явный выбор пользователя. Сумма исходного выпуска проверяется отдельно. При первом открытии модели ядро создаёт пустой каталог `Bin/RTlibs`. Он разрешён только в рабочей копии. Вложенные папки, ссылки и любые файлы в нём приводят к отказу при следующем запуске. Любая замена или посторонний файл в копии требует проверки пользователем. Занятые или испорченные каталоги автоматически не удаляются. Память на диске для одной копии равна сумме размеров включённых файлов из layout.json плюс сам индекс, маркер и локальные INI, без учёта размера блоков диска. Каждый новый ID добавляет ещё одну такую копию. Жёсткие ссылки не применяются.
* Личные проекты используют DATA/Profile/Configs, история — DATA/Profile/Platform/Win или Linux и отдельные варианты Developer. Журналы размещаются под DATA/Profile, очередь — DATA/Workspace. Штатный QSettings и настройки пользователя сохраняются. Никакие каталоги DATA не удаляются вместе с программой. Существующая явно выбранная рабочая папка имеет приоритет. Запуск подготовленного диспетчером сеанса с частным профилем продолжает использовать его.
* При проверке установленной программы вне экрана переменная `NMSDK_PORTAL_TEST_HOME` изолирует настройки Qt. Журналы, история и кэш остаются в личном профиле приложения. Проверка маркера выполняется и в этом режиме. Для обычной работы переменная не нужна.
* Маркер ищется относительно пути приложения. Путь из содержимого проекта, текущей папки и маркера не служит указанием, куда перенести личный профиль. Штатный каталог ресурсов остаётся рядом с приложением. До открытия проекта Проектировщик сохраняет кэш компонентов под `Configs` своего рабочего профиля. После открытия проекта его собственный кэш размещается в папке проекта. В RDK путь ../../Configs от новой рабочей папки указывает на личные проекты. Подменённые маркер, индекс, служебный INI или перенаправленная история приводят к отказу в обычном режиме запуска копии. На Windows проверяется представимость путей в локальной кодировке RDK. При чрезмерной длине выберите более короткие папки. Смена системных настроек не требуется.
* Для самостоятельного запуска используйте приложения из проверенной копии DATA/Runtime/ID. Прямой вызов обходит блокировку Launcher и полную проверку двоичных файлов. Это относится также к принудительному завершению Launcher при оставленных дочерних процессах. Установщик не отслеживает произвольные процессы. Не открывайте для изменения проекты внутри копии или установленной версии. Хранилище программы не является механизмом изоляции произвольного кода или защиты от пользователя с правом записи в его каталоги.

### Перенос личного каталога на другой путь

При обычном обновлении оставьте прежний путь `--data`. В рабочей копии `Runtime` служебные файлы INI содержат абсолютные пути. При переносе всей папки на другой путь запуск может прерваться с кодом 65 даже при исправной установке. Код 65 возможен также при повреждении файлов. Сначала сверьте установку командой `check`, сохраните исходные данные и выясните причину.

Если вы меняете путь `--data` у установки с личным каталогом NeuroModeler, действуйте в следующем порядке.

1. Сохраните изменения, завершите расчёты и закройте программы, включая диспетчер и портал. Сделайте полную резервную копию. Сохраните отдельно проекты, которые могли попасть внутрь `Runtime`.
2. В новый пустой личный каталог вне установки скопируйте скрытый маркер `.nm-user-root`, каталоги `Profile`, `Workspace`, результаты и остальные личные файлы. Исключите только служебный каталог `Runtime` в корне. Оставьте исходный каталог и резервную копию без изменений.
3. Укажите новый абсолютный путь в `--data`. При первом запуске консоли программа создаст рабочую копию заново. Проверьте копию проекта и пути к его файлам. Старые пути в истории и ссылках проекта могут сохраниться. Проверьте очередь до запуска диспетчера, который может сразу продолжить расчёты.

История занятий хранится в браузере. Для доступа к ней сохраните профиль браузера и прежний адрес портала, включая протокол, имя узла и порт. [Пример переноса и границы проверки](../../Docs/ResearchPortal/RegisteredUpgrade.md).

### Библиотеки Linux

Дочерняя программа получает пути к модулям Qt из собственного `qt.conf`. Пути `QT_PLUGIN_PATH` и `QT_QPA_PLATFORM_PLUGIN_PATH` мастера исключены из её окружения. Если версия программы содержит `fonts.conf`, для неё задаётся `FONTCONFIG_FILE` в проверенной личной копии. Потребуются графический сеанс и шрифты с кириллицей.

Перед запуском приложения формируется отдельный список `LD_LIBRARY_PATH` из двух каталогов `lib` выбранной редакции. Первым идёт каталог выбранной программы, вторым — каталог другой подсистемы. Это нужно, когда диспетчер из папки портала запускает консоль из папки моделирования. Установки вызывающего процесса не изменяются.

### Сборка и проверка

Для испытания нужны CMake, компилятор C++17, установленный Python от 3.10, Qt Core и зависимости установщика. В Windows используйте терминал с настроенным Visual C++. Укажите путь к нужной версии Qt в настройках CMake. В тесте применяются отдельные имитаторы приложений и закрытый набор фиктивных данных.

```text
cmake -S Packaging/Launcher -B build-launch01 -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build-launch01 --config Release --parallel 2
ctest --test-dir build-launch01 -C Release -R "^InstallCore[.]Launcher$" --no-tests=error -V
```

На Windows и Linux с Qt 5 и Qt 6 выполнено по 21 группе проверок. В том числе проверены кириллические пути, повторный запуск с явной рабочей папкой, отказ при изменении копии, блокировка при работающем дочернем процессе и сохранение личных данных после удаления. На Linux дочерняя программа открыла две проверочные библиотеки из разных каталогов по имени. Это проверка механизма запуска. Состав зависимостей каждого реального приложения проверяется при испытании конкретного пакета.

## EN

### Running without installation media

A fresh installation of the 0.0.0.20 trial puts NeuroModelerLauncher in its root. Verify the executable and the publisher's layout hash independently. Use the same arguments as for `NeuroModelerSetup --launch`, omitting the `--launch` switch. For example, on Linux Standalone, set NM, DATA and PIN to the installation root, separate personal folder and approved layout digest.

```bash
"$NM/NeuroModelerLauncher" --root "$NM" --data "$DATA" --target linux-x64-qt6 --approved "$PIN" --edition base console -- --version
```

For Windows use NeuroModelerLauncher.exe and win-x64-qt5. For components supply the approved activation and correct edition. The root copy is created on initial installation only. A newer release also contains its launcher under `versions/ID/program`. Keep the original root argument when using that copy. See the [trial report](../../Docs/ResearchPortal/InstalledLauncher.md) for limitations.

After [installation](../Installer/README.md), choose one entry from the table. Use `NeuroModelerSetup --launch` or the standalone launcher. Pass `--edition base` or `--edition developer` before the entry to require a specific active edition. In schema 3 also pass `--activation ID` after the edition. Use the `activation` value reported by the confirmed installation or `check --json`. A changed selection aborts startup even within a release. Starting a dispatcher manually can resume pending work immediately. Provide the absolute installation and personal data directories, the target and the independently approved layout hashes. The launcher checks the installation and the separate working copy. Participating processes hold a shared session to prevent switching versions during use. Direct execution outside the launcher omits this protection. Save projects outside the installed and mirrored program directories.

For the [C++ exercise](../../Docs/ResearchPortal/DeveloperTools.md), use the developer edition with the matching activation and the explicit role `developer-gui` or `developer-console`. The standard GUI and console omit the registered exercise class.

The offscreen Qt test home does not override the installed application profile. Logs, history and the diagram cache still use a personal directory. A missing or corrupt marker must stop startup even in a test. Explicit work directories set by the dispatcher retain precedence.

### Moving personal data to a new path

Keep the same `--data` path for ordinary updates. Generated INI files in `Runtime` refer to absolute paths. Moving the entire directory may cause exit code 65. Damaged files can also cause that error. Check the installation with `check` and establish the cause first.

To relocate an existing personal directory, save work and stop all applications, including the dispatcher and portal. Keep a complete backup, including any projects inadvertently saved inside `Runtime`. Copy the hidden `.nm-user-root` marker, `Profile`, `Workspace`, results and all other personal files to a new empty personal directory outside the installation. Exclude only the top-level `Runtime`. Keep the original and backup intact. Supply the new absolute path to `--data` and start the console to regenerate the working copy. Verify a project copy, references and history for old paths. Check the queue before restarting the dispatcher, which may resume pending work immediately. Course history requires the same browser profile and portal origin, including scheme, host and port. See the [transfer trial](../../Docs/ResearchPortal/RegisteredUpgrade.md).

### Test scope

The automated tests use substitute programs. They cover separate profiles, child lifetimes, Unicode paths and retained user data. Applications and their actual native dependencies require separate checks on the installed distribution.
