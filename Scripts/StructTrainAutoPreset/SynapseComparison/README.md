# Повторное сравнение синапсов NNeuronLearner

Запускайте из корня Nmsdk в PowerShell 7, Python 3.11+ без -O, с подмодулями и core.autocrlf=true. Для графиков нужен Matplotlib. Итоговые файлы находятся в [SynapseComparison](../../../Reports/StructTrainAutoPreset/SynapseComparison). Проверка готовых результатов не запускает консоль и не требует прежнего рабочего каталога.

~~~powershell
$s='Scripts/StructTrainAutoPreset/SynapseComparison'
$r='Reports/StructTrainAutoPreset/SynapseComparison'
python -X utf8 "$s/verify.py"
python -X utf8 "$s/analysis_plots.py"
~~~

verify.py распаковывает наблюдения во временный каталог, проверяет SHA-256 по index.json (для повторяющегося содержимого берётся файл из duplicates), пересчитывает метрики, сверяет три повтора и контроль штатной консолью. analysis_plots.py обновляет bounds.csv и два рисунка. Для повторной выборки из истории доступен history.py, нужны локальные объекты Git указанных ревизий. Загружать их автоматически скрипт не будет.

## Новая серия

Используйте отдельный чистый каталог. Сборку и размещение версии III выполните по [инструкции](../Validation/README.md) с исходным движком c57c0859c8. Сам расчёт начальных структур компилируется из текущего исследовательского PulseLib. Каталог _work/validation/III/runtime должен содержать файлы соответствующей версии III. Если выполняете сборку с другими хешами, сначала повторите серию III со сбором результатов и версий именно для вашей сборки в чистом каталоге. Вариант Mixed A целиком берётся из этой серии, матрица откажется использовать другое поколение EXE.

Следующие команды требуют VS 2022 x64 Native Tools. Перед переходом к следующему шагу проверьте код возврата. Не определяйте NDEBUG при компиляции derive.cpp.

~~~powershell
$d='Scripts/StructTrainAutoPreset/Validation'
$bench=(Get-Location).Path
$core="$bench/Libraries/Nmsdk-PulseLib/Core"
$job="$bench/Reports/StructTrainAutoPreset/_work/validation/Synapses"
New-Item -ItemType Directory -Force $job | Out-Null
$data=python -X utf8 -c "import sys;sys.path.insert(0,'$d');from configs import *;[print(k,*inputs[k]) for k in keys]"
Push-Location $job
cl /nologo /EHsc /std:c++20 /utf-8 /O2 /I"$core" "$bench/$s/derive.cpp" "$core/AutoPreset.cpp" "$core/Normalization.cpp" /Fe:derive.exe
if ($LASTEXITCODE) {throw 'build'}
$data | ./derive.exe | Set-Content -Encoding utf8 "$bench/$r/recommendations.csv"
if ($LASTEXITCODE) {throw 'derive'}
Pop-Location
python -X utf8 "$s/matrix.py" pilot 3
python -X utf8 "$s/matrix.py" all 5
python -X utf8 "$s/collect.py"
python -X utf8 "$s/verify.py"
python -X utf8 "$s/analysis_plots.py"
~~~

matrix.py создаёт 78 проектов, кеширует успешные процессы и сверяет физический граф. pilot выполняет первые пять новых ячеек для № 22, включая штатную проверку. Каталог с неполным запуском анализируйте отдельно до повтора. collect.py создаёт README.md проектов с полученными ориентирами, результаты, таблицы и архив. Время wall у новых запусков будет отличаться. Отчёт и SHA256SUMS описывают зафиксированную серию, их не следует перезаписывать при проверке. Для текстовых файлов в SHA256SUMS перевод строки нормализован до LF. Архив и рисунки хешируются как двоичные файлы.

## Дополнительная проверка распознавания

Для пересчёта по готовому архиву выполните из корня проекта следующую команду.

~~~powershell
python -X utf8 "$s/score.py" archive
~~~

Для новых наблюдений нужны каталоги расчётов III A и SynEqual, SynMixed. В предыдущей команде сборки движка теперь используйте текущий исследовательский корень с PulseLib 4f718d4. Программа panel_probe.py меняет только отдельную копию диагностического исходника в каталоге сборки. Во время обычного запуска C++-код наблюдателя не используется.

~~~powershell
Push-Location build/win-vs2022-ninja-release-localqt
python -X utf8 "$bench/$d/probe.py" ../..
python -X utf8 "$bench/$s/panel_probe.py"
ninja -f panel.ninja -j 2 runtime/Release/PanelValidation.exe
Pop-Location
python -X utf8 "$s/panel.py" all 3
python -X utf8 "$s/score.py"
~~~

В каталоге SynPanel/runtime для совместимости со стендом файл PanelValidation.exe размещается под именем APValidation.exe. Список задержек panel.ini записывается для каждого процесса, число предъявлений задаётся AP_TEST. Для пилотного запуска одной структуры используйте pilot 1. Для повторного запуска после изменения списка создайте новый рабочий каталог. Кэш результатов рассчитан на фиксированный набор входов. Архив panel.zip содержит параметры каждого проекта, события, физический граф, полученные максимумы и времена всех импульсов, а также контрольные суммы временных рядов. Полные ряды для этой дополнительной проверки хранятся только в локальном SynPanel. Для основной серии полные ряды есть в observations.zip и в архиве III.
