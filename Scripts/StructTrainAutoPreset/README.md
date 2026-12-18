# Повторение опытов Ерёменко

Основа — корневая autoPreset 1dc2879785, PulseLib 4c7f408, Rdk c41ec8c, исходный Bin 553aa6b. Новые конфигурации в Bin 7c6401ff7. Функции Auto_Preset и Normalization не вызываются. Все пути ниже заданы от корня. Запускать на отдельной копии с заполненными сабмодулями.

## Release для Windows

Qt 5.15.2 msvc2019_64, VS 2022, Ninja, vcpkg v143-localqt. Пример для локального кэша этой машины в PowerShell.

```powershell
$env:VCPKG_ROOT='E:/Science-Repo/nmsdk-git/.deps/vcpkg-tool'
./Scripts/Build-Windows.ps1 -Preset win-vs2022-ninja-release-localqt -QtRoot C:/Qt/5.15.2/msvc2019_64 -Targets @('NeuroModelerConsole') -Jobs 3 -ExtraCMakeArgs @('-DVCPKG_INSTALLED_DIR=E:/Science-Repo/nmsdk-git/.deps/vcpkg/v143-localqt','-DVCPKG_MANIFEST_INSTALL=OFF')
$src='build/win-vs2022-ninja-release-localqt/runtime/Release'
Copy-Item "$src/NeuroModelerConsole.exe","$src/*.dll" Bin/Platform/Win
```

Исполняемый файл для опубликованных в этой папке измерений имеет SHA-256 326cd10bb41bd5cfa6fef1f71707107d9205c4e6c0f3a613b1f14b5826f9545a. В текущем рабочем дереве сохранены зависимости из Bin/Platform/Win исходного репозитория и поверх них DLL вновь построенного Release.

## Повторение

Python 3.10 или новее. Используются готовые конфигурации Bin/Configs/StructTrainAutoPreset. Для повторной генерации предусмотрен run.py prepare. Он берёт входы из StructTrainClassic/Prepared/manifest.json. Файл reference.json собран из archive-evidence.json и записей V1C training-assessment.json от 23 ноября 2026 года. Самостоятельно программу Головнина стенд не собирает и не запускает.

```powershell
python -I Scripts/StructTrainAutoPreset/run.py pilot
python -I Scripts/StructTrainAutoPreset/run.py full
python -I Scripts/StructTrainAutoPreset/trace.py 22 51 61 mean 64 111 37 45 60 84 90 129 134
python -I Scripts/StructTrainAutoPreset/summary.py
node Scripts/StructTrainAutoPreset/workbook.mjs
```

Для последней команды нужен @oai/artifact-tool. В работе книга собиралась из копии сценария в Reports/StructTrainAutoPreset/_work с подключёнными пакетами Node. Длительность полной серии измеряется часами. Не запускать одновременно несколько экземпляров для одних и тех же идентификаторов. В чистом дереве начать без папки _work/runs. При возобновлении сценарий использует готовые result.json для той же сборки. После смены входов или исполняемого файла сохранить прежнюю _work под другим именем. Папки прерванных заданий без result.json также сохранить отдельно.

## Интерпретация

- primary и repeats выполняют по три повтора для каждого из 13 входов и двух компонентов. Длительность определяется по прежнему числу итераций с запасом. Фактическое окончание проверяется по IsNeedToTrain и структуре в Model_00.xml. Сравнение охватывает векторы длин и числа возбуждающих синапсов, не все внутренние состояния.
- epoch запускает ExperimentMode перед ExperimentNum=2. После первого изменения длины идут четыре корректировки числа синапсов. Затем читается input_data.txt. Файлы output_data1…14 сопоставляются с таблицей после рисунка 3 в работе Ерёменко. В measurements.json оставлены ответы и параметры каждого этапа. Часть пятнадцатого этапа не участвует в статистике. iris-mean использует режим 1. Контроль — среднее двух векторов задержек.
- chain использует 90 направленных переходов в порядке warm_sequence. Полная точность входов из dataset сверяется с каждым архивным вектором. При загрузке явно восстанавливается учебный порог 100. На каждой границе создаётся новый процесс, поэтому скрытое состояние непрерывного расчёта не предполагается сохранённым. Диагностический chain-01-r1 с порогом 0,0115 и короткий check-51-61-r1 исключены.
- modes проверяет 32 архивных сценария в каждом из трёх повторов. Для 28 проверяется конечный режим, для четырёх — три последовательные смены образца. Загружаются свойства снимка, без изменения полей внутри работающего процесса. Это проверка реконструкции с перезагрузкой. Полный протокол переключения в памяти из replay.cpp так не воспроизводится.
- timing включает прогрев и пять отдельных запусков. Время wall охватывает весь процесс. Поле seconds обозначает лимит модели. Чистое процессорное время алгоритма из wall не выводится.
- trace.py включает EnableDebug при нулевой маске системных сообщений и извлекает данные через журнал. summary.py сохраняет последние пять измерений и число начал итераций. Уведомление о пропуске записи Interface.xml проверять отдельно от фактического сохранения Model_00.xml и Parameters_00.xml.


## Описания в NeuroModeler

Откройте project.ini из копии каталога опыта и вызовите окно описания проекта. В Bin/Configs/StructTrainAutoPreset проекты epoch-51-61 и iris-mean включают собственный input_data.txt. В первом проверяется переход от образца № 51 к № 61, во втором — распознавание после обучения среднему паттерну. Проекты learner-* и trainer-* начинают обучение с нуля.

Поле ProjectDescriptionFileName указывает на README.md в UTF-8. В четырёх исходных архивах StructTrainClassic сохранён Description.rtf с текстом Windows-1251, как его читает эта версия NeuroModeler. Контрольные суммы исходных файлов должны оставаться неизменными.

После подготовки конфигураций из корня репозитория запустите `python Scripts/StructTrainAutoPreset/descriptions.py --write`, затем `python Scripts/StructTrainAutoPreset/test_descriptions.py`. Генератор заменяет описания по шаблонам, манифестам и данным measurements.json и traces.json. Правки к общим шаблонам вносите в descriptions.py. Проверка сверяет описания, ссылки в проектах, архивы и входные файлы двух опытов с распознаванием.
