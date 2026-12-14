# Сборка и повторение опытов

## Исходники

Используется ветка work/nm-education каждого из четырёх репозиториев. Идентификаторы подмодулей закреплены в основном репозитории. В исследовательской копии комплекта они продублированы в Revisions.csv внутри Source.zip. Этот архив содержит изменённые исходники и конфигурации с первого этапа. Для сборки требуется полное дерево Nmsdk с зависимостями. Готовые программы, библиотеки сторонних проектов и установщик в комплект не входят.

| Часть | Изменение |
|---|---|
| Rdk | Вещественные и целые значения XML, точность матриц, обработка ошибки в массиве, инвалидация кэша, [проверка фрагментов до замены значений](../Branch-History/XML-RU.md), чтение свойств встроенных компонентов, остановка расчёта, регрессионные проверки |
| Nmsdk-PulseLib | Article2022, NArticleNeuron, прототипы 2015 и 2022, независимые каналы на общей сетке, нелинейный режим N01, инициализация дочерних звеньев, постоянные времени и вход генератора, выходные матрицы непрерывных моделей |
| Bin | Семнадцать проектов в Configs/SpikeSamples/NM-Neurons/ModelComparison, русские описания свойств компонентов. Спорные старые конфигурации сохранены |
| Nmsdk | Отдельно включаемая диагностика NeuroModelerConsole, сценарии в Scripts/Education/Comparison, протоколы и результаты |

## Сборка

Рабочая платформа — Windows x64, Visual Studio 18 Community, Ninja, Qt 5.15.2, Release, локальные пакеты vcpkg и GTest. Используется подготовленная среда vcvars64. Пути к Qt, toolchain и уже установленным библиотекам должны соответствовать локальной конфигурации SDK. При повторении выбирайте новый каталог сборки в своём дереве. Параметры основной проверки приведены ниже.

```powershell
cmake -S . -B .lab/repeat-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DBUILD_SHARED_LIBS=OFF -DRDK_LLM_BUILD_EMBEDDED=OFF -DNMSDK_USE_WEBENGINE=OFF -DNMSDK_EDUCATION_TEST=OFF -DNO_MOTION_CONTROL=OFF -DNMSDK_BUILD_PARALLEL_JOBS=4 -DCMAKE_AUTOGEN_PARALLEL=1
cmake --build .lab/repeat-build -j 4 --target Test_MatrixNodeTextFormat Test_UProperty_DirectUpdateVisibility NeuroModelerConsole NeuroModeler
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\article.obj /Fe.lab\article.exe Libraries\Nmsdk-PulseLib\Tests\ArticleReference.cpp
.lab\article.exe
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\stationary.obj /Fe.lab\stationary.exe Scripts\Education\Comparison\stationary.cpp
.lab\stationary.exe
```

Перенесите программы из runtime/Release с зависимостями и платформенными расширениями Qt в отдельную копию Bin/Platform/Win, сохранив относительное положение каталогов ClDesc и Configs. Для автономного Qt требуется также модуль offscreen. Обе программы Test запускаются по очереди из этого каталога. Нельзя использовать общий рабочий Bin для пересохранения исследуемых проектов. Неполная регистрация способна приводить к потере части схемы.

Для регистрации состояний и снимков нужен второй каталог сборки с NMSDK_EDUCATION_TEST=ON. Эта конфигурация включает дополнительные входы в main.cpp. В основной сборке они исключены препроцессором. Для подготовки поставки следует использовать вариант OFF, проверить состав зарегистрированных имён и описаний, прогнать регрессии, проверить наличие Qt и локализованных ресурсов. Сборку установщика не проводили.

## Повторение численного опыта

Из корня SDK используется Python 3 с numpy, lxml и psutil. Сначала сохраните исходный отчёт. Команды report, postprocess, registry, catalog и evidence создают таблицы в Docs/Audit/Neuron-Models-Comparison. Для прямого повторения используйте отдельную исследовательскую копию. Серии выполняются последовательно. Рабочие каталоги с verified.json повторно не рассчитываются, поэтому для независимого повторения нужен новый путь. Контроль старых проектов требует комплекта Bin с первым этапом исследования.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:QT_QPA_PLATFORM='offscreen'
$env:NM_CONSOLE=(Resolve-Path .lab/production/Bin/Platform/Win/NeuroModelerConsole.exe).Path
$s='Scripts/Education/Comparison'
python "$s/campaign.py" run .lab/repeat
python "$s/compatibility.py" verify_grid .lab/repeat
python "$s/compatibility.py" legacy .lab/repeat
python "$s/campaign.py" report .lab/repeat
python "$s/reflex.py" .lab/repeat-network
python "$s/postprocess.py" .lab/repeat
python "$s/evidence.py"
$env:NM_CONSOLE=(Resolve-Path .lab/diagnostics/Bin/Platform/Win/NeuroModelerConsole.exe).Path
python "$s/lifecycle.py" probe .lab/repeat-probe
python "$s/lifecycle.py" screens .lab/repeat-screens
python "$s/registry.py" .lab/repeat-registry
python "$s/catalog.py"
```

Сценарий registry.py последовательно создаёт по одному экземпляру отобранных классов и сверяет версию консоли для всех записей. Сценарий catalog.py использует проверенные таблицы публикаций, уравнений, параметров и соответствия в составе комплекта. Файл experiments.json поставляется готовым. campaign.py design восстанавливает матрицу, затем catalog.py добавляет значения по умолчанию. Срез Before-Init получен до исправления инициализации и используется только для сравнения. rescale.py перечитывает сохранённые журналы того среза. Повторный запуск исправленного кода не создаст исторические данные. В каждом каталоге основной серии хранятся модель, файл параметров, описание наблюдений, настройки проекта, журнал консоли и временные ряды. В отчёт включён один экземпляр каждой пары одинаковых рядов и контрольные суммы обоих повторов. Время в третьем столбце выхода эталонного нейрона отсчитывается от начала текущего такта.

## MATLAB и передача

В [памятке MATLAB](MATLAB/README-RU.md) описан запуск на копии исходников NeuroMatlab. Для статической проверки используются sources.py с путём к распакованному дереву и simulink.py без параметров. Для прямых запусков используйте matlab_results.py, matlab2022.py и matlab_audit.py по инструкции. Входные модели и зарегистрированные временные ряды хранятся раздельно.

Сценарий package.py принимает путь к ещё не существующему каталогу. Он сверяет имена веток, фиксирует идентификаторы репозиториев, проверяет контрольные суммы входных схем, целостность ZIP и совпадение копий отчётов с оригиналами. Контрольный файл SHA256SUMS.txt относится к переданным файлам. Старый раздел CSNM-2022 сохранён в прежнем виде и содержит прежнее представление величин. Для текущих расчётов используется исключительно шкала, заданная в новом отчёте.

## Повторение серии N02, N03, N05

Из корня SDK при доступных Python, NumPy, lxml и psutil выполните следующие команды последовательно. Абсолютные пути к двум собранным консольным программам предварительно задаются в переменных среды NM_PRODUCTION и NM_RESEARCH. Рядом с исследовательской консолью должна находиться соответствующая графическая программа. Каталоги рабочих копий должны быть новыми.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:QT_QPA_PLATFORM='offscreen'
$sc='Scripts/Education/Comparison'
python "$sc/historical.py" design
python "$sc/legacy_networks.py" design
python "$sc/legacy_topology.py" .lab/mat
$env:NM_CONSOLE=$env:NM_PRODUCTION
python "$sc/replay_legacy.py" .lab/check-old
$env:NM_CAPTURE='production'
python "$sc/historical.py" run .lab/size-stock
$env:NM_CONSOLE=$env:NM_RESEARCH
$env:NM_CAPTURE='buffered'
python "$sc/historical.py" run .lab/size-observer
python "$sc/historical.py" report .lab/size-observer .lab/size-stock
python "$sc/legacy_networks.py" .lab/networks
python "$sc/legacy_results.py"
python "$sc/legacy_gui.py" .lab/gui-legacy
```

Первая программа собрана с NMSDK_EDUCATION_TEST=OFF. Вторая собрана с NMSDK_EDUCATION_TEST=ON. Дополнительно к пошаговому расчёту исследовательская консоль поддерживает NMSDK_EDUCATION_TRACE. При выборе этого способа buffered.py переводит стандартный регистратор в ручной режим на частной копии и записывает соответствующие выходы в один файл после каждой итерации. Основная программа не включает этот код. В контрольных проектах для пяти размеров тела все численные сигналы за два повтора при 2 кГц совпали с обычной консолью. Время штатного регистратора соответствует началу интервала. Время отдельного наблюдателя относится к концу. Проверяется равенство соседних абсолютных меток, а также всех относительных времён и значений на том же номере шага.

Набор ArticleReference.cpp содержит 50 проверок. Для геометрии диаграмм используется link_path_test.cpp. Пример для среды Visual Studio с путём к Qt 5.15.2 в QTDIR приведён ниже.

```powershell
cl /nologo /EHsc /MD /std:c++20 /utf-8 /O2 "/I$env:QTDIR/include" "/I$env:QTDIR/include/QtCore" "/I$env:QTDIR/include/QtGui" /Fo.lab/links.obj /Fe.lab/links.exe Scripts/Education/Comparison/link_path_test.cpp /link "/LIBPATH:$env:QTDIR/lib" Qt5Core.lib Qt5Gui.lib
$env:PATH="$env:QTDIR/bin;$env:PATH"
.lab/links.exe
```

Восемь проверок охватывают обратные направления, разное расположение блоков и сохранение исходной кривой для временной и прямой линий. Обновлённая отрисовка входит в Rdk. PulseLib содержит раздельные параметры N03 и N05 и переключатель отсечения проводимости. Bin содержит соответствующие описания и интерактивные проекты. Версия установщика не формировалась.

## Комплект прямых расчётов

Новая регистрация NArticleNeuronN01 воспроизводит ранний вариант. Штатные NPulseChannelV01 и NPulseChannelZeroStart заданы отдельными классами. Компонент NArticleNeuron получил выход GeneratorTrace и параметр ZeroInitialChannels. В Bin добавлены русские описания и интерактивный проект N01Branch. Параметры ранее выпущенных примеров сохранены.

После [пакетного запуска](MATLAB/README-RU.md) и формирования таблиц укажите двенадцать каталогов серий дополнительными аргументами package.py. В примере переменная $run задаёт каталог расчёта, $out — новый каталог комплекта.

```powershell
python Scripts/Education/Comparison/package.py $out "$run/baseline1" "$run/legacy1" "$run/primary1" "$run/fixed1" "$run/paper2" "$run/n02tol" "$run/n03tol" "$run/n05tol" "$run/n05fine" "$run/ceur2015" "$run/oldlong" "$run/newlong"
python Scripts/Education/Comparison/verify_direct_package.py $out
```

Source.zip содержит исходники, изменённые с исходной ревизии исследования. NeuroMatlab-inputs.zip содержит все отслеживаемые файлы авторского репозитория и отметку о ревизии. Simulink-runs.zip содержит исходные MAT, численные CSV и отдельную модель Paper2022.slx. Перед открытием этой модели загрузите NeuroModelerLibrary.mdl из соответствующего клона. Первый архив прямых расчётов содержит 88 каталогов результатов, по два повтора каждой из 44 серий. В расширенном комплекте с N02 находятся ещё восемь каталогов для четырёх контрольных серий, всего 96. С тремя уточнениями N03 число запусков достигает 102, в архиве проверяются 9690 файлов численных сигналов. Восемь дополнительных серий N05 и двенадцать серий исторической версии NeuroMatlab дают ещё 40 запусков. После них добавлены шесть серий продолжительностью 14,5 с. После четырёх уточнений N02 получено 162 запуска и 10 158 файлов численных сигналов. Архив NeuroMatlab-2015-inputs.zip хранит все 33 файла из версии 857280b. Перед расчётом подготовьте историческую копию по инструкции MATLAB. Для каждого каталога с серией package.py принимает журнал с таким же именем и расширением .log, если файл имеется. В новом комплекте также предусмотрены два проекта N02Rate и N02Tree и ModelVariant = 3 у NArticleNeuron. Предварительные копии контрольных серий исключены. Для просмотра локальных ссылок на исходники из отчётов в копии потребуется полное дерево Nmsdk. Установщик не формируется.

## Составная модель с уточнением момента переключения

При сборке PulseLib регистрируются четыре дополнительных класса из NPulseMidpoint.h. Проект CSNMMethods и русские описания классов находятся в Bin. Для [новых серий](Midpoint-RU.md) применяется тот же порядок раздельной сборки с NMSDK_EDUCATION_TEST=ON для экспериментов и OFF для штатных приложений. После расчёта режим OFF восстановлен. Проект прошёл проверку загрузки, расчёта и повторного сохранения с проверкой 31 типа объектов и 81 значения. Состав входных и выходных архивов MATLAB не меняется.

## Классы с явной длиной дендритов

В PulseLib добавлены NPNeuron1x4Dendrites и NPNeuron4x4Dendrites. Для Bin добавлены русские описания обоих классов. Шесть проверочных проектов лежат в [Results/DendritePresets](Results/DendritePresets). Имена legacy, explicit и vector обозначают соответственно прежнюю регистрацию, её экземпляр с явно заданным вектором и новую регистрацию. Сжатые файлы txt.gz содержат исходные отсчёты. В приложении открывается project.ini.

В переменных $diag и $prod укажите полные пути к двум версиям консоли, в $gui — к редактору с включённой диагностикой. Для контрольного сопоставления прежних классов в истории Nmsdk требуется ревизия 8f2ff859df. Сценарий читает три таблицы посредством git show.

```powershell
$s='Scripts/Education/Comparison'
$env:NM_CONSOLE=$diag
python "$s/registry.py" .lab/check-registry
python "$s/catalog.py"
python "$s/dendrite_presets.py" .lab/check-dendrites export
$env:NM_CONSOLE=$prod
python "$s/dendrite_presets.py" .lab/check-dendrites
python "$s/replay_legacy.py" .lab/check-old-projects
$env:NM_CONSOLE=$gui
python "$s/dendrite_presets.py" .lab/check-dendrite-gui gui
```

Отдельный режим диагностики экспортирует собранный экземпляр через UNet, штатная консоль выполняет расчёт и сохранение. Установщик не создавался.

## Самостоятельная активность N02

Полный сценарий MATLAB загружает библиотеку из копии клона и создаёт каталоги baseline1 и n02special внутри каталога прямых расчётов. Передайте этот родительский каталог вместо .lab/mw. Далее используйте разные каталоги для каждой группы. Переменная $gui указывает на редактор с поддержкой снимков.

```powershell
$s='Scripts/Education/Comparison'
$env:NM_CONSOLE=$diag
python "$s/pacemaker.py" design
python "$s/pacemaker.py" automatic .lab/auto-repeat
python "$s/pacemaker.py" .lab/manual-repeat
python "$s/pacemaker.py" additive .lab/sum-repeat
python "$s/pacemaker_results.py" .lab/mw
python "$s/pacemaker_figure.py"
python "$s/inertia_regression.py" .lab/s4-repeat
$env:NM_CONSOLE=$prod
$env:NM_CAPTURE_GUI=$gui
python "$s/legacy_gui.py" .lab/ui-repeat N02Pace
python "$s/pacemaker_release.py" .lab/normal-repeat
```

В архив прямых расчётов включите также каталог n02special. Пересобираются PulseLib, NeuroModeler и NeuroModelerConsole. В Bin обновлены четыре описания свойств на русском языке и добавлен проект N02Pace. Правила регистрации прежних классов сохранены.

## Взаимные связи N02

Для связанной пары необходимо сохранить порядок вычислений и длительность входа. Программа special_masks.py сверяет значения для N02Pace и OscillationSystem с клоном NeuroMatlab. Для двух связанных пар используется последовательный расчёт. На частоте 128 кГц файлы диагностики занимают около 134 МБ на один запуск.

```powershell
$env:NM_CONSOLE=$diag
python "$s/oscillation.py" design
python "$s/special_masks.py"
python "$s/oscillation.py" .lab/pairs-repeat
python "$s/oscillation_results.py" .lab/mw
python "$s/oscillation_timing.py" .lab/mw
```

Сценарий создания проектов для редактора запускается после формирования Oscillation.json. В каждой паре сохранён порядок вычисления блоков. Результат включает проверенные исходные копии в Inputs и снимки после открытия.

```powershell
$env:NM_CONSOLE=$prod
$env:NM_CAPTURE_GUI=$gui
python "$s/legacy_gui.py" .lab/pair-ui N02Six N02Long
```

## Электрические связи и составная мембрана

Для последних двух схем используются каталоги baseline1 и n02special из того же пакета прямых запусков MATLAB. В PulseLib добавлены два варианта NArticleNeuron, сохранены ранее зарегистрированные классы и значения по умолчанию. В Bin добавлены N02Multi, N02Electric и N02Inputs, обновлены описания четырёх регистраций NArticleNeuron.

```powershell
$env:NM_CONSOLE=$diag
python "$s/coupling.py" design
python "$s/coupling_sources.py"
python "$s/coupling.py" .lab/coupling-repeat
python "$s/coupling_results.py" .lab/mw
$env:NM_CONSOLE=$prod
$env:NM_CAPTURE_GUI=$gui
python "$s/legacy_gui.py" .lab/coupling-ui-repeat N02Multi N02Electric N02Inputs
```

Сборка исследовательского пакета производится по приведённым выше правилам. Файлы установщика в него не включаются.

## Проверка параметров зарегистрированных классов

Укажите путь к диагностической консоли, собранной с `NMSDK_EDUCATION_TEST=ON`, в переменной `$research`, а путь к обычной консоли с отключённой диагностикой в `$prod`. Для каждой сборки используйте отдельную копию полного окружения выполнения. Команды запускаются последовательно из корня Nmsdk. Результаты пишутся в новые каталоги, таблицы формируются в `Parameters` и `Native-PulseLib`. Для сравнения нужна существующая таблица `Factory-Lifecycle.csv`.

```powershell
$s = 'Scripts/Education/Comparison'
$env:NM_CONSOLE = $research
python "$s/registry_lifecycle.py" .lab/repeat-lifecycle
python "$s/lifecycle_controls.py" .lab/repeat-lifecycle .lab/repeat-overrides
$env:NM_CONSOLE = $prod
python "$s/continuous_zone.py" .lab/repeat-lifecycle .lab/repeat-zones
python "$s/replay_legacy.py" .lab/repeat-2022-lifecycle
```

В [описании проверки](Parameters/Lifecycle-RU.md) указаны условия сопоставления и источник различий в первом отсчёте.

## Перепроверка времён импульсов

Для [опыта с пятью версиями](Results/PulseEvents/README-RU.md) использовались четыре файла реализации `NPulseGenerator.cpp`, `NPulseGeneratorMulti.cpp`, `NPulseLTZone.cpp`, `NPulseLTZoneCommon.cpp` в одном окружении Rdk и Nmsdk. Исходники исторических версий извлекаются из изолированного хранилища Git. Для Current нужен коммит `eec3ad82` из подмодуля. В итоговой версии дополнительно используется общий заголовок `NPulseEventHistory.h`.

Команды ниже рассчитаны на подготовленную сборку с полным набором библиотек. Для каждого варианта копируйте собранную консоль в отдельную папку соответствующего профиля с зависимостями. Переменная `$research` должна указывать на эту копию. При первом запуске каталог `.lab/eventStudy` должен отсутствовать. Параметр CMake для исторических файлов применяется только в исследовательской сборке.

```powershell
$s = 'Scripts/Education/Comparison'
python "$s/pulse_events.py" .lab/history/Nmsdk-PulseLib.git prepare
$load = (Resolve-Path "$s/events.cmake").Path
```

Для каждого из вариантов Base, Partial, Parallel и Current нужно последовательно задать имя, собрать консоль и выполнить три опыта. В примере указана первая версия.

```powershell
$env:EVENTS_PROFILE = 'Base'
cmake -S . -B .lab/repeat-build -DNMSDK_EDUCATION_TEST=ON "-DCMAKE_PROJECT_INCLUDE:FILEPATH=$load"
cmake --build .lab/repeat-build -j 4 --target NeuroModelerConsole
$env:NM_CONSOLE = $research
foreach ($suffix in '', 'Short', 'IzhShort') {
    python "$s/pulse_events.py" .lab/repeat-events "$env:EVENTS_PROFILE$suffix"
}
```

Для Final следует убрать подстановку исходников и собрать обычные компоненты с диагностикой. После повторения трёх опытов `report` проверяет сырые данные и создаёт таблицы. Для штатной сборки отключите диагностику.

```powershell
cmake -S . -B .lab/repeat-build -U CMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=ON
cmake --build .lab/repeat-build -j 4 --target NeuroModelerConsole
$env:NM_CONSOLE = $research
foreach ($suffix in '', 'Short', 'IzhShort') {
    python "$s/pulse_events.py" .lab/repeat-events "Final$suffix"
}
python "$s/pulse_events.py" .lab/repeat-events report
cmake -S . -B .lab/repeat-build -DNMSDK_EDUCATION_TEST=OFF
cmake --build .lab/repeat-build -j 4 --target NeuroModelerConsole NeuroModeler
```

## Порядок расчёта

Методы перемещения Rdk проверяются в окружении разработчика Visual Studio командой `python Scripts/Education/Comparison/component_moves.py`. Для сравнения версий потребуются локальные архивы `.lab/history/Rdk.git` и `.lab/history/Nmsdk-PulseLib.git` с указанными в отчёте ревизиями. Варианты Base, Keep, Index и Start собираются с подстановкой исходного файла в отдельной сборке. Идентификатор Final обозначает сборку из текущих исходников без подстановки. Переменная `$researchGui` указывает на графическую программу из этой же диагностической сборки, `$profiles` сопоставляет профилям пути к отдельным копиям собранных консолей с библиотеками.

```powershell
$s = 'Scripts/Education/Comparison'
python "$s/neuron_order.py" prepare
foreach ($key in 'Base','Keep','Index','Start') {
    $env:ORDER_PROFILE = $key
    cmake -S . -B .lab/repeat-build -DNMSDK_EDUCATION_TEST=ON "-DCMAKE_PROJECT_INCLUDE=$((Resolve-Path "$s/order.cmake").Path.Replace('\','/'))"
    cmake --build .lab/repeat-build -j 4 --target NeuroModelerConsole
    Copy-Item .lab/repeat-build/runtime/Release/NeuroModelerConsole.exe $profiles[$key]
    $env:NM_CONSOLE = $profiles[$key]
    python "$s/neuron_order.py" .lab/repeat-order $key
}
cmake -S . -B .lab/repeat-build -U CMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=ON
cmake --build .lab/repeat-build -j 4 --target NeuroModelerConsole NeuroModeler
Copy-Item .lab/repeat-build/runtime/Release/NeuroModelerConsole.exe $research
Copy-Item .lab/repeat-build/runtime/Release/NeuroModeler.exe $researchGui
$env:NM_CONSOLE = $research
$env:NM_CAPTURE_GUI = $researchGui
python "$s/neuron_order.py" .lab/repeat-order Final
python "$s/neuron_order.py" .lab/repeat-order report
python "$s/order_replay.py" .lab/repeat-order-models .lab/mw
python "$s/order_replay.py" report .lab/mw
python "$s/order_gui.py" .lab/repeat-order-gui
python "$s/order_projects.py" scan
```

Данные Simulink читаются из `baseline1` и `n02special` внутри `.lab/mw`. Папку `.lab/neuronOrder` сценарий prepare создаёт один раз. Для повторного исследования используйте чистую рабочую копию. Сборку для обычного применения выполняйте с `NMSDK_EDUCATION_TEST=OFF` и без `CMAKE_PROJECT_INCLUDE`. Установщик в этих шагах не создаётся.

## Нелинейный механизм N01

В обычной сборке оставьте NMSDK_EDUCATION_TEST выключенным. Для записи внутренних рядов и снимков нужна отдельная сборка с этой опцией. В PowerShell укажите NM_CONSOLE и NM_CAPTURE_GUI для диагностической сборки, путь к Scripts/Education/Comparison положите в $s. В каталоге .lab/mw должны находиться baseline1 и n01tol из пакетного запуска MATLAB. Оба используют библиотеку NeuroModelerLibrary.mdl из полного клона, загруженную до схем. Компилятор cl вызывается из консоли разработчика, из корня Nmsdk.

~~~powershell
cl /nologo /std:c++17 /EHsc /O2 /utf-8 "$s/V01ResponseTest.cpp" /Fo.lab/v01-test.obj /Fe.lab/v01-test.exe
& .lab/v01-test.exe
python "$s/n01_nonlinear.py" design
python "$s/n01_nonlinear.py" raw .lab/repeat-v01-raw
python "$s/n01_nonlinear.py" .lab/repeat-v01
python "$s/n01_nonlinear.py" input
python "$s/n01_nonlinear.py" report .lab/mw/baseline1
python "$s/n01_nonlinear.py" tight .lab/mw
python "$s/legacy_gui.py" .lab/repeat-v01-gui N01Nonlinear
~~~

В архив прямых запусков включите также .lab/mw/n01tol. Контрольный режим raw при повторном выполнении пишет все ряды. В комплекте сохранены отдельно только четыре отличающихся ряда, проверка остальных использует суммы Repeat.csv.

## Парная проверка StructTrain

В переменных $before и $after укажите полные пути к обычным сборкам консоли до и после корректировки порядка. Сборки должны использовать закреплённые версии подмодулей, приведённые в [описании проверки](Results/Order/README-RU.md). В $diagnostic укажите каталог со сборками OrderStartConsole.exe, OrderIndexConsole.exe и OrderFinalConsole.exe. Старые программы, как и результаты других экспериментов, не перезаписываются. Команды запускаются последовательно.

~~~powershell
python "$s/order_projects.py" .lab/repeat-selectivity $after Final
python "$s/order_projects.py" report .lab/repeat-selectivity
python "$s/order_controls.py" probe $diagnostic .lab/repeat-probes
python "$s/order_controls.py" compare $before .lab/repeat-paired .lab/repeat-selectivity/Final
python "$s/order_effects.py" .lab/repeat-probes
python "$s/order_effects.py" summary
~~~

Архивные результаты должны оставаться в исходных каталогах Bin. Временные копии для расчёта создаются без SelectivityLog. Сценарий сравнения читает заново полученные журналы.

## Опорное время входного генератора N01

Сценарий clock_events.py читает сохранённые результаты Final, FinalShort и FinalIzhShort предыдущей проверки pulse_events.py. Для сравнения версий подготовьте их консолью до добавления NPulseGeneratorGrid. Каталоги с новыми результатами должны отсутствовать перед первым запуском. Переменные $release и $trace содержат полные пути к обычной и диагностической версиям консоли, собранным с новым классом.

~~~powershell
$env:NM_CONSOLE = $trace
python "$s/clock_events.py" .lab/repeat-grid-events .lab/repeat-events
$env:NM_CONSOLE = $release
python "$s/generator_grid.py" cycles .lab/repeat-grid-saves
$env:NM_CONSOLE = $trace
python "$s/generator_grid.py" .lab/repeat-grid
python "$s/n01_figure.py"
~~~

## Калибровка рисунка 10

Сценарий source_scale.py принимает каталог исходных авторских материалов с подкаталогом Eng. Для повторной обработки расчётов достаточно включённых в комплект таблиц Source-Positions.csv и Source-Scale.csv. Авторские документы в комплект не входят. Новые группы oldhalf и newhalf входят в [полный сценарий MATLAB](MATLAB/README-RU.md). После экспорта передайте каталог с результатами вместо $run.

~~~powershell
python "$s/recurrent_long.py" $run --calibrated
python "$s/library_first.py" $run
~~~

В список каталогов для package.py после n01tol добавьте oldhalf и newhalf. Для объединённого журнала предварительно выполните разделение по группам согласно инструкции MATLAB.

## Рисунок 4 рукописи 2012 года

В список групп package.py после newhalf добавьте n03ratio. Каталог создаётся полным сценарием MATLAB. Для дополнительного расчёта C++ требуется диагностическая сборка с NPulseGeneratorGrid. Для обработки используйте включённые таблицы координат рисунка, прежние массивы Inertia и полные результаты MATLAB в $run. Сценарий n03_source.py нужен только для повторного чтения авторских исходников, он использует Pillow и olefile 0.47.

~~~powershell
$env:NM_CONSOLE = $research
python "$s/n03_ratio.py" .lab/repeat-n03ratio
python "$s/n03_ratio.py" report "$run/n03ratio"
python "$s/n03_figure.py"
python "$s/library_first.py" $run
~~~

Загруженные файлы и 10 388 сигналов 192 запусков проверяются verify_direct_package.py.

## Длительные записи N05

Для расчёта потребуются свободное место под несжатые файлы регистрации и рабочая копия PulseLib. Порядок запуска из корня Nmsdk приведён для x64 Native Tools Command Prompt с доступным cl и PowerShell. Каталог опытов должен быть новым. При наличии подтверждённых повторов recurrent_frame.py сверяет их с настройками и использует повторно. Для повторения прежних контрольных сумм нужен тот же диагностический исполняемый файл. В C++ расчётах этой серии использована PulseLib 8895a5ace0. Сигналы Simulink считываются из проверенных каталогов Direct.

~~~powershell
$env:NM_CONSOLE = $research
$rec = ".lab/repeat-frame"
python "$s/recurrent_frame.py" $rec
python "$s/frame_results.py" $rec
python "$s/frame_states.py" $rec
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\ReplayCell.obj /Fe.lab\ReplayCell.exe "$s/ReplayCell.cpp"
python "$s/replay_cell.py" $rec .lab/ReplayCell.exe
python "$s/frame_figure.py"
~~~

В конец списка аргументов package.py передайте `--frame $rec`. В N05-UNet сохраняется один набор численных массивов на два совпавших повтора для каждого из 30 вариантов и четыре файла реально загруженного проекта. Частота в имени файла указана в герцах. Массив tick содержит индекс такта от нуля, время начала такта равно tick / Hz, время конца (tick + 1) / Hz. Ключи соответствуют именам узлов и свойств в UNet. Архив signal-файлов MATLAB проверяется независимо.

## Обычная сборка после проверки сброса

В комплект включены PulseLib d4ef5c4aea, Bin 25dcae46a и Rdk 35c7ff9753. Для обычной конфигурации после сравнительных сборок с подстановкой исторических файлов используйте -UCMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=OFF. Собраны NeuroModeler и NeuroModelerConsole. Установщик не создавался. Состояние исходников каждого репозитория фиксируется в Revisions.csv внутри Source.zip.

Проверки [обработки массивов NPac](../Branch-History/Arrays-RU.md) и [сброса синапса и постоянного источника](../Branch-History/Reset-RU.md) приведены отдельно. Меняется поведение NPac на ненулевом входе. У старых источников сохранено исходное значение первого такта. В приложенные материалы входят исходники, данные и описания воспроизведения. Исполняемые файлы остаются в рабочем каталоге сборки.

## Уточнение для кабельной модели

В дополнении используется PulseLib 4d7e6ead2d. [Отдельная проверка каналов](../Branch-History/Cable-RU.md) не требует новой сборки MATLAB. Для создания дополнительного комплекта вызовите supplement.py с путями к основному каталогу версии d572b25cd5 и новому соседнему каталогу. Процедура проверяет исходную версию, перечисляет новые идентификаторы, сохраняет изменившиеся исходники и отчёты и сверяет контрольные суммы. Для сборки объединённого комплекта из текущей версии используйте прежний полный сценарий package.py с 17 группами и параметром --frame.

## Проверка фронтов и проводимости N05

Исходный набор включает два запуска каждого из 30 вариантов UNet и длительные записи Simulink с RelTol = 10⁻⁷. Расширенный запуск run_all_experiments дополнительно формирует каталог n05precision. Для повторения только этого опыта в новом процессе MATLAB выполните две команды. Переменная base должна содержать абсолютный путь к каталогу исследования с newlong и newhalf.

~~~matlab
run_all_experiments([],fullfile(base,'n05precision'),'MN_Renshow_system','^B_(50(_open)?|T345_open|T350_open)_long$',0,false,'1e-9')
export_runs(fullfile(base,'n05precision'))
~~~

Сценарий копирует полный клон NeuroMatlab 38938b6 в новый каталог. Сначала загружается NeuroModelerLibrary.mdl, затем MN_Renshow_system.mdl. Метаданные сохраняются при каждом запуске. Для полного комплекта package.py передайте дополнительно путь к n05precision. При создании дополнения supplement.py ожидает этот каталог в .lab/mw.

В среде Visual Studio x64 из корня Nmsdk выполните следующие команды последовательно. Здесь $s обозначает Scripts/Education/Comparison, $rec содержит каталог двух запусков UNet с архивами npz, $mw содержит путь к данным MATLAB. Предыдущие результаты измерений сохраняйте в отдельных каталогах. Для каждой повторной серии выбирайте свободный путь.

~~~powershell
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\ConductanceCutsTest.obj /Fe.lab\ConductanceCutsTest.exe "$s/ConductanceCutsTest.cpp"
.lab\ConductanceCutsTest.exe
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\CoupledCells.obj /Fe.lab\CoupledCells.exe "$s/CoupledCells.cpp"
python "$s/replay_cell.py" $rec .lab/ReplayCell.exe --verify
python "$s/coupled_cells.py" .lab/n05-pairs .lab/CoupledCells.exe
python "$s/coupled_cells.py" .lab/n05-pairs
python "$s/coupled_refine.py" .lab/n05-fine .lab/CoupledCells.exe
python "$s/coupled_cells.py" --verify .lab/CoupledCells.exe
python "$s/coupled_refine.py" .lab/n05-cut .lab/CoupledCells.exe --cut
python "$s/cut_kernel.py" .lab/CoupledCells.exe
python "$s/n05_precision.py" $mw
python -c "import sys; sys.path.insert(0,'Scripts/Education/Comparison'); from frame_figure import chart; chart(True)"
~~~

Для наблюдения параметров укажите в NM_CONSOLE путь к консоли с NMSDK_EDUCATION_TEST=ON. Сначала выполните cut_lifecycle.py с новым каталогом, затем catalog.py. Для проверки связанных проектов передайте cut_unet.py новый каталог и $rec. Сценарий переоткрывает сохранённые копии проектов. Режим обмена фронтами из CoupledCells.cpp действует только в исследовательском расчёте. В редакторе доступны собственное уточнение переходов проводимости каждой клетки и выход моментов переключения.

В дополнении по N05 используются PulseLib 2adf4441ae, Bin 28d997ada6 и Rdk 35c7ff9753. Состав приложений не изменился. При подготовке комплекта следует включить обновлённые классы библиотеки и четыре описания из Bin/ClDesc/PulseLibrary/ru-RU. Для supplement.py архив копий проверенных проектов ожидается в каталоге .lab/cut-unet. Установщик не выпускался.

## N05. Время передачи импульсов и точность записи

Обновлены PulseLib 3e4d39b1c7 и Bin 2a5d7cadf2 на ветках work/nm-education. При упаковке включите NPulseSynapseEdges.xml из ClDesc/PulseLibrary/ru-RU и проект Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Edges. Версия Rdk сохранена. Обычная и исследовательская сборки используют один и тот же алгоритм синапса. В исследовательской сборке дополнительно доступна запись внутренних состояний.

В MATLAB из рабочего каталога .lab/mw с добавленным Scripts/Education/Comparison можно повторить только новый опыт в свежем каталоге n05tol11. Перед ним нужны прежние данные n05precision. В полном пакете run_all_experiments экспорт исходных времён включён автоматически. Для ручного запуска выполните последовательно

~~~matlab
run_all_experiments([],fullfile(pwd,'n05tol11'),'MN_Renshow_system','^B_T350_open_long$',0,false,'1e-11')
export_runs(fullfile(pwd,'n05tol11'))
open_mat_edges(fullfile(pwd,'n05tol11'),fullfile(pwd,'open35-bits.csv'))
~~~

Из корня Nmsdk в среде x64 Visual Studio с подготовленными зависимостями Python выполните по порядку следующие команды. В .lab/ceur-frame должны быть сохранены исходные массивы recurrent_frame.py. Для трёх последних сценариев переменная NM_CONSOLE задаёт путь к исследовательской консоли, NM_CAPTURE_GUI к соответствующему графическому приложению. Для повторного запуска используйте новые рабочие каталоги.

~~~powershell
$sc = 'Scripts/Education/Comparison'
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab/SynapseIntervalTest.obj /Fe.lab/SynapseIntervalTest.exe "$sc/SynapseIntervalTest.cpp"
& .lab/SynapseIntervalTest.exe
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab/OpenResponse.obj /Fe.lab/OpenResponse.exe "$sc/OpenResponse.cpp"
python "$sc/open_response.py" .lab/mw
python "$sc/open_response.py" .lab/response35 .lab/OpenResponse.exe
python "$sc/open_report.py" .lab/response35
python "$sc/open_figure.py" .lab/response35
python "$sc/open_decimal.py" .lab/response35/decimal
python "$sc/open_refined.py" .lab/response35/decimal
python "$sc/open_mat.py" .lab/response35/decimal .lab/mw/open35-bits.csv
python "$sc/open_precision_figure.py" .lab/response35/decimal
python "$sc/native_edges.py" .lab/native-edge-series .lab/ceur-frame
python "$sc/native_edge_validation.py" .lab/native-edge-validation
python "$sc/legacy_gui.py" .lab/edges-gui1 N05Edges
~~~

Для проверки обычной сборки отключите NMSDK_EDUCATION_TEST и пересоберите оба приложения и обе группы тестов Rdk при параллелизме до четырёх. Используйте отдельную копию исполняемых файлов. Повторите replay_legacy.py и continuous_zone.py. Дополнение формируется supplement.py из основного проверенного комплекта и рабочего дерева после фиксации версий. Полные исходные записи MATLAB включены в Simulink-open35.zip. Исходные ряды OpenResponse и вычисления с повышенной точностью находятся в Open35.zip, новые проекты и измерения PulseLib в UNet-edges.zip. Установщик не формируется.

## Воспроизведение возврата без сдвига и проверка чтения INI

Нужны Rdk с исправлением UIniFile (bad035d3a1 или итоговая версия ветки), консоль с включённым наблюдением в NM_CONSOLE и обычная консоль в переменной PowerShell $production. Сначала выполните native_edges.py. Затем последовательно запустите

~~~powershell
$sc = 'Scripts/Education/Comparison'
python "$sc/native_iteration.py" .lab/native-iteration .lab/native-edge-series
python "$sc/native_phase.py" .lab/native-iteration
python "$sc/native_iteration_reload.py" .lab/native-iteration .lab/iter-reload $production
~~~

Файлы из UNet-iterations.zip содержат абсолютные имена двух источников. Для переноса укажите каталог извлечённого архива в $runs. Следующая команда создаёт новую рабочую копию и заменяет в ней оба пути.

~~~powershell
python "$sc/native_iteration.py" --relocate "$runs/Y2015T200K1/32000/repeat" .lab/return-example
~~~

Для каждого прохода сохранены настройки, обе входные последовательности, массивы состояний и контрольные суммы. Временная шкала задана первыми 32 000 или 8 000 тактами. В секции с отметкой 2 с находится служебная запись, предотвращающая циклический возврат источника к началу таблицы. Рассчитывайте только первую секунду.

В [аудите параметров INI](../Branch-History/Ini-RU.md) описаны изолированные сборки прежнего и нового вариантов индекса секций. [Проверка потоков C++](../Branch-History/Vector-RU.md) охватывает числовые координаты и прямоугольные изменения матриц. Исторические заголовки и файлы тестов хранятся отдельно в History-Cases.zip.

Выполните из корня Nmsdk команду `python Scripts/Education/Comparison/matlab_archive.py "$parent" .lab/mw --generate` после получения расчётов n05precision и n05tol11. В переменной $parent задайте каталог основного комплекта. Программа читает основной архив Simulink-runs.zip и новые файлы обеих серий в .lab/mw. Команда без --generate с каталогом дополнения вместо .lab/mw проверяет упакованные Simulink-precision.zip и Simulink-open35.zip по сохранённому указателю MATLAB/Direct/Archive-Index.csv. Эту проверку выполняет и supplement.py перед составлением SHA256SUMS.txt.

Для расчётов с передачей времени фронта нужны PulseLib 3e4d39b1c7 и проект N05Edges из Bin 2a5d7cadf2. В Rdk f5e8afa965 включены исправление индекса INI из bad035d3a1 и ввод и вывод координат MVector. После отдельных испытаний стандартного потока используйте для штатной сборки параметры CMake `-UCMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=OFF` и не более четырёх потоков. Дополнение содержит исходники и опытные данные. Установщик не создаётся.

После сверки архивов выполните `python Scripts/Education/Comparison/comparison_index.py` из корня Nmsdk. Сценарий использует таблицы результатов N01, N02, N03, N05 и статьи 2022 года и формирует [сводку по отдельным сеткам](Comparison-Index.csv). Для N01 дополнительно сверяются число строк и результаты проверок как по общей выборке, так и при 32 кГц.

## Раздельная подача сигналов N05

Для [опытов с записью входов](Results/2015/Frame/NativeEdges/Forced/README-RU.md) используются сохранённые результаты MATLAB трёх серий и две исходные версии NeuroMatlab. Для проверки согласия с прежними данными требуются именно архивные контейнеры run.mat, идентифицируемые по SHA-256. При самостоятельном моделировании в MATLAB вычислительные результаты проверяют отдельно от служебных данных контейнера. В пакетном сценарии run_all_experiments при наличии копии 2015 года включена новая операция return_mat_edges.

Подготовьте полный клон NeuroMatlab в .lab/NeuroMatlab, соответствующий 38938b6. Скрипт snapshot2015.py извлекает версию 857280b из этого клона в .lab/NeuroMatlab2015. При подготовке архивных записей задайте в $parent путь к основному комплекту от d572b25cd5, в $edges путь к дополнению от 220c24adaa. Из второго комплекта извлеките UNet-edges.zip в .lab/native-edge-series и UNet-iterations.zip в .lab/native-iteration. В NM_CONSOLE задайте диагностическую консоль, в $production обычную консоль той же версии. Все команды ниже выполняются последовательно из корня Nmsdk в среде x64 Visual Studio. Каталоги назначения должны быть новыми.

~~~powershell
$sc = 'Scripts/Education/Comparison'
python "$sc/forced_sources.py" .lab/return-archive "$parent" "$edges"
matlab -singleCompThread -batch "addpath(fullfile(pwd,'Scripts','Education','Comparison'));return_mat_edges(fullfile(pwd,'.lab','return-archive'),fullfile(pwd,'.lab','return-archive','return-bits.csv'))"
python "$sc/native_forced.py" .lab/native-forced .lab/return-archive .lab/native-iteration
python "$sc/forced_conductance.py" .lab/forced-g .lab/return-archive .lab/native-forced
python "$sc/forced_loop.py" .lab/forced-loop .lab/return-archive .lab/native-edge-series
python "$sc/forced_report.py" .lab/native-forced .lab/return-archive
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab\ReplayForced.obj /Fe.lab\ReplayForced.exe "$sc/ReplayCell.cpp"
python "$sc/forced_reference.py" .lab/forced-reference .lab/return-archive .lab/native-forced .lab/ReplayForced.exe
python "$sc/forced_reload.py" .lab/native-forced .lab/forced-reload "$production"
~~~

В этой поставке расчёт проводился с каталогом .lab/mw. В команде MATLAB можно заменить имя программы полным путём к matlab.exe версии R2023b. Функция return_mat_edges сначала открывает библиотеку из соответствующей исследовательской копии. При чтении готовых контейнеров модели заново не рассчитываются. Сравнение двух новых выгрузок проводится по всем столбцам файла return-bits.csv. При отсутствии MATLAB для повторной подачи можно взять уже подготовленный return-bits.csv из дополнения. При этом операция чтения run.mat в MATLAB пропускается.

После извлечения проекта из Forced.zip или Loop.zip применяйте `python "$sc/native_iteration.py" --relocate "$source" "$destination"`. Команда переносит в копию два или четыре файла INI и обновляет ссылки в Model_00.xml и Parameters_00.xml. Длительность расчёта ограничена первой секундой.

ReplayCell.cpp без параметров оставляет прежний режим работы. С параметром --cuts включается свойство LocateConductanceCuts самого ядра. Сценарий forced_reference.py запускает обе версии на одинаковом пакете входов дважды. Дополнение с подтверждёнными результатами формируется вызовом `python "$sc/forced_package.py" "$dest" "$parent" "$edges" .lab/return-archive` в чистой версии исследования, включающей изменения после 220c24adaa. Каталог $dest должен быть новым и находиться рядом с двумя исходными комплектами. Сценарий сохраняет изменившиеся исходники и отчёты, архивы записей и перечень контрольных сумм.

### Замкнутая пара N05 и историческая регистрация

Используйте копии NeuroMatlab и выгрузку return-bits.csv из предыдущего раздела. Для расчёта на 64 кГц задайте NM_CONSOLE с наблюдателем, а в $production укажите обычную консоль. Для сравнения с 32 кГц требуются четыре записи из Inputs.csv дополнения Closure. Они включены в Closure.zip с путями относительно .lab. CoupledCells.cpp собирайте из действующей версии с режимом 4.

~~~powershell
$sc='Scripts/Education/Comparison'
python "$sc/native_closure.py" .lab/native-closure .lab/return-archive 64000
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab/ClosureCells.obj /Fe.lab/ClosureCells.exe "$sc/CoupledCells.cpp"
python "$sc/closure_analysis.py" .lab/ClosureCells.exe
python "$sc/forced_reload.py" --closure .lab/native-closure .lab/closure-reloaded "$production"
~~~

В [проверке регистраций](../Branch-History/Fast-RU.md) требуется изолированное хранилище истории .lab/history/Nmsdk-PulseLib.git. Сценарий формирует копию только одного файла библиотеки в .lab/fast-cells. В среде сборки проекта выполните следующие команды по очереди. В $auditConsole задайте новое имя файла консоли внутри исследовательской копии Bin/Platform/Win.

~~~powershell
python "$sc/defaults_study.py"
$include=(Resolve-Path "$sc/defaults_study.cmake").Path
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=ON "-DCMAKE_PROJECT_INCLUDE:FILEPATH=$include"
cmake --build .lab/b -j 2 --target NeuroModelerConsole
Copy-Item .lab/b/runtime/Release/NeuroModelerConsole.exe -Destination $auditConsole
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=OFF -UCMAKE_PROJECT_INCLUDE
cmake --build .lab/b -j 2 --target NeuroModelerConsole NeuroModeler
python "$sc/defaults_study.py" "$auditConsole" .lab/native-closure/64000/middle/direct
~~~

Проверены две отдельные регистрации в разных процессах. В обычной сборке отсутствуют TrialDefaults и наблюдатель. Изменены сценарии исследования и отчёты. Состав выпускаемых библиотек в этом дополнении не меняется. Дополнение формируется командой `python "$sc/closure_package.py" "$dest" "$forced" "$edges"` для нового каталога рядом с N05-Forced и N05-Open35. Установщик не создаётся.

Для раздельной проверки каналов извлеките массивы из Closure.zip в .lab, сохраняя относительные пути. Два раза запустите `python "$sc/closure_channels.py" .lab/closure-channels1`, во второй раз укажите новый каталог .lab/closure-channels2. Модуль использует NumPy и таблицы сравнения первого комплекта Closure. Для воспроизводимости задайте OPENBLAS_NUM_THREADS и OMP_NUM_THREADS равными 1. Контрольные суммы массивов вычисляет функция checksum из recurrent_frame. В каталоге Channels помещены сводные таблицы и журнал переключений.

### Составная модель с переменной проводимостью внутри шага

Включите PulseLib 59fff22a97 и Bin e4c98958e на ветках work/nm-education. Версия Rdk f5e8afa965 не менялась. В PulseLib добавлены заголовки PulseProfile.h и NPulseProfile.h, регистрация в NPulseLibrary.cpp и возможность уточнять вход генератора в производном классе NPulseLTZoneMidpoint. При упаковке требуются описания четырёх классов NPulseSynapseProfile, NPulseChannelProfile, NPulseChannelCascade и NPulseLTZoneProfile из ClDesc/PulseLibrary/ru-RU, а также четыре файла каталога Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Profile. В каталог поставки не включаются исследовательские исполняемые файлы, проходы обратной связи, наблюдатель и служебные копии библиотек. Установщик не создавался.

В среде сборки Visual Studio с настроенными зависимостями сначала соберите исследовательские версии. В $observer и $gui задайте свободные имена файлов в отдельной исследовательской копии Bin/Platform/Win, а в $production задайте свободное имя в отдельной копии с обычной сборкой. На машине исследования применялись Release и Ninja. Команды рассчитаны на выполнение из корня Nmsdk.

~~~powershell
$sc='Scripts/Education/Comparison'
cmake -S . -B .lab/b -UCMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=ON
cmake --build .lab/b -j 2 --target NeuroModelerConsole NeuroModeler
Copy-Item .lab/b/runtime/Release/NeuroModelerConsole.exe -Destination $observer
Copy-Item .lab/b/runtime/Release/NeuroModeler.exe -Destination $gui
cmake -S . -B .lab/b -UCMAKE_PROJECT_INCLUDE -DNMSDK_EDUCATION_TEST=OFF
cmake --build .lab/b -j 2 --target NeuroModelerConsole NeuroModeler
Copy-Item .lab/b/runtime/Release/NeuroModelerConsole.exe -Destination $production
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab/PulseProfileTest.obj /Fe.lab/PulseProfileTest.exe "$sc/PulseProfileTest.cpp"
.lab/PulseProfileTest.exe
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /Fo.lab/KernelCells.obj /Fe.lab/KernelCells.exe "$sc/CoupledCells.cpp"
~~~

В каталоге .lab/return-archive используются результаты MATLAB и точные времена из опыта с заданным возвратом. В .lab/native-edge-series требуется начальное приближение Y2021T200K2/32000-both-1/signals.npz и для проверки прежнего варианта также 32000-mean-1/signals.npz. Обе записи включены в дополнение Closure64. Сборка исходных рядов MATLAB требует полной копии NeuroMatlab и открытия библиотеки перед схемой. При повторном численном сравнении используются уже сохранённые записи двух запусков.

~~~powershell
$env:NM_CONSOLE=$observer
$env:NM_CAPTURE_GUI=$gui
$env:QT_QPA_PLATFORM='offscreen'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
python "$sc/legacy_gui.py" .lab/profile-gui2 N05Profile
python "$sc/native_profile.py" .lab/profile-final .lab/return-archive 32000-full-forced 32000-curve-forced 32000-filter-forced 8000-full-loop 16000-full-loop 32000-full-loop
python "$sc/profile_pairs.py" .lab/profile-final .lab/return-archive .lab/KernelCells.exe
python "$sc/profile_validation.py" .lab/profile-final "$production"
~~~

Метки forced обозначают подачу обратного сигнала из MATLAB. В режиме loop оба сигнала рассчитываются средствами PulseLib. Повторить расчёт с начала можно в новом каталоге. При продолжении в том же каталоге проверяются контрольные суммы массивов, записей, двух конфигураций и программы. Для повторной загрузки расчёта с файловыми источниками применяется native_iteration.py --relocate.

Архив результатов формируется командой `python "$sc/profile_package.py" "$dest" "$channels" .lab/profile-final` из чистого дерева. Каталог $dest должен быть новым и находиться рядом с дополнением N05-Channels, путь к которому передаётся в $channels. В отчёт включены [разбор модели и пределы проверки](Results/2015/Frame/NativeEdges/Profile/README-RU.md).

## N05. Проверка 14,5 с на трёх сетках

Используются те же сборки, что для первой секунды, и две записи MATLAB на каждую точность. Предварительно нужен результат native_profile.py в .lab/profile-final и проверенный экспорт return-bits.csv вместе с исходными записями в .lab/return-archive. В консоли разработчика Visual Studio из корня исследовательской копии выполните команды последовательно. Для ProfileSeed используется обычная точность операций MSVC. При другом округлении программа проверки остановится при несовпадении хотя бы одного смещения.

~~~powershell
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /fp:precise /Fo.lab\ProfileSeed.obj /Fe.lab\ProfileSeed.exe "$sc/ProfileSeed.cpp"
$env:NM_CONSOLE=$observer
python "$sc/profile_full.py" .lab/profile-long .lab/ProfileSeed.exe .lab/profile-final
python "$sc/profile_full.py" --reload .lab/profile-long .lab/profile-long/reload "$production"
python "$sc/profile_long_results.py" .lab/profile-long .lab/return-archive .lab/KernelCells.exe
python "$sc/profile_long_chart.py"
~~~

В каталоге reload сохраняются четыре расчёта перенесённого проекта. Для повторного проведения этой части задайте новый каталог. Сценарий формирования графика сверяет полную запись с ранее сохранённой таблицей Kernel-Spikes.csv.gz. Для нового дополнения используйте команду `python "$sc/profile_full_package.py" "$dest" "$profile" .lab/profile-long .lab/return-archive`. Переменная $profile задаёт путь к исходному комплекту N05-Profile от 13 декабря. [Отчёт](Results/2015/Frame/NativeEdges/Profile/Full/README-RU.md) относится к исследовательским сценариям. Изменений поставляемых компонентов, библиотеки MATLAB и выпуска установщика в этой серии нет.

## Проверка изменения SecretionTC и DissociationTC

Сборки выполняются в копии рабочего дерева, одно испытание за раз. Для [сопоставления](../Branch-History/Timing-RU.md) кроме действующей версии нужны объекты истории PulseLib в .lab/history/Nmsdk-PulseLib.git и срез Reset-History.csv. Сценарий synapse_timing.py без параметров формирует четыре копии NPulseSynapse.cpp с заменой тел двух установщиков и AReset, а также копию Current. Продуктовая версия Final берётся из сабмодуля. Вместо извлечения исходников можно использовать подготовленные файлы из архива опыта с проверкой SHA-256 по Timing-Sources.csv.

В уже настроенном каталоге сборки выполните команды для каждого из вариантов Base, Decay, Both, Parallel и Current. Параметр TIMING_CASE меняется до конфигурирования. Каждый исполняемый файл копируется под своим именем в изолированное окружение с полным набором библиотек и настроек.

~~~powershell
$sc='Scripts/Education/Comparison'
python "$sc/synapse_timing.py"
$env:TIMING_CASE='Base'
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=ON "-DCMAKE_PROJECT_INCLUDE:FILEPATH=$((Resolve-Path $sc).Path)/synapse_timing.cmake"
cmake --build .lab/b -j 3 --target NeuroModelerConsole
python "$sc/synapse_timing.py" $env:TIMING_CASE "$observer" .lab/timing-study/runs
~~~

Для Final отключите подстановку. В переменной $observer укажите путь к новой копии собранной программы наблюдения. При воспроизведении результатов архива в свежей рабочей копии каталог запусков должен быть новым.

~~~powershell
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=ON -UCMAKE_PROJECT_INCLUDE
cmake --build .lab/b -j 2 --target NeuroModelerConsole NeuroModeler
$env:NM_CONSOLE=$observer
python "$sc/synapse_timing.py" Final "$observer" .lab/timing-study/runs
python "$sc/timing_results.py" .lab/timing-study/runs
python "$sc/timing_regression.py" .lab/timing-study/compat .lab/profile-long
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=OFF -UCMAKE_PROJECT_INCLUDE
cmake --build .lab/b -j 2 --target Test_UProperty_DirectUpdateVisibility Test_MatrixNodeTextFormat NeuroModelerConsole NeuroModeler
$env:NM_CONSOLE=$production
python "$sc/replay_legacy.py" .lab/timing-study/old
~~~

В архиве с длинными рядами N05 подкаталоги из Series.zip размещаются в .lab/profile-long. Для анализа истории временных коэффициентов используется изолированное хранилище истории, описанное выше. При упаковке дополнения вызовите `python "$sc/timing_package.py" "$dest" "$full"`, где $full указывает на комплект N05-FullProfile и $dest задаёт новый каталог рядом с ним. В рабочей версии PulseLib изменён только NPulseSynapse.cpp. Диагностическая вставка доступна лишь при включённой опции NMSDK_EDUCATION_TEST. Установщик не формировался.

## Совмещённые каналы PulseLib

См. [разбор вариантов](../Branch-History/Channels-RU.md). В PulseLib a68a17efe0 изменены Core/NPulseSynChannel.h и .cpp. Нужна полная пересборка потребителей заголовка. В Bin 97f3397a5d изменены девять описаний ClDesc/PulseLibrary/ru-RU. Для рабочих программ диагностическая опция отключена. В корневом репозитории сохраняются исходники экспериментов, отчёт и версии модулей. Установщик не создаётся.

Для воспроизведения нужны две изолированные копии исходников с одинаковым набором инструментов. Для Current, Source, Reset, Parallel используйте в первой копии дерево PulseLib 820a912298 из git archive вместе с его заголовками, остальное из текущего исследования. Для Final во второй копии используйте опубликованные версии. Не смешивайте объекты от разных заголовков. Скрипт channel_study.py читает базовый файл из локального Git PulseLib второй копии. Скопируйте четыре сгенерированных каталога .lab/channel-study в первую копию. Подготовьте пустые каталоги под результаты. В командах ниже $sc задаёт Scripts/Education/Comparison. В $tools сохраните копии собранных консолей с указанными именами рядом с зависимостями в частном каталоге Bin/Platform/Win.

~~~powershell
# Вторая копия
python "$sc/channel_study.py"
# Первая копия после переноса сгенерированных исходников
foreach ($case in 'Current','Source','Reset','Parallel') {
  $env:CHANNEL_CASE=$case
  cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=ON "-DCMAKE_PROJECT_INCLUDE=$pwd/$sc/channel_study.cmake"
  cmake --build .lab/b -j 3 --target NeuroModelerConsole
  Copy-Item .lab/b/runtime/Release/NeuroModelerConsole.exe "$tools/Channel${case}NeuroModelerConsole.exe"
}
# Вторая копия
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=ON -UCMAKE_PROJECT_INCLUDE
cmake --build .lab/b -j 2 --target NeuroModelerConsole NeuroModeler
Copy-Item .lab/b/runtime/Release/NeuroModelerConsole.exe "$tools/ChannelFinalNeuroModelerConsole.exe"
cmake -S . -B .lab/b -DNMSDK_EDUCATION_TEST=OFF -UCMAKE_PROJECT_INCLUDE
cmake --build .lab/b -j 2 --target Test_UProperty_DirectUpdateVisibility Test_MatrixNodeTextFormat NeuroModelerConsole NeuroModeler
# $production указывает на копию обычной консоли с зависимостями
$lab='.lab/channel-study'
foreach ($case in 'Current','Source','Reset','Parallel','Final') {
  python "$sc/channel_timing.py" $case "$tools/Channel${case}NeuroModelerConsole.exe" "$lab/runs"
}
python "$sc/channel_reload.py" "$tools/ChannelFinalNeuroModelerConsole.exe" $production "$lab/reload"
python "$sc/channel_history.py"
python "$sc/channel_results.py"
python "$sc/channel_projects.py" "$lab/networks" 400
python "$sc/channel_projects.py" "$lab/stimulus" 400 --stimulus
python "$sc/channel_order.py"
$env:NM_CONSOLE=$production
python "$sc/replay_legacy.py" "$lab/old"
~~~

В скриптах сетей $tools соответствует .lab/diagnostics/Bin/Platform/Win. Для channel_history.py нужно хранилище PulseLib из исследования истории и таблица Reset-Coverage.csv. Дополнение формируется командой `python "$sc/channel_package.py" "$dest" "$prior"` из чистых рабочих деревьев после фиксации версий. В $prior указывается комплект Synapse-Timing, в $dest новый каталог рядом. Журналы двух наборов тестов сохраняются в $lab под именами целей с расширением .log.

Для демонстрации сохраните графическую программу диагностической сборки в $tools/ChannelFinalNeuroModeler.exe до перехода к обычной сборке. Для channel_gui.py обычная консоль находится в .lab/production/Bin/Platform/Win/ChannelFinalNeuroModelerConsole.exe. До создания комплекта выполните `python "$sc/channel_gui.py" "$lab/gui1"`. В нём сохраняется исследовательская копия проекта. [Схема](Screenshots/Channels-scheme1.png), [окно](Screenshots/Channels-window.png) и [графики](Screenshots/Channels-watch.png) получены после сохранения и повторной загрузки.

## N03. Ограничение шага и допуск решателя

В отдельном сеансе MATLAB R2023b добавьте Scripts/Education/Comparison к пути сеанса и выполните `n03_resolution(fullfile(pwd,'n03resolution'))` из .lab/mw с выводом в n03resolution.log. Требуется новый каталог результатов. При вызове run_all_experiments без аргументов серия включена автоматически. Для сравнения рядом нужны директории baseline1 и n03tol первоначальной кампании. Возьмите исходную библиотеку и схемы из полного клона NeuroMatlab 38938b6. Библиотека загружается первой. В N03 не меняются соединения и значения масок. Функции анализа используют ряды N03T300 из каталога Results/Inertia.

~~~powershell
python "$sc/n03_resolution.py" .lab/mw/n03resolution
python "$sc/resolution_plot.py"
python "$sc/resolution_archive.py" .lab/mw/n03resolution .lab/resolution-archive
python "$sc/matlab_archive.py" $reset $open35 .lab/resolution-archive --generate
python "$sc/matlab_archive.py" $reset $open35 .lab/resolution-archive
~~~

$reset обозначает каталог комплекта N03-N05-Reset, $open35 обозначает N05-Open35. В данном исследовании после уточнения исходного MaxStep рабочая директория называлась n03resolution2. В архиве сохранены относительные пути от n03resolution. После фиксации версий используйте `python "$sc/resolution_package.py" $dest $previous .lab/resolution-archive`. Укажите новый каталог рядом с комплектом Combined-Channels. Сборка установщика не требуется.

## Multistate и исторические версии N05

Для [опытов с удержанием состояния](Results/Multistate/README-RU.md) нужна диагностическая консоль, поддерживающая ModelVariant = 4. Исследование выполнено сборкой ChannelFinalNeuroModelerConsole. В каталоге Scripts/Education/Comparison находятся сценарии multistate_batch.m, multistate.py, multistate_results.py и multistate_figure.py. Порядок запуска и параметры указаны в описании опытов.

Для [N05](Results/2015/Evolution/README-RU.md) подготовить полную копию NeuroMatlab в .lab/NeuroMatlab и выполнить из корня Nmsdk следующие команды. В коде MATLAB переменная base обозначает абсолютный путь к новому каталогу результатов. Для совместной упаковки в нём нужны также результаты multistate_batch(base), выполненного первым. В MATLAB добавить в путь текущего сеанса каталог Scripts/Education/Comparison.

```text
python Scripts/Education/Comparison/n05_history.py
matlab -batch "n05_history(fullfile(base,'n05history1'),1:4)"
matlab -batch "n05_history(fullfile(base,'n05history2'),5:33)"
python Scripts/Education/Comparison/n05_history_results.py <base>/n05history1 <base>/n05history2
python Scripts/Education/Comparison/switch_history_package.py raw <base> <new-archive-folder>
python Scripts/Education/Comparison/comparison_index.py
```

В командах с ключом -batch заменить base на абсолютный путь в одинарных кавычках и вызвать addpath для каталога сценариев в том же сеансе. После фиксации исходников и результатов из чистых рабочих деревьев выполнить `python Scripts/Education/Comparison/switch_history_package.py package <new-destination> <prior-N05-Cycles> <new-archive-folder>`. Два архива содержат результаты повторов, включая run.mat. Исходные схемы восстанавливаются по версиям Git. Установщик не формируется.

## NEU-12 и проверка частичного XML

Исходники находятся в Scripts/Education/Comparison. В двух диагностических сборках использованы PulseLib a68a17efe0 и Rdk f5e8afa965 либо ec79b73944. Для выбора консоли используется NM_CONSOLE. Сборка с NMSDK_EDUCATION_TEST=ON предназначена для записи трасс. Затем восстановлена конфигурация OFF и собраны NeuroModeler и NeuroModelerConsole. В установщик изменения не упаковывались.

В отдельном сеансе MATLAB с каталогом сценариев в пути задайте абсолютный путь base для новых результатов. В .lab/NeuroMatlab должен находиться полный клон 38938b6. Загрузку библиотеки до схемы выполняет run_all_experiments. Сначала выполните два вызова.

```matlab
d=fullfile(base,'aff1');
run_all_experiments([],d,'N03 ','^Aff_',0,false,'1e-9');
export_runs(d);
d=fullfile(base,'aff2');
run_all_experiments([],d,'N03 ','^Aff_.*_fine$',0,false,'1e-9');
export_runs(d);
```

Команды Python выполняются из корня Nmsdk. Ниже sc обозначает Scripts/Education/Comparison. Используйте отдельные каталоги каждого запуска. Для воспроизведения старой сборки до исправления выполняются первые три команды, затем с исправленной консолью следующие три. Путь base указывает на тот же каталог, что и в MATLAB.

```text
python sc/neu12_replay.py <base> <before>
python sc/neu12_start.py <before1> --missing --before
python sc/neu12_start.py <before2> --present --before
python sc/neu12_replay.py <base> <after> --corrected
python sc/neu12_start.py <after1> --missing
python sc/neu12_start.py <after2> --present
python sc/neu12_results.py <base>
```

Для дополнительной проверки исходной конфигурации и общего параметра нейрона вызвать neu12_start.py до исправления без ключей и с ключом --global-off. В neu12_legacy.py аргументами служат новый рабочий каталог и пути обеих консолей. Эта выборочная проверка использует сохранённые в .lab проекты предыдущих серий. В neu12_sources.py путь к авторскому DOC необязателен. Для чтения встроенных чертежей нужен olefile. В neu12_history.py передать путь к изолированному репозиторию Rdk из исторического аудита.

После формирования NEU12.json вызовите в MATLAB `neu12_batch(fullfile(base,'affgrid1'))`. Затем выполните команды обработки.

```text
python sc/neu12_compare_grid.py <base>/affgrid1
python sc/neu12_archive.py <base> <base>/affgrid1 <новый каталог>/Simulink-NEU12.zip
python sc/comparison_index.py
```

Архив результатов исходной серии после фиксации изменений упакован сценарием neu12_package.py с тремя аргументами. Это новый каталог в research, предыдущий комплект Multistate-N05-History и исходный Simulink-NEU12.zip. Контрольные суммы MAT зависят от сеанса. Для нового расчёта проверять численные ряды по отдельности.

## Расчёт в однопоточном режиме и архивные схемы NEU-12

Изменён App/NeuroModelerConsole/main.cpp. Пересобрать NeuroModelerConsole в Release с NMSDK_EDUCATION_TEST=OFF и ограничением -j 4. Для проверки собраны также NeuroModeler и Test_MatrixNodeTextFormat. Положить консоль под отдельным именем в изолированную копию Bin/Platform/Win с зависимостями. Библиотеки и форматы проектов в этом дополнении не изменены. Установщик не формировался.

[Проверка двух режимов консоли](../Branch-History/Console-Single-Thread-RU.md) и [повторение опыта 2012 года](Results/NEU12/Bin2012/Replay/README-RU.md) содержат команды запуска. В комплект Bin2012-Replay входят исходные TSV в отдельном архиве, исходники изменений и контрольные таблицы.

## Вычислительные методы PulseLib 2012 года

В PulseLib 109c415d70 изменены NPulseSynChannel и NPulseGenerator. Новые публичные параметры ZeroInitialPotential и UseLegacyPulsePause выключены по умолчанию. Из-за изменения состава классов пересобрать зависящие от них библиотеки, NeuroModeler и NeuroModelerConsole с ограничением -j 4. Включить в рабочий комплект девять обновлённых описаний из Bin d4d1ebc975. Проверочную программу bin2012_core в состав NeuroModeler не включать. Установщик не выпускался.

[Сценарии расчёта и результаты](Results/NEU12/Bin2012/Historical/README-RU.md) содержат список архивных ревизий и порядок запуска.

Для [опыта IaFMidpoint](Results/Midpoint/Sampling/README-RU.md) используйте PulseLib 68858d4a70 и Bin 3e470986e. Включите в комплект каталог ModelComparison/IaFMidpoint со всеми пятью файлами и описания классов NPulseChannelIaFGrid и NPulseLTZoneIaFGrid. У прежних проектов без UseMidpointCurrent сохраняется расчёт по току предыдущего такта. В обычной сборке с NMSDK_EDUCATION_TEST=OFF проверены четыре ряда по 3200 отсчётов. Установщик не выпускался.

[Дробная часть модельного времени](Results/Midpoint/Sampling/Pair/Clock/README-RU.md) в Rdk f78abae3af включается параметром канала FractionalModelTime. Обе программы пересобраны. Проверены прежние ряды и абсолютные времена двух разрядов при пяти частотах.

## Единый исследовательский архив

Из чистого рабочего дерева work/nm-education выполните `python Scripts/Education/Comparison/research_snapshot.py build <новый-файл.zip>`. Для независимой проверки готового архива достаточно Python 3 и команды `python Scripts/Education/Comparison/research_snapshot.py verify <файл.zip>`. Внешние библиотеки Python для проверки архива не требуются. Ключи build и verify не запускают эксперименты.

После распаковки откройте Docs/Audit/Neuron-Models-Comparison/Verified-Map-RU.md для выбора проекта и Docs/Audit/Branch-History/README-RU.md для истории исправлений. В Versions.csv указаны исходные и проверенные версии. Для сборки возьмите полное дерево Nmsdk с сабмодулями именно этих проверенных версий. Архив содержит изменённые исходники, сценарии, конфигурации, научные отчёты, зарегистрированные ряды и входные модели NeuroMatlab. Для существующих файлов используются байты рабочей копии. Внешние инструменты, история Git и временные рабочие каталоги запусков в архив не входят.

Проверка заново вычисляет SHA-256 каждого файла из внутреннего перечня, проверяет полноту перечня, относительные пути из локальных Markdown-ссылок в отчётах, наличие обязательных таблиц и пяти файлов каждого проекта карты. Якоря заголовков и доступность внешних адресов этим способом не проверяются. Проверка целостности дополняет численные испытания, выводы о точности приведены в отчётах по сериям.

### 14.12.2026. Обновление консоли

Для включения [исправления обработки длительности](../Branch-History/Console-Duration-RU.md) пересобрать цель NeuroModelerConsole из 8ba5bbb04658 или последующего состояния ветки с NMSDK_EDUCATION_TEST=OFF. В проверенной конфигурации Release SHA-256 файла NeuroModelerConsole.exe равен `493b1a8c3cded02dbb95e25db09b642fcbda09c135eaa9c4584d25e73a54fb7a`. При повторной сборке метаданные могут менять контрольную сумму. Исходные данные 29 проектов и формат XML сохранены. Для использования длительности проекта опускают ключ `-t`. При задании длительности требуется конечное положительное число секунд. Установщик не формировался.

### 14.12.2026. Сопоставление прототипов Bio

Для [контрольных серий Bio2](Results/Bio2/README-RU.md) использовалась отдельная консоль с NMSDK_EDUCATION_TEST=ON из 75c5dd9c25, SHA-256 `11209ddd27aa1f9ab3362eb586877289efe066a66358ef01d8c3388e7b634b13`. Изменения затрагивают исследовательские сценарии. После опытов обе цели NeuroModeler и NeuroModelerConsole повторно собраны с NMSDK_EDUCATION_TEST=OFF.

## Дополнение для PulseLib 9ce31fe

В [проверке входов мембраны](../Branch-History/Packs-RU.md) исправлены счётчики NPulseSynapse и очистка матриц NPulseNeuronCommon. Для штатных приложений следует пересобрать PulseLib и оба исполняемых файла. Дополнительные классы PackTrial и TrialFastPreinh применяются только в исследовательской сборке. Включать их в комплект приложения не требуется. В проверенных проектах изменения XML не понадобились.

## Дополнение для PulseLib 98bf041

Обновлены NPulseChannelCable.cpp, NPulseChannelCable.h и описание канала. Изменился состав полей класса. Библиотеку и приложения NeuroModeler и NeuroModelerConsole следует пересобрать вместе. Обычная сборка выполняется при NMSDK_EDUCATION_TEST=OFF. Запись дополнительных состояний под управлением NMSDK_EDUCATION_CABLE_STATE доступна только в исследовательской консоли. Проекты Bin не изменены. В состав исследовательского архива включены также исходные XML и INI каталога CableModel, необходимые для [контрольной серии](Results/Cable/README-RU.md). Установщик не формировался.

## Два режима синапса для рисунков 5–8 работы 2022 года

[Серия Table2022](Results/Table2022/README-RU.md) использует тот же комплект с PulseLib 98bf041. В результатах хранятся временные ряды и сценарии формирования временных консольных проектов. Изменений поставляемых классов и проектов Bin для этой серии нет. В установочный комплект включать каталоги MATLAB, архивы NPZ и временные проекты не требуется.

## PulseLib d3db50d

В NPulseGridChannels.h добавлены параметр UseContinuousReset и выходное состояние ResetEvents. Вычисление на интервале реализовано в IaFInterval.h, тест Tests/IaFInterval.cpp собирается отдельно с C++17. Необходимо пересобрать PulseLib и оба приложения вместе. [Проверены обычная и исследовательская сборки](Results/Table2022/Reset/README-RU.md). Изменений проектов Bin и выпуска установщика не требуется.

## PulseLib 32b8aca

Изменён NPulseLTZone.cpp. Для применения [ограничения MaxFrequency](Parameters/Elements/Limit/README-RU.md) пересобраны библиотека, NeuroModeler и NeuroModelerConsole. Новых бинарных зависимостей и изменений XML нет. Оба штатных приложения собраны с NMSDK_EDUCATION_TEST=OFF. SHA-256 файла NeuroModeler.exe равен `4579450a946c823edae9f3852ec549c42aa59023a920266649b6475b6c0fd378`, NeuroModelerConsole.exe — `6eb4e6c730efc9073dddab6a972baaf3d8acc33725c09f3ad59fa6dbab942d05`. Установщик не выпускался.

Цели Test_IntervalScale и PulseLibIntervalTuner относятся к интеграционным тестам и не требуются при поставке приложения. [Порядок проверки на копиях](../Branch-History/Secondary-Sources-RU.md) включает запуск CTest и два полных перебора параметров TestTrain.
