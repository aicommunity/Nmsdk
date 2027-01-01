# Подготовка пробного комплекта NeuroModeler

## RU

Сначала выберите [объём проверки](../Docs/ResearchPortal/InstallationChecks.md) по изменённому коду. Установка нужна только для интеграции и приёмки.

### Границы проверки

Сборщик формирует комплект из проверенных входов и повторно читает содержимое каждого архива. Номер 0.0.0.1 обозначает локальную проверку. Допуски на выпуск отсутствуют. Версия программы, контрольные суммы установщика и программы запуска учитываются отдельно.

Инструкции по работе с уже собранным комплектом приведены в описаниях [мастера](Installer/README.md) и [запуска](Launcher/README.md). На машине исследователя Python для установки и запуска не требуется. На сборочной машине нужны Python 3.10 или новее со стандартной библиотекой и средства проверки формата исполняемых файлов. Команды приведены относительно корня исходного проекта. Для повторного запуска используйте отдельное рабочее дерево и новые имена каталогов с результатами. Подготовленные папки и архивы не добавляйте в исходное дерево Git.

| Проверка | Windows, Qt 5.15.2 | Linux, Qt 5.15.3 | Linux, Qt 6.2.4 |
|---|---:|---:|---:|
| Имя цели | win-x64-qt5 | linux-x64-qt5 | linux-x64-qt6 |
| Дополнительные входы с установщиком и уведомлениями | 101 | 83 | 95 |
| Проверенные исполняемые образы, включая Launcher | 102 | 84 | 96 |
| Разные системные зависимости по отчёту | 43 | 89 | 92 |
| Основной пакет, файлов | 2413 | 2404 | 2410 |
| Дополнение Developer, файлов | 77 | 68 | 74 |
| Установщик, файлов | 1 | 1 | 1 |

В Windows перечислены прямые импорты образов, в Linux учитываются также зависимости последующих уровней. Сравнивать эти количества как меру автономности нельзя.

### Состав и исходные условия

Требуются две выделенные сборки Release вне дерева исходников. Для каждой включите `NMSDK_PUBLIC_PROFILE`, `NMSDK_PUBLIC_TESTS` и `NMSDK_PORTAL_NETWORK`. Отключите `NMSDK_USE_WEBENGINE` и `RDK_LLM_BUILD_EMBEDDED`. Задайте `NMSDK_DEVELOPER_EXAMPLE=OFF` в основной сборке и `ON` во второй. Сборщик сверяет вид каждой сборки, путь CMake, каталог `Public/Assets`, реальную метку версии и результаты развёртывания. У двух программ должны совпадать метки. Для экспортов без истории можно задать обоим деревьям `NMSDK_RELEASE_VERSION=0.0.0.1` при конфигурировании и во время сборки. Подстановка версии в готовые файлы не предусмотрена.

Подготовьте NeuroModeler и NeuroModelerConsole обеих сборок с поддержкой личного профиля запуска. В основной сборке нужны также Portal, Dispatcher и Compute, в дополнении нужен CourseCompute. Проверка `--require-launcher-profile` обнаруживает отсутствие маркера в старых программах. Запись настроек и восстановление рабочей копии требуют отдельного сквозного испытания.

В двух каталогах проверены 68 вариантов Нейронной лаборатории и 272 варианта структурного обучения. Это 338 разных проектов. У трёх найден признак автоматического сохранения. Всегда открывайте рабочие копии, особенно `CableNeuronMulti_CSNM_Nsyn`, `PCAReplay` и `native-relearning`. Есть 75 пар архивных данных и описаний. Проверка состава не выполняет эксперименты. Учебный проект `Developer/PulseExample/Example01/project.ini` учитывается дополнительно. В Developer включён пример C++17 для независимой проверки сигнала. Изменение регистрации требует соответствующих исходников и подмодулей, C++20, Qt и отдельной сборки обоих приложений. Полный комплект исходников среды разработки не входит в пакет.

### Единая версия программ

Для новой сборки подготовьте общий архив исходников Windows и Linux. Проверьте перечень файлов, ревизии подмодулей и SHA-256 архива до передачи. Повторно сверьте архив и распакованные файлы на каждой сборочной машине. При настройке и компиляции задайте одну переменную окружения `NMSDK_RELEASE_VERSION` из четырёх чисел. В примерах ниже для неё выбрана локальная версия `0.0.0.1`.

Во всех пяти каталогах сборки передайте CMake параметры `-DCMAKE_PROJECT_INCLUDE=<абсолютный путь к cmake/DistributionIdentity.cmake>` и `-DNMSDK_DISTRIBUTION_SHA256=<SHA-256 архива в нижнем регистре>`. Соберите два публичных профиля с включённым сетевым управлением, отдельно модульный портал с ресурсами основной сборки, мастер и программу запуска. Обычная разработка без подключения этого файла не требует архива.

[Проверка исполняемых файлов](distribution_identity.py) читает 14 программ без запуска. В `--standard`, `--developer` и `--modular` укажите каталоги сборок, в `--installer` и `--launcher` укажите каталоги с готовыми программами. Передайте также `--system windows` или `--system linux`, `--version` и `--snapshot-sha256`. Сохраните результат вместе с первоначальной описью. Метка помогает обнаружить перепутанные программы. Происхождение архива и соответствие компиляции исходникам проверяют по журналам и отдельной описи.

При подготовке реального набора файлов `packages.py` повторно сверяет каждую включённую программу и мастер. В примерах ниже `SNAPSHOT_SHA` для Bash и `$snapshotSha` для PowerShell содержат ранее проверенную сумму исходного архива. Отдельная программа запуска и модульный портал проверяются при подготовке соответствующего носителя.

### Входы и проверка зависимостей

На целевой платформе сначала выполните `runtime_inputs.py review`. Эта операция не загружает файлы и составляет ведомость происхождения и контрольных сумм. Изучите `files`, `texts` и `gaps`, сравните с утверждёнными техническими входами и зафиксируйте SHA-256 самой ведомости независимо. Дальнейшие команды сверяют как точные байты ведомости, так и заново выбранные файлы. `notices` создаёт четыре отдельных текста уведомлений для рецензирования, `stage` создаёт полное дерево входов с теми же четырьмя текстами. Для каждой операции записи нужен новый каталог с существующей родительской папкой.

#### Windows

Задайте в PowerShell абсолютный путь к выбранному `python.exe` в переменной `$py`, пути двух сборок в `$base`, `$dev`, полные пути к файлам в `$setup`, `$launcher`, `$dumpbin` и SHA-256 Launcher в `$launcherSha`. Переменные `$qt`, `$local`, `$external`, `$crt`, `$msdocs`, `$common` содержат соответственно корень Qt 5.15.2, два корня целевой платформы vcpkg для библиотек основного приложения и для OpenSSL с nlohmann-json, папку Microsoft.VC145.CRT x64, каталог с Redist.txt и отдельную папку с проверенными текстами GPL-3 и LGPL-3. У путей к Qt и vcpkg должны существовать соответствующие подпапки include, bin, plugins и share.

~~~powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='false'
$b=@('--target','win-x64-qt5','--base-build',$base,'--developer-build',$dev)
$r=$b+@('--setup',$setup,'--lock','lock01.json','--common',$common,'--qt',$qt,'--local',$local,'--external',$external,'--crt',$crt,'--msdocs',$msdocs)
& $py -B -X utf8 Packaging/runtime_inputs.py review @r
~~~

Задайте в `$pin` проверенный SHA-256 ведомости в нижнем регистре. Сверьте успешный код завершения каждой операции перед переходом к следующей.

~~~powershell
& $py -B -X utf8 Packaging/runtime_inputs.py notices @r --checked-sha256 $pin --out Texts01
& $py -B -X utf8 Packaging/runtime_inputs.py stage @r --checked-sha256 $pin --out Runtime01
& $py -B -X utf8 Packaging/check_runtime.py @b --native Runtime01 --launcher $launcher --launcher-sha256 $launcherSha --out closure01.json --lock lock01.json --checked-sha256 $pin --dumpbin $dumpbin --require-launcher-profile
~~~

В испытании каждая из четырёх папок получила msvcp140.dll, msvcp140_1.dll, vcruntime140.dll и vcruntime140_1.dll. У всех четырёх версия файла 14.52.37029.0, каталог комплекта 14.52.37025. В отдельной копии при системном PATH из System32 загружены девять модулей расширения Qt в каждом варианте графической программы. Проверена SQLite в памяти. Вызов QSslSocket в этом Qt 5.15.2 собран с OpenSSL 1.1.1g и в пробном комплекте недоступен. Код ComputeTransport создаёт контекст OpenSSL напрямую. Зонд из обеих папок портала подтвердил выбор OpenSSL 3.6.5 и настройку TLS 1.3. Сетевой обмен этой проверкой не выполнялся. Функции Qt, требующие QSslSocket, остаются ограничением.

##### Отдельное испытание Windows с Visual Studio 2022

В испытательной сборке MSVC 14.44 укажите путь к `Microsoft.VC143.CRT` в `$crt` и добавьте `--vc143` ко всем вызовам `runtime_inputs.py` и `packages.py`. Для последнего требуется `--local-test`. Из [ведомости VC143](VC143.json) проверяются семь библиотек Boost 1.92 и четыре библиотеки среды выполнения 14.44.35211.0. Сборщик сохраняет контрольную сумму ведомости в плане. `check_runtime.py` берёт выбор из проверенного файла входов. Без ключа сохраняется обычный состав VC145.

Если два варианта собраны из отдельных копий, у каждой должны быть соседние каталоги `src` и `build`. Укажите одну из двух исходных копий в `--source`. Для `plans.py` и `packages.py` задайте `--local-test --export-version version09 --export-records <папка>`. В этой папке нужны два каталога `standard/version09` и `developer/version09`, каждый со списком всех входов `inputs.sha256` относительно своего `src` и списком программ `native.sha256` относительно родителя `build`. Одна строка содержит SHA-256, два пробела и путь с прямыми косыми чертами. Текст лицензии проверяется по общей ведомости `Inputs.json`. Если обе копии уже содержат `license.txt`, включите его в обе описи. Для старых копий без этого файла приложите его к отчётам. Одновременно указывать два источника лицензии нельзя. Существующие каталоги сборки и исходных текстов остаются неизменными.

#### Linux

Проверенные варианты ориентированы на Ubuntu 22.04 x86-64. Переменные `BASE`, `DEV`, `SETUP`, `LAUNCHER`, `LAUNCHER_SHA` имеют те же значения по смыслу. Подставьте имя соответствующей цели в `TARGET`. Для Qt 6 разрешено передать отдельный SDK со структурой usr в `SDK_USR` для Charts, Core5Compat и текстов пакетов. В испытании Qt 5 отдельный SDK не потребовался.

~~~bash
set -eu
b=(--target "$TARGET" --base-build "$BASE" --developer-build "$DEV")
r=("${b[@]}" --setup "$SETUP" --lock lock01.json)
if [[ -n "${SDK_USR:-}" ]]; then r+=(--sdk "$SDK_USR"); fi
python3 -B Packaging/runtime_inputs.py review "${r[@]}"
~~~

Передайте проверенный SHA-256 ведомости в `PIN`.

~~~bash
python3 -B Packaging/runtime_inputs.py notices "${r[@]}" --checked-sha256 "$PIN" --out Texts01
python3 -B Packaging/runtime_inputs.py stage "${r[@]}" --checked-sha256 "$PIN" --out Runtime01
python3 -B Packaging/check_runtime.py "${b[@]}" --native Runtime01 --launcher "$LAUNCHER" --launcher-sha256 "$LAUNCHER_SHA" --out closure01.json --lock lock01.json --checked-sha256 "$PIN" --require-launcher-profile
~~~

На исполняемых целях требуется путь `$ORIGIN/lib`. Проверяется вывод readelf и фактический выбор библиотек системным загрузчиком. Одного RUNPATH недостаточно для всех зависимостей, включая QXcb и модули TLS. В проверенном Launcher только дочерний процесс получает список из двух проверенных папок lib своей версии. Первой указывается папка запускаемой программы, затем папка парной подсистемы. Для Developer используется своя пара. В обеих папках одноимённые библиотеки должны совпадать по байтам. Для имён libssl.so и libcrypto.so проверяется совпадение с соответствующей версией .so.3. Не добавляйте пути сборки в окружение операционной системы.

На обеих системах загружены модули Qt, проверены SQLite в памяти и выбор OpenSSL 3.0.2. Имеются семь модулей Qt 5 и восемь Qt 6 в графической части. Системные библиотеки по-прежнему нужны. Среди обязательных входов самого Launcher есть libcrypto.so.3, для установщика также нужна libcurl.so.4. Первая проверка в минимальной среде Linux проведена с консольным установщиком. Графический мастер Linux дополнительно требует Qt Widgets 5 или 6 с модулем графической платформы.

#### Пробная сборка для минимального образа Ubuntu Core 22

Для испытания на образе ревизии 3177 выберите `linux-x64-qt6`. Перед вызовом `review` добавьте `r+=(--core22)`. Используйте этот же массив для `notices` и `stage`. Проверка `check_runtime.py` определит вариант по зафиксированной ведомости. В следующем разделе сразу после задания массива `p` добавьте `p+=(--core22)` для всех четырёх операций `packages.py` с `--local-test`. Подставьте метку проверяемой сборки и создайте отдельный план. Смешивание составов исключено проверками дерева и контрольных сумм.

В [перечне](Core22.json) указаны пакеты, версии, размеры и SHA-256 дополнительных библиотек. Для каждой из двух редакций в папку приложений помещаются 46 библиотек, в папку портала восемь. Программы получают их после запуска через Launcher. Проверяются точные файлы и собираются тексты copyright. Для самого установщика нужны [отдельно подготовленные зависимости на носителе](LinuxFull/README.md). Этот вариант не разрешён для выпуска. Для проверки графического мастера и Проектировщика подготовлен [отдельный вариант с X11](LinuxFull/Desktop.md). Ему требуется готовый локальный сеанс.

### Изготовление и контроль носителя

В примере для Linux переменная `SRC` указывает на дерево исходников основной сборки. При двух независимых экспортах задайте имя сверенного отчёта, например `EXPORT_VERSION=version03`. Допускаются только деревья с папками src и c и соответствующими отчётами. Для общего дерева не задавайте этот параметр.

~~~bash
s=(--source "$SRC" --base-build "$BASE" --developer-build "$DEV" --local-test)
if [[ -n "${EXPORT_VERSION:-}" ]]; then s+=(--export-version "$EXPORT_VERSION"); fi
python3 -B Packaging/plans.py "${s[@]}" --out assets01.json --examples Examples01.md
mkdir Identity01
p=("${s[@]}" --snapshot-sha256 "$SNAPSHOT_SHA" --target "$TARGET" --version 0.0.0.1 --native Runtime01 --identity Identity01 --plan TestPlan01.json)
python3 -B Packaging/packages.py template "${p[@]}"
sha256sum TestPlan01.json
~~~

Сопоставьте зафиксированные исходные деревья, исполняемые файлы и режим с ожидаемыми. Передайте принятый SHA-256 файла плана в `PLAN_SHA`. Значение Binding в диагностике обозначает другую величину.

~~~bash
python3 -B Packaging/packages.py build "${p[@]}" --approved-sha256 "$PLAN_SHA" --directory Run01
python3 -B Packaging/packages.py verify "${p[@]}" --approved-sha256 "$PLAN_SHA" --directory Run01
~~~

В PowerShell при общем дереве исходников из `$src` те же действия выглядят следующим образом.

~~~powershell
$s=@('--source',$src,'--base-build',$base,'--developer-build',$dev,'--local-test')
& $py -B -X utf8 Packaging/plans.py @s --out assets01.json --examples Examples01.md
New-Item -ItemType Directory -Path Identity01
$p=$s+@('--snapshot-sha256',$snapshotSha,'--target','win-x64-qt5','--version','0.0.0.1','--native','Runtime01','--identity','Identity01','--plan','TestPlan01.json')
& $py -B -X utf8 Packaging/packages.py template @p
Get-FileHash TestPlan01.json -Algorithm SHA256
~~~

После проверки подставьте SHA-256 в нижнем регистре в `$planSha`.

~~~powershell
& $py -B -X utf8 Packaging/packages.py build @p --approved-sha256 $planSha --directory Run01
& $py -B -X utf8 Packaging/packages.py verify @p --approved-sha256 $planSha --directory Run01
~~~

При каждом вызове с независимыми экспортами сверяются исходные байты по отчёту inputs.sha256 каждого дерева, дополнительный supplement.sha256 при наличии и все файлы из native.sha256 каждого варианта. Только для сопоставления двух уже проверенных деревьев допускается различие переводов строк в `App/LauncherProfile.h`, `App/LauncherProfileLayout.h` и `Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json`. Каждый из трёх файлов должен иметь собственную исходную контрольную сумму. Остальные файлы сравниваются без изменения байтов. В испытании сопоставлены 5633 файла каждой стороны. Никакая запись в исходное дерево для такой проверки не требуется.

В `Run01` находятся четыре ZIP-файла и `layout.json`. Lite содержит установщик и индекс. Full дополнительно содержит payload/base.zip и payload/developer.zip. Дополнение связано с точным хешем основного пакета. В `verify` повторно формируется эталонный поток, сверяется весь архив и независимо читается содержимое каждого члена. Для сверки уже установленной неизменяемой папки программы замените `verify` на `tree`, передайте нужный каталог в `--directory` и добавьте `--developer` при проверке расширенного дерева. Данные и настройки исследователя находятся отдельно. Не добавляйте файлы отчётов в эти каталоги.

### Проверка смены состава

[Сценарий](accept_components.py) проверяет побайтовое соответствие настольной части, запуск консоли до и после изменения состава, откат и удаление. Требуются проверенный установщик с поддержкой схемы 3 и контрольный автономный архив из [ведомости](../Docs/ResearchPortal/StandaloneEvidence.json). Выберите абсолютные пути в личной папке. Для `--scratch` нужен существующий короткий путь, для `--work` новый каталог. Прочие компоненты имитируются внутри временного каталога. Публикация такой смеси не предусмотрена.

~~~sh
python -B Packaging/accept_components.py --archive "$Archive" --setup "$Setup" --setup-sha256 "$SetupSha" --scratch "$Scratch" --work "$Work"
~~~

### Новая автономная сборка

[Сборщик «Только NeuroModeler»](standalone_snapshot.py) использует четыре программы из общей сборки. В `--programs` передайте каталог с Проектировщиком, консолью, мастером и программой запуска. Укажите отчёт `distribution_identity.py` и его независимо сверенный SHA-256. В `--runtime` передайте соответствующий архив Standalone из [проверки 0.0.0.20](../Docs/ResearchPortal/InstalledLauncher.md). Сборщик сверяет весь прежний архив, заимствует разбиение и внешние библиотеки, заново формирует опись, архивы и сценарий запуска Linux. Источник справки и примеров — указанный снимок. Два проекта MC-Muscles добавляются из репозитория по отдельной утверждённой описи. Окружение компилятора, Python и веб-разделы в автономный комплект не входят.

~~~bash
python3 -I -B Packaging/standalone_snapshot.py --system linux --version 0.0.0.21 \
    --snapshot snapshot.zip --snapshot-sha256 "$SNAPSHOT_SHA" \
    --report builds.json --report-sha256 "$REPORT_SHA" --programs bin21 \
    --runtime Previous/Standalone.tar.gz --output Standalone21
~~~

Для Windows укажите `--system windows` и прежний архив `Standalone.zip`. Новый каталог содержит архив, `layout.json` и отчёт `result.json`. Носитель предназначен для локальной проверки. Запись прав Linux в архив проверяется повторным чтением его заголовков. Фактический запуск на системе входит в отдельную [программу проверок](../Docs/ResearchPortal/InstallationChecks.md).

### Standalone.zip

Это отдельное локальное испытание «Только NeuroModeler». [Сборщик](standalone.py) принимает два точно закреплённых архива Full со схемой 1, Windows 0.0.0.9 и Linux 0.0.0.7. Он проверяет архив целиком, индекс, оба вложенных архива и файлы, не запуская программы. Версия приложений сохраняется. Для схемы 2 нужен заново собранный [установщик](Installer/README.md) соответствующей платформы со встроенным запуском.

Флаг `--inspect-only` проверяет входы и показывает состав без записи комплекта. Сборщик всегда добавляет к 338 исходным проектам обе модели MC-Muscles и сверяет точные пути **340 утверждённых проектов**. Флаг `--include-muscles` сохранён для прежних команд. Он больше не влияет на состав. 39 проектов MC0-RCN остаются в репозитории. [Сверка шести комплектов](../Docs/ResearchPortal/ExampleSet.md) охватывает все файлы примеров. Выпуск остаётся закрытым. См. [состав и границы проверки](../Docs/ResearchPortal/Standalone.md).

Выполняйте команды из корня проекта по одной. Задайте абсолютные пути к исходному Full, новому установщику и двум разным новым каталогам вне исходников для сборки и испытания. Родительские папки должны существовать, для испытания нужна личная папка. В Windows задайте также полный путь к интерпретатору в `$py`. До сборки независимо подтвердите SHA-256 нового установщика. В результате получатся `Standalone.zip` и копия нового `layout.json`. Для испытания отдельно сверяйте и подтверждайте суммы архива, нового индекса и установщика по ведомости сборки. Индекс исходного Full здесь не подходит.

**Windows · PowerShell**

~~~powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL='false'
$srcArgs = @('--local-test','--full',$Full)
& $py -B -X utf8 Packaging/standalone.py @srcArgs --inspect-only
& $py -B -X utf8 Packaging/standalone.py @srcArgs --setup $Setup --setup-sha256 $SetupSha --output $Out
& $py -B -X utf8 Packaging/accept_standalone.py --target win-x64-qt5 --work $Work --archive (Join-Path $Out 'Standalone.zip') --archive-sha256 $ArchiveSha --layout-sha256 $LayoutSha --setup-sha256 $SetupSha
~~~

**Linux · Bash**

~~~bash
src_args=(--local-test --full "$FULL")
python3 -B Packaging/standalone.py "${src_args[@]}" --inspect-only
python3 -B Packaging/standalone.py "${src_args[@]}" --setup "$SETUP" --setup-sha256 "$SETUP_SHA" --output "$OUT"
python3 -B Packaging/accept_standalone.py --target linux-x64-qt6 --work "$WORK" \
  --archive "$OUT/Standalone.zip" --archive-sha256 "$ARCHIVE_SHA" \
  --layout-sha256 "$LAYOUT_SHA" --setup-sha256 "$SETUP_SHA"
~~~

[Испытание](accept_standalone.py) запускает извлечённый установщик в режиме `--mode standalone`, сверяет дерево, проверяет отказ для шести отсутствующих ролей и выполняет два расчёта через `--launch console` на отдельных копиях. Для MC-M-00 проверяются события старта и паузы, для MC-M-01 сверяются 800 отсчётов. После удаления проверяется сохранность входов и результата. Итоговый `verified.json` появляется в рабочей папке при успехе. Число проектов в описи не означает их запуск. Графический сеанс, чистая система и выпуск требуют отдельных проверок.

### Отдельная программа запуска

В испытанном варианте Launcher находится вне сменяемого дерева версий. После сборки носителя получите независимые SHA-256 файла layout.json и исполняемого Launcher. Укажите оба значения заранее, а для `--setup` выберите тот же файл, который был включён в носитель. На Linux с проверенным `LAYOUT_SHA` выполните следующие команды.

~~~bash
pair=(--target "$TARGET" --layout Run01/layout.json --layout-sha256 "$LAYOUT_SHA" --launcher "$LAUNCHER" --launcher-sha256 "$LAUNCHER_SHA" --setup "$SETUP" --out Pair01)
python3 -B Packaging/launcher_pair.py prepare "${pair[@]}"
python3 -B Packaging/launcher_pair.py verify "${pair[@]}"
~~~

В Windows используйте соответствующий `$layoutSha`.

~~~powershell
$pair=@('--target','win-x64-qt5','--layout','Run01/layout.json','--layout-sha256',$layoutSha,'--launcher',$launcher,'--launcher-sha256',$launcherSha,'--setup',$setup,'--out','Pair01')
& $py -B -X utf8 Packaging/launcher_pair.py prepare @pair
& $py -B -X utf8 Packaging/launcher_pair.py verify @pair
~~~

В `Pair01` помещаются только Launcher и `launcher.json`. Эта запись связывает носитель и проверенный исполняемый файл. Её контрольная сумма сама по себе не подтверждает доверенность файла. Включение произвольного третьего файла в Lite нарушило бы точный контракт текущего носителя. В тестовых комплектах `0.0.0.3` тот же механизм запуска встроен в мастер. Пользователю достаточно `NeuroModelerSetup --launch`. Отдельный Launcher нужен для независимой проверки совместимости и сравнения. Испытания встроенного запуска описаны в [инструкции мастера](Installer/README.md).

### Испытание автономной установки

Сначала независимо сверьте контрольные суммы `Full.zip` и `layout.json`. Для отдельной программы запуска потребуется и её контрольная сумма. Сценарий `accept_full.py` принимает только испытательные комплекты. Он создаёт отдельную папку, распаковывает проверенный архив и запускает именно извлечённый установщик. В файле `report.json` фиксируются результаты только полностью завершённой серии. При отказе проверьте отдельные файлы вывода и диагностики. Для Windows используйте соответствующий интерпретатор, исполняемый файл с расширением `.exe` и цель `win-x64-qt5`.

~~~bash
python3 -B Packaging/accept_full.py --target "$TARGET" --full Run01/Full.zip \
  --full-sha256 "$FULL_SHA" --approved "$LAYOUT_SHA" --launcher "$LAUNCHER" \
  --launcher-sha256 "$LAUNCHER_SHA" --out "$TRIAL" --remove
~~~

Для поставки со встроенным запуском выполните ту же проверку с единственным параметром `--embedded` вместо пары `--launcher` и `--launcher-sha256`. Тогда после сверки контрольных сумм архива, индекса и встроенного установщика сценарий для всех запусков использует извлечённый `NeuroModelerSetup --launch`. Признак `pair.embedded` фиксируется в отчёте. При отсутствии поддержки запуска сценарий остановится.

Путь `TRIAL` должен быть новым и абсолютным, вне исходного дерева. Параметр `--remove` завершает испытание удалением именно созданной тестовой установки. Личные копии и журналы сохраняются. Проверяются все установленные файлы, повторное открытие конфигураций Fig5 и Iris2022, все три ряда Fig5 за 3 200 тактов, согласованность состава Developer, отказ обычной версии при загрузке учебного класса и все 24 такта учебного источника. Дополнительно можно указать `--designer` в отдельной тестовой сессии рабочего стола. Тогда выполняются два расчёта в Проектировщике, сопоставление со штатной консолью и повторное открытие конфигурации после выхода из окна. Для Linux без графической сессии укажите также `--offscreen-plugins` с абсолютным путём к папке платформенного модуля Qt для испытаний. Его контрольная сумма фиксируется отдельно, поскольку модуль берётся из тестовой среды. Проверка не создаёт виртуальную машину, не подтверждает чистоту операционной системы и не заменяет оценку читаемости окна человеком.

### Повторная компоновка учебного компонента

[Сборка Developer с заголовками, объектными файлами и библиотеками](Relink/SDK/README.md) позволяет подготовить отдельные внутренние комплекты для Windows и Linux. В [практикуме](Relink/SDK/Exercise.md) соберите исходный и изменённый классы, сравните результаты после сохранения и повторного открытия проекта.

### Проверка задания о форме импульса

В локальном испытательном комплекте схемы 1 или в модульной поставке схемы 3 установите Developer. Для схемы 3 укажите исходный `layout.json` носителя Lite или Full. В каталоге установленной версии хранится отдельная запись о выборе компонентов. Укажите путь к утверждённому индексу носителя, независимо полученную контрольную сумму этого файла, установленную папку `Developer/PulseExample` и полный путь к новой рабочей папке вне примера. Нужны компилятор C++17, CMake и CTest в `PATH`. В Windows запустите команду в среде разработчика Visual C++.

```sh
python -B Packaging/accept_course.py --layout INDEX --approved SHA256 --sample SAMPLE --out OUT
```

[Проверка](accept_course.py) сверяет все файлы примера, создаёт копию и трижды собирает её с очисткой результатов предыдущей сборки. Во второй раз правая граница импульса входит в интервал. Это удлиняет импульс на один такт, если ширина меньше периода. Контроль должен обнаружить несовпадение отсчёта. После возврата исходной границы снова должны пройти 2 720 сравнений сигналов. Сверьте журнал `changed.log` и два журнала `original.log`, `restored.log` с отчётом `report.json`. Автоматическая проверка формы сигнала не оценивает объяснение причины ошибки и регистрацию класса в NeuroModeler.

В модульном комплекте 0.0.0.20 можно проверить готовый класс через `developer-console` и собрать свой вариант с [отдельными инструментами Linux](../Docs/ResearchPortal/DeveloperTools.md). Различайте номер поставки и значение `applicationLabel` в отчёте. Для проверки регистрации изменённого класса C++20 проведено отдельное [испытание повторной компоновки](Relink/README.md). Его дополнительные файлы остаются во внутреннем архиве.

### Обновление двух проверенных комплектов Full

Используйте два разных тестовых выпуска в порядке возрастания. Выберите отдельный Launcher, проверенный с обоими выпусками. Подготовьте независимо подтверждённые контрольные суммы двух архивов, двух индексов и клиента. Укажите новую личную папку `TRIAL` за пределами исходного дерева. Проверка не затрагивает прежнюю установку пользователя.

~~~bash
python3 -B Packaging/accept_upgrade.py --target "$TARGET" \
  --previous "$FIRST" --previous-sha256 "$FIRST_SHA" --previous-approved "$FIRST_PIN" \
  --full "$SECOND" --full-sha256 "$SECOND_SHA" --approved "$SECOND_PIN" \
  --launcher "$LAUNCHER" --launcher-sha256 "$LAUNCHER_SHA" --out "$TRIAL" --remove
~~~

Сценарий устанавливает базу, добавляет Developer и имитирует неполное получение следующего комплекта на отдельной копии. Вторую попытку обновления он начинает только после появления файла сигнала нового расчёта Fig5. Требуются отказ из-за занятости, сохранение активной версии и продолжение сеанса. Если сеанс успел завершиться до получения отказа, проверка считается незавершённой.

Затем сценарий обновляет установку, откатывает её и повторно активирует проверенную версию. После каждой операции сверяются порядок версий, установленные файлы и реально запущенные консоли. Четыре серии Fig5 и учебного сигнала проходят численную проверку и побайтное сопоставление внутри одной системы. Параметр `--remove` включает удаление тестовой установки и проверку сохранности 33 личных файлов. Сценарий не проверяет миграцию прежнего установщика, открытую вкладку и несохранённую схему.

Для перехода с Actual Installer 1.2.4.2 предусмотрена [проверка переноса копий проектов](Installer/Migration.md). Она выполняется отдельно, поскольку исходный архив не входит в набор тестов.

### Проверка двух установок в локальной сети

[Испытание двух комплектов Full](Network.md) связывает рабочее место с выделенным сервером, останавливает тестовую службу и сверяет расчёт с независимым повтором на клиенте.

### Регрессия и открытые вопросы

~~~bash
python3 -B -m unittest discover -s Packaging -p 'test_*.py' -v
~~~

В Windows используйте `& $py -B -X utf8 -m unittest discover -s Packaging -p 'test_*.py' -v`. Проверка 28 групп подготовки дополнена четырьмя проверками выбора программы запуска, порядка выпусков, входов и ожидаемого сигнала для установки Full и четырьмя проверками переноса примеров из старой поставки. Среди отрицательных примеров есть подмена файла уведомлений между сверкой и копированием, неверный Launcher, замена перевода строки без собственного совпадающего хеша и расхождение другого исходного файла.

Генератор уведомлений собирает исходные тексты из выбранного окружения. В Windows это сообщения из заголовков Qt, файлы copyright пакетов vcpkg, общие тексты GNU и ссылка из Redist.txt. В Linux используются тексты copyright пакетов и common-licenses. Для каждой папки сохраняется происхождение и SHA-256 каждого прочитанного текста. Полученный перечень явно помечен как неполный. Для выпуска остаются проверка прав и полноты уведомлений, исходников встроенных библиотек и ресурсов, средств графического вывода, состава зависимостей на чистой системе и отдельные проверки установки и первого запуска. Для включённой копии mermaid.min.js следует установить происхождение сопровождающего файла mermaid.min.js.LICENSE.txt.

Локальные планы требуют `--local-test`, все десять проверок выпуска в них имеют значение null. Свидетельства выпуска к такому плану не принимаются. Режим выпуска отклоняет номер серии 0.0.0.N, локальные уведомления и самостоятельное совмещение двух экспортов. Для выпуска требуются отдельные проверенные версии исходников и подмодулей, полный комплект согласованных уведомлений и свидетельства по каждой проверке. Пробная сборка не публикуется.

### Отдельная процедура выпуска

Проводится только по отдельному решению. Обычная подготовка не принимает тестовый план. Для выпуска используйте реальные номера и новую пару сборок. В отдельную папку `identity` положите утверждённый `versions.json` с полями `version` и `revisions`. Второе поле является объектом с восемью ключами.

* `Nmsdk` обозначает ревизию основного дерева.
* `Bin` и `Rdk` обозначают ревизии этих подмодулей.
* `Nmsdk-MotionControlLib`, `Nmsdk-PulseLib`, `Rdk-BasicLib`, `Rdk-CvBasicLib`, `Rdk-HardwareLib` обозначают пять подключённых библиотек.

Для каждого ключа требуется полный идентификатор редакции из 40 или 64 строчных шестнадцатеричных цифр. Источник идентификаторов — проверенный протокол выпуска после фиксации исходников и подмодулей, без незарегистрированных локальных изменений. Проверка перечня читает `.gitmodules` и контролирует все семь каталогов, отсутствие вложенных подмодулей, состав отобранных ресурсов и кода. Сама она не получает историю управления версиями и не доказывает тождество всего исходного дерева названной ревизии. Это отдельное обязательное свидетельство сборки. Файлы идентификации всегда создаются снаружи исходников и не включаются в собственную контрольную сумму.

Вызовите `release.py --source SRC --version VERSION --identity IDENTITY --create`. Новый файл `SourceVersion.json` в дополнении содержит номер выпуска, восемь идентификаторов и отпечатки утверждённых материалов. Он не содержит путей, адресов исходных репозиториев и учётных записей. Сам `sourceRelease` рассчитывается по компактному отсортированному JSON с одним LF до добавления этого поля. В расчёт не входят архивы, установщик, будущий план и сам файл результата. Отдельная пара контрольных сумм частей в индексе связывает Developer именно с выбранным ядром.

Далее повторите `template` без `--local-test` с действительной версией. Для каждого имени в `checks` требуется подписанное ответственным решение по отдельному отчёту. Сохраните байты отчёта как `<имя>.report` и объект `<имя>.json` с полями `check`, `accepted=true`, `binding` и `reportSha256`. Поле `binding` — контрольная сумма канонического плана без `checks`, напечатанная при подготовке. В `checks` внесите SHA-256 соответствующих файлов решений. Любая замена исходников, программы, библиотеки, номера версии или цели установки потребует новой сверки. Сравнение SHA-256 не решает вопрос доверия к источнику утверждения. Для `build`, `verify` и `tree` передайте `--evidence` с отдельной папкой решений и `--approved-sha256` с внешним отпечатком утверждённого плана.

Утверждённый индекс носителя появляется только после сборки и проверки. В `Store.approved` и `Source.pin` передавайте независимо подтверждённую сумму именно `layout.json`, а не плана или архива. Так отсутствует циклическая зависимость от контрольной суммы самого установщика. В `Source.expanded` нужен один распакованный носитель с точным составом. Для Lite в `Source.acquire` передаются проверенный относительный ключ `payload/base.zip` или `payload/developer.zip`, размер и SHA-256 объекта. Разрешённые адреса получения задаются отдельно. Каталог результатов сборщика содержит пять файлов и целиком в `Source.expanded` не передаётся.

ZIP создаётся без сжатия, без ZIP64, с фиксированной датой и упорядоченными записями. Проверяются точные байты, чтение каждого члена и повторное получение исходного потока данных. Для воспроизводимости закрепите версию интерпретатора и одинаковые фактические входы, включая переводы строк. Лимит одного файла 512 МиБ. Каждая часть должна занимать не более 2 147 483 647 байтов, для внешнего ZIP также действует предел используемой реализации без ZIP64. Для большего объёма потребуется согласованная смена формата.

### Проверка имён каталогов сборки

Соберите цели `PublicImages` и `PublicRegistryProbe` в отдельном каталоге Release каждого открытого профиля. Запустите `ctest --test-dir <каталог> -C Release -R "^PublicProfile[.]" --no-tests=error --output-on-failure`. Тест `PublicProfile.Paths` проверяет объектные файлы в каталогах целей CMake, статические библиотеки из `lib/Release`, программы профиля и контрольную программу. Для сохранения ведомости возьмите команду теста из `ctest -N -V` и добавьте аргумент `--report` с именем нового файла за пределами сборки.

[Проверка](../Scripts/Distribution/check_build_paths.py) ищет заданные абсолютные пути в байтах файлов. При совпадении она возвращает ошибку, а в ведомости указывает категорию пути и относительное имя файла. В списке есть корни исходного дерева и сборки. На Windows добавляются известные каталоги заголовков зависимостей. При смене среды уточните этот перечень. Отдельно проверяйте сторонние библиотеки, символы отладки, архивы и произвольные строковые константы с другими путями.

## EN

For a new distribution, verify the same source archive and each extracted file on both build hosts. Set `NMSDK_RELEASE_VERSION` at configure and build time. Configure all five builds with `-DCMAKE_PROJECT_INCLUDE=<absolute path to cmake/DistributionIdentity.cmake>` and `-DNMSDK_DISTRIBUTION_SHA256=<lowercase archive SHA-256>`. Use [distribution_identity.py](distribution_identity.py) to verify all 14 programs without executing them. Keep independent source and build records. Pass that same digest to `packages.py` with `--snapshot-sha256` for every operation on actual binaries. The tool checks the embedded program, edition, version and source digest before creating or verifying packages.

Use the [installer test selection guide](../Docs/ResearchPortal/InstallationChecks.md) before running package trials.

### Component trial

The [desktop comparison](accept_components.py) requires a pinned standalone medium, a reviewed schema 3 setup binary and its independent SHA-256. Use the command under [Проверка смены состава](#проверка-смены-состава) with a new working directory and a short, existing private scratch path. Only the original desktop programs are installed. The other components are inert fixtures. The script runs MC-Muscles 01 before and after the switch to console only and after rollback. It is not a release builder.

### Standalone desktop trial

For new local builds, [standalone_snapshot.py](standalone_snapshot.py) takes the four stamped programs, the checked build report and source archive with their independent digests, and the platform-specific 0.0.0.20 Standalone archive for runtime dependencies. It packages the reviewed desktop resources with the two separately pinned MC-Muscles projects, checks all 340 project paths and writes the Linux startup inventory and permissions directly into the tar archive. This step does not run an installer. The following procedure documents the earlier schema conversion.

Use the [Windows and Linux commands](#standalonezip) from the source root, one step at a time. The only approved inputs for this local trial are the pinned Windows 0.0.0.9 and Linux 0.0.0.7 Full archives. Supply absolute paths to Full, the new native setup with embedded launch support and two new directories outside the source tree. Use an existing private parent for the test workspace. On Windows set `$py` to the interpreter's absolute path. Verify the setup SHA-256 independently before building.

`--inspect-only` checks the original medium and selected inputs without writing a package. Both MC-Muscles projects are now mandatory. Older calls with `--include-muscles` still work. The [approved set](../Docs/ResearchPortal/ExampleSet.md) contains 340 project paths. MC0-RCN stays in the repository only. The builder preserves the application version and writes `Standalone.zip` and its schema 2 `layout.json`. Independently confirm the new archive, layout and setup hashes before running [accept_standalone.py](accept_standalone.py) on the target system.

This test requires the two added examples. It runs the extracted installer with `--mode standalone`, verifies installed files and six unavailable roles, then runs the two copies via `--launch console`. It checks start and pause events for MC-M-00 and 800 samples for MC-M-01. Success writes `verified.json` after removal and data preservation checks. The remaining projects are inventory entries. The test does not qualify the GUI or a clean OS. This trial has **no release approval**. See [scope and evidence](../Docs/ResearchPortal/Standalone.md).

### Other package checks

[Internal SDK media](Relink/SDK/README.md) include a CMake exercise for rebuilding the example in private working directories. See the [exercise instructions](Relink/SDK/Exercise.md).

[Two-host testing](Network.md) uses pinned Full media, a temporary compute service and a fresh local control calculation.

After building both public Release profiles and the registry probe, run the full `PublicProfile` test suite. To save a new audit, use the `PublicProfile.Paths` command from verbose CTest discovery with an extra `--report` argument. The scan covers selected roots in project objects, static libraries, programs and the probe. Review third-party binaries, debug records, other absolute strings and packaged media separately.

For schema 3, use the original media layout and its independent digest. See the [separate Linux C++20 tools](../Docs/ResearchPortal/DeveloperTools.md). With the C++17 compiler and CMake tools on PATH, run the [exercise check](accept_course.py) above on a verified Developer sample. The test introduces a one-tick change in a separate copy and checks that the original and restored versions pass. The [private C++20 exercise](Relink/README.md) records separate registration and Linux transfer trials with extra linker inputs.

For a local Windows MSVC 14.44 trial, use `--vc143` for runtime input review, staging and every local package command. The [pinned inventory](VC143.json) covers Boost 1.92 and CRT 14.44.35211.0. Dependency checks read the selected inventory from the runtime lock. For independent Windows builds use `--local-test --export-version version09 --export-records <folder>` with plans and packages. Include `license.txt` in both source inventories. Only for legacy exports without a licence file, supply it in the records folder. Each version folder must pin the whole source export and its own five or six executables. These options confer no release approval.

For the optional Core 22 revision 3177 trial, use `linux-x64-qt6`. Add `--core22` to `runtime_inputs.py` for review, notices and staging, and to `packages.py` for template, build, verify and tree with `--local-test`. The runtime check reads the pinned selection from the lock file. The [inventory](Core22.json) adds 46 libraries for the applications and eight for the portal per edition. See the [Full trial companion](LinuxFull/README.md) for bootstrap dependencies. The [desktop profile](LinuxFull/Desktop.md) needs a separate local X11 display.

See [Setup](Installer/README.md) and [Launcher](Launcher/README.md) for user instructions. Use separate standard and Developer Release builds with `NMSDK_PUBLIC_PROFILE=ON`, `NMSDK_PUBLIC_TESTS=ON` and `NMSDK_PORTAL_NETWORK=ON`. The trials above use `--local-test` and a reserved four-part version. Review runtime inputs, verify their origin and lock the exact plan before building. Run `verify` against the generated media. Supply the Full archive and index hashes independently to `accept_full.py`. Choose `--embedded` to test the setup executable in the archive, or provide the standalone launcher and its independent hash. Use a new absolute test folder outside the source tree. Its optional `--remove` step checks that uninstall preserves the calculated results. Use `accept_upgrade.py` with two increasing Full test versions and an independently pinned standalone launcher to check busy refusal, rollback, repeat activation and data preservation. Trials do not authorize a release or prove that the operating system is clean.
