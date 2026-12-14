# Порядок запуска NeuroMatlab

В исследовании использован полный клон [NeuroMatlab, ревизия 38938b6](https://github.com/aicommunity/NeuroMatlab/tree/38938b6858dd26b4492f1f8e1c2b08bcbcd611a0). В корне этой ревизии находится библиотека NeuroModelerLibrary.mdl. Это первая модель, которую необходимо открыть в MATLAB. После загрузки библиотеки можно открывать отдельные эксперименты. При ручной работе выбирайте схемы из той же копии дерева.

## Повторение из корня Nmsdk

В примере используется новая папка для клона. Если клон уже подготовлен, достаточно сверить ревизию, состояние и имена файлов. Команды для PowerShell приведены для MATLAB R2023b с Simulink.

```powershell
git clone https://github.com/aicommunity/NeuroMatlab.git .lab/NeuroMatlab
git -C .lab/NeuroMatlab rev-parse HEAD
git -C .lab/NeuroMatlab status --short
git -C .lab/NeuroMatlab rev-parse --is-shallow-repository
$repo = (Resolve-Path .lab/NeuroMatlab).Path
if ((git -C $repo rev-parse HEAD) -ne '38938b6858dd26b4492f1f8e1c2b08bcbcd611a0') { throw 'Check NeuroMatlab revision' }
python Scripts/Education/Comparison/snapshot2015.py .lab/NeuroMatlab2015
if ($LASTEXITCODE) { throw 'Check historical NeuroMatlab snapshot' }
$dir = New-Item -ItemType Directory -Path (Join-Path $PWD ('.lab/mw-' + (Get-Date -Format yyyyMMdd-HHmmss)))
$env:MATLAB_PREFDIR = (New-Item -ItemType Directory -Path (Join-Path $dir 'preferences')).FullName
$env:TEMP = (New-Item -ItemType Directory -Path (Join-Path $dir 'temp')).FullName
$env:TMP = $env:TEMP
$sc = (Resolve-Path Scripts/Education/Comparison).Path
& 'C:/Program Files/MATLAB/R2023b/bin/matlab.exe' -wait -singleCompThread -sd (New-Item -ItemType Directory (Join-Path $dir 'session')).FullName -logfile (Join-Path $dir.FullName 'combined.log') -batch "addpath('$sc'); run_all_experiments"
```

В каталоге сценариев эквивалентная команда — `matlab -batch "run_all_experiments"`. Сценарий рассчитан на новую сессию. Для каждой группы сохраняется отдельная копия дерева со всеми соседними файлами. Каталог Git исключён. В журнале должна появиться строка LIBRARY с полным путём к библиотеке до первой строки MODEL. Для каждой схемы проверяется состояние библиотеки в памяти. Сценарий вызывает load_system, поэтому видимые окна редактора в пакетном режиме не требуются. Копии исходных моделей закрываются без сохранения изменений. Производная модель Paper2022.slx записывается отдельно.

## Состав серий

| Каталог | Расчёт |
|---|---|
| baseline1 | 24 исходные схемы N01–N03, N05, N08, N2021, NP01. Исходный решатель каждой модели |
| primary1 | Схемы Neuroinfo21Msk и Neuroinfo25Msk, оба повтора с неизменёнными параметрами |
| fixed1 | Неизменённая структура Neuroinfo21Msk при фиксированном шаге 0,5, 0,25 и 0,125 мс |
| paper2 | [Сборка исследовательской схемы](../../../../Scripts/Education/Comparison/paper2022.m) из блоков исходной схемы. Сохранены маски звеньев, кроме явно перечисленных изменений. Исходный решатель и пять фиксированных шагов от 0,5 до 0,03125 мс |
| legacy1 | Раздельное возбуждение на четырёх расстояниях N02, интервалы 150 и 600 мс в N03, три варианта возвратного торможения N05 |
| ceur2015 | Отдельная версия 857280b от 3 ноября 2015 года, её библиотека, исходные и изменённые MultiSizeCells и MN_Renshow_system. Идентификаторы 211 и 216 |
| oldlong и newlong | Продление воздействия и расчёта до 14,5 с в двух версиях N05 при периодах 20 и 35 мс. Первая пара в версии 2015 года уже разомкнута |
| n05fine | Контроль при 50 Гц с RelTol = 10⁻⁷ и MaxStep = 0,00003125 с. В обоих вариантах возврата |
| n05tol | MN_Renshow_system, первый выход генератора. Периоды 50, 20 и 35 мс с включённым и отключённым возвратом при RelTol = 10⁻⁷ |
| n03tol | Три интервала 150, 300 и 600 мс при RelTol = 10⁻⁷. Во всех трёх случаях сверяются маски с парным опытом при 10⁻³ |
| n03ratio | Пары ёмкостей дендритов 1 и 100, 1 и 10, 10 и 100 нФ при двух относительных допусках ode45 |
| oldhalf, newhalf | Мотонейрон и клетка Реншоу в ранней и поздней версиях N05. Периоды 34,5 и 35 мс при интервале дискретизации генератора 0,5 мс |
| n01tol | Три исходные схемы N01. Меняется только относительный допуск ode45 до 10⁻⁷ |
| n02special | Электрические связи, совместные колебания, самостоятельная активность и потенциал-зависимые каналы N02 с уточнённым допуском |
| n02tol | Четыре исходные схемы частотных характеристик и дендритов N02. Повторный расчёт с единственным изменением RelTol до 10⁻⁷ |

Один запуск группы имеет вид `run_all_experiments([], 'paper2', 'Neuroinfo21Msk', '^B_matrix$', [0 2000 4000 8000 16000 32000])`. Аргументы задают источник, новый каталог, фильтр схем, фильтр серий и частоты. Ноль означает расчёт без перехода на фиксированный шаг. Для серии A_tol дополнительно задаётся относительный допуск. При отдельном запуске после расчётов вызовите `export_runs('paper2')` для табличной выгрузки метаданных. В полной серии это выполняется автоматически.

Имена каталогов результатов указывают номер записи [Sources.csv](Sources.csv), режим, частоту и номер повтора. Для производной схемы 101 использован исходник 001. В файле run.mat находятся зарегистрированные сигналы, сведения о расчёте и маски. Сопоставление обозначений CSV с выходами блоков записано в ports.csv. В результатах представлены численные выходы, доступные через включённую регистрацию. Внутренние переменные недоступных блоков по ним не восстанавливались.

## Обработка

Выполните из корня Nmsdk в среде Python с NumPy, lxml, psutil и PyMuPDF. Для ceur_windows.py требуется [исходный PDF работы 2015 года](https://ceur-ws.org/Vol-1452/paper1.pdf) по пути `.lab/paper2015.pdf`. Скрипт проверяет контрольную сумму перед обработкой. Переменная NM_CONSOLE задаёт полный путь к диагностической версии NeuroModelerConsole. Основные серии C++ из [протокола сборки](../Build-and-Package-RU.md) уже включены в исследовательское дерево.

```powershell
$sc = 'Scripts/Education/Comparison'
$run = (Get-ChildItem .lab -Directory -Filter 'simulink-*' | Sort-Object Name -Descending | Select-Object -First 1).FullName
$parts = @("$run/baseline1","$run/primary1","$run/fixed1","$run/paper2","$run/legacy1")
python "$sc/matlab_results.py" @parts
python "$sc/zero_start.py" .lab/repeat-zero
python "$sc/matlab2022.py" "$run/primary1" "$run/fixed1" "$run/paper2"
python "$sc/n01.py" .lab/repeat-n01 "$run/baseline1"
python "$sc/slx_controls.py" .lab/repeat-controls "$run/paper2"
python "$sc/save_direct.py" .lab/repeat-cycles .lab/repeat-zero .lab/repeat-controls
python "$sc/matlab_audit.py" @parts
python "$sc/matlab_figures.py"
python "$sc/n02_frequency.py" .lab/repeat-ff "$run/baseline1"
python "$sc/n02_dendrites.py" .lab/repeat-dend "$run/baseline1"
python "$sc/n02_tolerance.py" "$run/baseline1" "$run/n02tol"
python "$sc/n02_figure.py"
python "$sc/inertia.py" .lab/repeat-inertia
python "$sc/inertia_results.py" $run
python "$sc/inertia_filter.py" .lab/repeat-inertia
python "$sc/inertia_figure.py"
python "$sc/inertia_regression.py" .lab/repeat-instantaneous
python "$sc/recurrent.py" .lab/repeat-recurrent
python "$sc/recurrent_results.py" $run
python "$sc/recurrent2015.py" .lab/repeat-recurrent2015
python "$sc/recurrent2015_results.py" "$run/ceur2015"
python "$sc/ceur_windows.py" .lab/paper2015.pdf
python "$sc/recurrent_diagnostics.py"
python "$sc/ceur_figure.py"
python "$sc/recurrent_long.py" $run
python "$sc/legacy_gui.py" .lab/repeat-n02-gui N02Tree N02Rate
```

Повторные эксперименты C++ требуют новых каталогов. Скрипты анализа обновляют таблицы исследования. Сохраните исходные результаты перед воспроизведением в отдельной копии. Для сопоставления по времени используются измеренные фронты. Для N03 выход 3 каждой ячейки содержит потенциал первого участка. У поздней N05 с замкнутыми связями отсутствие суффикса у пары клеток означает ξ = 2 на обратной связи, суффикс 1 означает ξ = 1. В версии 2015 года у первой пары возврат отсутствует. [Численные результаты и ограничения](Direct/README-RU.md).

После перехода на штатную консоль (NMSDK_EDUCATION_TEST=OFF) задайте её путь в NM_CONSOLE и проверьте попарные изменения XML и три цикла сохранения.

```powershell
python "$sc/recurrent_xml.py" .lab/repeat-recurrent .lab/repeat-recurrent2015 .lab/repeat-recurrent-save
```

## Проверка загрузки библиотеки

Для [каждого из 192 сохранённых запусков](Direct/Library-First.csv) найдены номера строк журнала, соответствующие загрузке библиотеки, открытию исходной схемы и началу расчёта. В каждом случае использована библиотека из того же каталога NeuroMatlab. Для Paper2022 дополнительно выделено имя производной модели. Проверены копии всех файлов в 17 снимках. Для поздней версии сверены 72 файла с рабочим деревом чистого полного клона, для ранней — 33 файла с Git-архивом ревизии 857280b. Проверка не требует открывать схемы в редакторе.

При повторении укажите в $run созданный сценариями каталог .lab/simulink-… с 17 группами результатов. Вторая команда показывает вариант для расчётов, которые изначально записаны в отдельные журналы по группам. Выберите одну команду в зависимости от способа запуска.

~~~powershell
python "$sc/library_first.py" $run (Join-Path $dir.FullName 'combined.log')
python "$sc/library_first.py" $run
~~~

Для текущего комплекта использованы отдельные журналы. В журналах oldlong.log и oldhalf.log последовательно записаны две версии схемы. Сценарий отделяет их по строке загрузки соответствующей библиотеки. Пробные запуски N05 из primary1 исключены так же, как при упаковке. При проверке готового комплекта verify_direct_package.py сверяет журнал с таблицей, исходными моделями, библиотеками и контрольными суммами файлов run.mat.

## Дополнительная регистрация потенциала тела и режимов синапса

В конце пакетного расчёта без аргументов `run_all_experiments` вызывает [run_body_experiments](../../../../Scripts/Education/Comparison/run_body_experiments.m) и сохраняет результаты в подкаталоге `body`. Для самостоятельного повторения этой части достаточно чистого клона NeuroMatlab указанной выше ревизии и новой сессии MATLAB. При подготовленных `$dir`, `$sc` и переменных окружения из первого раздела выполните из корня Nmsdk следующие команды.

```powershell
$out = Join-Path $dir.FullName 'body'
$log = Join-Path $dir.FullName 'body.log'
$report = Join-Path $dir.FullName 'Body-Replay.csv'
$session = New-Item -ItemType Directory (Join-Path $dir 'body-session')
& matlab -wait -singleCompThread -sd $session.FullName -batch "addpath('$sc'); run_body_experiments('$out')" *> $log
if ($LASTEXITCODE) { throw 'MATLAB' }
python "$sc/verify_body_experiments.py" $out $report $log
if ($LASTEXITCODE) { throw 'Body replay' }
```

При полном запуске передайте [сценарию сверки](../../../../Scripts/Education/Comparison/verify_body_experiments.py) каталог `body`, новое имя отчёта и журнал `combined.log`. Скрипт проверяет копии исходных моделей и библиотеки, наличие обоих повторов каждого сигнала и соответствие сохранённому ряду. Для режима 2022 года он также проверяет порты, маски синапсов, настройки расчёта и фактический решатель по журналу.

| Семейство | Условия | Пар рядов |
|---|---|---:|
| [N01](../Results/N01-Nonlinear/Body/README-RU.md) | Три исходные схемы. Относительные допуски 10⁻⁷ и 10⁻⁹. Регистрируются воздействие, вход низкопороговой зоны и выходы нейрона | 110 |
| [N02](../N02-RU.md) | FFCharacteristic при 10⁻⁷, 10⁻⁹ и 10⁻¹¹. FFCharacteristicBySize при 10⁻⁷. Регистрируются выходные импульсы и сумма потенциалов участков тела | 64 |
| [2022](../Results/Table2022/README-RU.md) | Одна производная схема с выключенным и включённым пресинаптическим торможением. Максимальный шаг 0,03125 мс | 152 |

В [протоколе](Body-Replay.csv) одна строка соответствует паре повторов. Для N01 и 2022 года сопоставлено содержимое CSV после распаковки архива. Для N02 с массивами NPZ сопоставлены все моменты регистрации и значения сигнала до усреднения по телу. Потенциал безразмерный. Повторяемость расчёта MATLAB проверяется отдельно от согласия с реализациями C++.

Для точной сверки требуется версия MATLAB R2023b с тем же обновлением и версией Simulink, что в [таблице решателя](../Results/Table2022/MATLAB/solver.csv). Сценарий сравнивает содержимое CSV побайтно и проверяет сообщения журнала на английском языке. Изменение формата вывода или версии требует отдельной численной проверки.

В журнале присутствуют предупреждения о свободных портах, нулевых задержках, увеличении буферов и отключённых библиотечных связях. В производной схеме Paper2022 Simulink указывает также на разрывы в алгебраической петле сброса интегратора. Эти особенности следует учитывать при переносе на другой решатель. Повторный запуск в тех же условиях проверяет воспроизводимость конкретного решения.
