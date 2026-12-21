# Повторение проверок

Выполняй команды из корня SDK в Developer PowerShell VS 2022 для x64. Используются CMake, Ninja, Qt 5.15.2 MSVC 2019 x64 и Python 3.10 или новее. Используй уже настроенный каталог сборки Release. Скрипты ожидают CLI в Bin/Platform/Win, графическую сборку в runtime/Release и Qt в C:/Qt/5.15.2/msvc2019_64.

```powershell
$build = "build/win-vs2022-ninja-release-localqt"
$env:PATH = "C:/Qt/5.15.2/msvc2019_64/bin;$env:PATH"
cmake --build $build --target NeuroModeler NeuroModelerConsole -j 3
python -B Scripts/StructuralTraining/probe.py $build
python -B Scripts/StructuralTraining/probe.py $build --diagnostic
python -B Scripts/StructuralTraining/probe.py $build --gui
cl /nologo /utf-8 /std:c++17 /EHsc /O2 Tests/Integration/GUI/StructuralDomainTest.cpp Libraries/Nmsdk-PulseLib/Core/StructuralTraining.cpp "/Fo:$build/" "/Fe:$build/StructuralDomainTest.exe"
& "$build/StructuralDomainTest.exe"
python -B Scripts/StructuralTraining/pca.py $build
python -B Scripts/StructuralTraining/visual.py $build
python -B Scripts/StructuralTraining/visual.py $build docked narrow smoke --windows
python -B Scripts/StructuralTraining/matrix.py $build --workers 2
python -B Scripts/StructuralTraining/holdout.py $build Learner
python -B Scripts/StructuralTraining/holdout.py $build Trainer
$native, $suite = Get-ChildItem "$build/structural" -Directory -Filter "gui-*" | Sort-Object Name -Descending | Select-Object -First 2
python -B -X utf8 Scripts/StructuralTraining/evidence.py $build $suite.FullName $native.FullName
python -B -X utf8 Scripts/StructuralTraining/results.py $build
```

Сценарии GUI работают на том же приложении с внедрённым в точке входа Qt-драйвером. Тестовые исполняемые файлы не устанавливаются в поставку. После изменения состава целей или main.cpp снова выполни probe.py для каждой цели. В режиме offscreen виджеты рисуются через Qt без рабочего стола. Диалог открытия проекта запускается на платформе Windows. Не закрывай тестовые окна во время нативной проверки. Все временные сохранения находятся внутри сборки. Для сопоставления пиксельных результатов сравнивай снимки из одного стиля Qt, с одной локалью и одним масштабом.

Для evidence.py укажи каталоги полного и нативного прогона, напечатанные в начале каждого запуска visual.py. В примере они выбираются автоматически как два самых свежих каталога gui-*. Скрипт проверяет журналы, размеры отрисованных форм, контрольные суммы файлов опытов, соответствие структур, числа шагов и времени графической и консольной сессий. Он обновляет снимки в Docs/GUI/StructuralTraining/screens и gui.json в Reports/StructuralTraining. Команда results.py обновляет набор результатов MC и контрольные суммы в том же каталоге. При необходимости предварительной проверки без записи в репозиторий у обоих сборщиков есть флаг `--partial`.

Короткий прогон можно выполнить отдельно.

```powershell
python -B Scripts/StructuralTraining/matrix.py $build Learner:restore MC01Learner:layout MC01Trainer:layout
python -B Scripts/StructuralTraining/visual.py $build cancel compare
```

Проверяй файлы `structural/*-*.jsonl` и `structural/gui-*/results.json` в сборке. Последняя запись успешного сценария содержит событие passed, кроме служебного inspect. Флаг `--continue` оставляет успешные эксперименты при возобновлении **той же сборки**. После изменения алгоритма или параметров используй новый каталог через `--out`. Для объединения проверенных замен передай results.py аргумент `--overlay` с путём к этому каталогу. Без `--partial` неполный набор считается ошибкой. Генератор `projects.py` перезаписывает 16 демонстрационных проектов по исходным задержкам из Bin. Не запускай его поверх собственных правок демонстраций.

Сводная таблица использует только исходный ответ множества нейронов. Сравнение правил принятия решения вынесено в decisions.csv. Воспроизведение NPCAClassifier сохраняет собственную запись в каталоге сборки structural/PCAReplay. Тест требует совпадения всех битов с историческим эталоном и каждого фронта с эталоном autoPreset.
