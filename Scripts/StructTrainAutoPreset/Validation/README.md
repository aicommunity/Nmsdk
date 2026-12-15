# Стенд NNeuronLearner для сравнения приближения с обучением с нуля

## Чтение результатов без полной пересборки

Рабочий каталог для команд — корень Nmsdk с инициализированными подмодулями. Нужен Python 3.10+ без флага оптимизации. Скрипты используют assert для проверки, поэтому запуск с -O недопустим.

```powershell
$d = 'Scripts/StructTrainAutoPreset/Validation'
python -X utf8 "$d/verify.py"
```

Сценарий проверяет согласованность XML, все наблюдения, совпадение повторов и сверки с консолью, происхождение сопротивлений и ёмкостей, регрессионные случаи и контрольные суммы. Для текстовых файлов допускается только изменение LF/CRLF при извлечении из Git. В [отчёте](../../../Reports/StructTrainAutoPreset/Validation/03-results.ru.md) даны ссылки на таблицы и диаграммы.

## Получение новых наблюдений

Сохраните версию стенда и 39 проектов из ветки исследования. Исходный код движка каждой серии берётся из отдельного чистого рабочего каталога с подмодулями согласно [протоколу](../../../Reports/StructTrainAutoPreset/Validation/02-method.ru.md). Проекты и скрипты запускайте из общего каталога стенда, даже если собираете другую версию ядра. Не заменяйте конфигурации результатами сохранения проекта. Полный эксперимент занимает несколько часов на мобильном Ryzen 7 4700U. Каталог `Reports/StructTrainAutoPreset/_work/validation` содержит временные копии и журналы. Для независимого повтора нужен свежий каталог стенда. Готовый процесс повторно используется только при совпадении параметров, хэшей входа и EXE. Каталог без result.json требует отдельного разбора ошибки.

Пример команд рассчитан на PowerShell 7, VS 2022 x64 Native Tools с v143 и Ninja, установленный Qt 5.15.2 и подготовленные зависимости vcpkg из локального проекта. Выберите значение label и соответствующий sourceRoot. Для I нужен корень 024500710a, для II — c41ca28cab, для III — c57c0859c8. Если требуются идентичные исходники диагностического наблюдателя I и II, берите probe.py и observe.inc из коммита bbefb34f4f. В III добавлен дополнительный режим AP_TEST=pattern. Он не используется при измерениях.

```powershell
$bench = (Get-Location).Path
$d = "$bench/Scripts/StructTrainAutoPreset/Validation"
$label = 'III'
$sourceRoot = $bench
$shared = 'E:/Science-Repo/nmsdk-git'
$env:VCPKG_ROOT = "$shared/.deps/vcpkg-tool"
$preset = 'win-vs2022-ninja-release-localqt'
python -X utf8 "$d/configs.py"
Push-Location $sourceRoot
./Scripts/Build-Windows.ps1 -Preset $preset -QtRoot C:/Qt/5.15.2/msvc2019_64 -Targets @('NeuroModelerConsole') -Jobs 5 -ExtraCMakeArgs @("-DVCPKG_INSTALLED_DIR=$shared/.deps/vcpkg/v143-localqt",'-DVCPKG_MANIFEST_INSTALL=OFF')
Push-Location "build/$preset"
python -X utf8 "$d/probe.py" ../..
ninja -f ap.ninja -j 2 runtime/Release/APValidation.exe
Pop-Location
Pop-Location
& "$d/build_checks.ps1" -SourceRoot $sourceRoot -Label $label
python -X utf8 "$d/run_matrix.py" stage $label $sourceRoot "$shared/Bin/Platform/Win"
python -X utf8 "$d/run_matrix.py" pilot $label 3
python -X utf8 -c "import sys;sys.path.insert(0,'$d');from run_matrix import run;run('$label','22','B','unit',patch={'UseAutoPreset':0})"
python -X utf8 "$d/lifecycle.py" $label
python -X utf8 "$d/run_matrix.py" all $label 5
python -X utf8 "$d/collect.py" $label
```

Контролируйте код возврата каждой команды. Нулевой код `lifecycle.py` означает окончание записи, численные условия проверяет `verify.py`. Полученные файлы результатов замещают только выбранную серию. Указанная параллельность задаёт число процессов, меняет реальное время и не входит в модельное. Наблюдатель завершает работу только после записи данных. Не запускайте его вручную без AP_RUN. Для обычной проверки можно открыть project.ini в GUI либо запустить NeuroModelerConsole с `--config <копия/project.ini> --start-calc --calc-time 100 --exit-after-calc --save-project`. Такая команда не измеряет время остановки обучения.

## Дополнительные проверки III

```powershell
Push-Location "build/$preset"
python -X utf8 "$d/ablation.py" derive
ninja -f ablation.ninja -j 1 runtime/Release/APFactors.exe
ninja -j 2 runtime/Release/NeuroModeler.exe
python -X utf8 "$d/gui_probe.py" ../..
ninja -f widget.ninja -j 1 runtime/Release/APWidget.exe
Pop-Location
python -X utf8 "$d/ablation.py" run
$folder = "$bench/Reports/StructTrainAutoPreset/_work/validation/widget"
New-Item -ItemType Directory -Force $folder | Out-Null
Copy-Item 'Bin/Configs/StructTrainAutoPreset/Comparison/22/B/*' $folder
$env:QT_QPA_PLATFORM = 'offscreen'
$env:QT_QPA_PLATFORM_PLUGIN_PATH = 'C:/Qt/5.15.2/msvc2019_64/plugins/platforms'
$env:Path = "C:/Qt/5.15.2/msvc2019_64/bin;$shared/Bin/Platform/Win;$env:Path"
$env:AP_GUI_LOG = "$folder/test.csv"
Push-Location $folder
& "$bench/build/$preset/runtime/Release/APWidget.exe" --config project.ini | Out-Host
Get-Content test.csv
Pop-Location
Copy-Item $env:AP_GUI_LOG Reports/StructTrainAutoPreset/Validation/III/widget.csv
```

APWidget — копия основного исполняемого файла с тестом в точке входа, использующая настоящую модель, чекбокс и кнопку Qt. Успех соответствует строке `exit,0`. APFactors переопределяет только два объекта PulseLib. В опытах № 22 и № 45 используются одинаковые настройки и все четыре сочетания двух внутренних изменений.

## Сводка и файлы

```powershell
python -X utf8 "$d/historical.py"
python -X utf8 "$d/summarize.py"
python -X utf8 "$d/plots.py"
python -X utf8 "$d/configs.py"
```

Для рисунка нужен matplotlib, для автономной HTML-страницы достаточно стандартных библиотек. Генератор книги `book.mjs` запускается Node.js с доступным пакетом `@oai/artifact-tool` из корня проекта после historical.py. Он строит числовые листы, формулы, диаграммы и предпросмотр. После экспорта выполните `python -X utf8 "$d/cache_charts.py"`. Скрипт заполняет кэш разреженных рядов непосредственно из ячеек книги, без подстановки нулей. Служебный файл предпросмотра .xlsx.inspect.ndjson оставьте за пределами каталога отчёта. Текстовые научные выводы редактируются отдельно. При замене результатов сверяйте их с новыми данными перед формированием нового SHA256SUMS командой `python -X utf8 "$d/verify.py" --create`. Для проверки поставленной версии флаг не нужен.

- `results.json` содержит 117 записей серии. Поля initial/final хранят D и S. neutral/working относятся к окнам при 100 и 0,0115. no_peak перечисляет номера сом без положительного максимума после прибытия импульса. В этом случае formal_peak сохраняет формальную оценку, а основное время синхронизации пропущено.
- В `dendrites.csv` пять строк на процесс. R в Ом, C в Ф, T и времена в секундах. Сопротивления и веса перечислены для всех входных контактов на конечном участке. t в необработанном максимуме может относиться к фону. `iterations.csv` содержит внутренние времена от начала расчёта и статусы на конце итерации. `stock.csv` указывает длительность процесса, предел и хэш XML штатной консоли.
- `nominal.csv` содержит отдельный расчёт с неизменёнными исходными параметрами. Порядок полей — паттерн, вход, D, T, S, R, C, цель, расчётный пик, относительная ошибка, признак принятия. В `boundaries.csv` строки с pass и fail разделены сообщениями библиотеки на неверных данных. `widget.csv` содержит шаг, чекбокс, флаг модели, D₂, S₂ и строку завершения.
- В `observations.zip` повторяющиеся файлы хранятся однократно. Для имени path берите `index["duplicates"].get(path,path)` и сверяйте `index["sha256"][path]`. Имена процессов — паттерн, режим, повтор с суффиксом -stock для консоли. В `graph.csv` записаны фаза (0 старт, 1 остановка или лимит, 2 конец контроля, 3/4 тест), вход и сегмент с единицы, D, S, цель, R, C, RestingResistance, FBResistance и пары сопротивление/вес. `channels.csv` содержит такт, вход и TimeConstant дистального канала в первом окне.
- В `wave.csv` поля идут в порядке окно, такт, внутреннее время, выход нейрона, сумма потенциалов, пять отдельных потенциалов и пять генераторов. Для `recommend.csv` порядок задан в probe.py. В I и II таблица отражает последний вызов normalize, а не первый. `physical_checks.csv` содержит проверки рекомендованной структуры, однородности и классического шага по графу первого повтора. В нём нули в старых сериях описывают обнаруженные расхождения.
- `comparison.csv` и `paired.json` используют один повтор на паттерн и отмечают цензурированные случаи. `summary.csv` хранит групповые медианы. В `history.csv` архивные D и S взяты из первого протокола, число итераций — медиана. Проверяются точные векторы, без допуска в один сегмент.
