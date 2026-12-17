# Стенд повторения экспериментов Ерёменко

[Обучение с нуля на 13 паттернах Iris](../../Reports/StructTrainClassic/IrisColdPanel/README.md) охватывает три штатных режима совместимости, сравнение с первичными таблицами и диагностику расхождений. [Методика и команды запуска](../../Reports/StructTrainClassic/IrisColdPanel/METHOD.md).

Для штатной версии NeuroModeler и графического интерфейса доступен [режим совместимости](../../Docs/GUI/ExperimentCatalog/IrisCompatibility.ru.md). Он позволяет выполнить первичное обучение и проверку в одной конфигурации. Скрипт compatibility.py проверяет эти конфигурации без диагностических изменений в исходном коде.

[Обучение № 51 с нуля и 14 этапов дообучения № 61](TRAINING.ru.md) описано отдельно. Ниже приведены команды для проверки распознавания на готовых структурах.

Запускайте команды из корня Nmsdk. Основная проверка не использует архивы прежних сборок. Требуются Python 3.11+ и NumPy. Проверка в самом NeuroModeler выполняется без Python. [Выводы и границы применимости](../../Reports/StructTrainClassic/EremenkoReproduction/README.md).

~~~powershell
python Scripts/StructuralTraining/experiment_catalog.py --check
python Scripts/IrisReproduction/verify.py
python Scripts/IrisReproduction/verify.py --console iris-mean Mean4 Mean2022 Lag02 Lag06
~~~

Команда с ключом --console запускает каждый выбранный вариант на отдельной копии и сверяет 150 решений. Ключ --console all охватывает все 31 постановку. Для указания каталога с NeuroModelerConsole используйте --runtime. Указанная длительность 101 с относится к модельным часам. Реальный расчёт больших нейронов может занять несколько минут на вариант.

## Подготовка данных

~~~powershell
python Scripts/StructTrainAutoPreset/descriptions.py --recognition-only --write
python Scripts/IrisReproduction/install.py
python Scripts/StructuralTraining/experiment_catalog.py
python Scripts/StructuralTraining/experiment_catalog.py --check
python Scripts/IrisReproduction/verify.py
~~~

В каталоге StructuralTraining/Catalog/Profiles формируются следующие варианты.

* Mean4 содержит исходный граф iris-mean с выключенной передачей 18 синапсов. Генератор каталога сверяет оба XML и разрешает только эти изменения. Существующую копию Mean4 генератор сохраняет, чтобы обнаружить случайную правку XML при проверке.
* Для Stage01–Stage14 в сокращённую модель внесены длины и числа синапсов из файлов авторов. В режиме 1 модель строит нейрон и выполняет проверку. Тренировка выключена. Эталонные ответы используются только при сравнении.
* Lag01–Lag14 имеют те же размеры. Время передачи перенесено во входной файл. Формула приведена в отчёте. В файле редактора patterns.json исходный образец № 51 отделён от преобразованного тестового образца 51-test. В файле распознавания сохранён порядок всех 150 объектов.
* В Mean2022 размеры рассчитаны только по задержкам стимулов и пикам откликов. При выборе структуры не используются целевые классы, ответы и число опубликованных ошибок.

Файлы из Profiles входят в пакет Bin. Изменения штатных файлов экспериментов ограничены описаниями. Файлы output_data*.txt пишутся только на рабочих копиях.

## Расширенная проверка происхождения

Ниже приведена схема получения диагностических данных. Пять бинарных сборок не распространяются. Нужны их каталоги с exe и DLL из сохранённых экспериментов. Пути переопределяются переменными IRIS_RUNTIME_OLD, IRIS_RUNTIME_I, IRIS_RUNTIME_II, IRIS_RUNTIME_III и IRIS_RUNTIME_HEAD. Последняя переменная для исторической диагностики должна указывать на оригинал 1ec5785d4d до исправления чтения файла. Хеши всех пяти exe зафиксированы в runs.json. Для профильных проверок свежей версии исходные бинарные файлы не нужны.

Задайте новый IRIS_WORK под build для каждой серии. Запуски с одинаковым именем используют кеш при совпадении exe и входных файлов. Быстрые эксперименты с тремя объектами и ранней регистрацией служат только для диагностики, они не заменяют полную выборку.

~~~powershell
$env:IRIS_WORK = 'build/iris-repro-repeat'
$s = 'Scripts/IrisReproduction'
python "$s/check.py" old I II III head
python "$s/screen.py" old I II head
python "$s/profiles.py" head
python "$s/record.py" old I II head +old +I +II +head
python "$s/cold.py" head 1
python -c "import sys; sys.path.insert(0,'Scripts/IrisReproduction'); from cold import crossload; crossload('head','old'); crossload('head','head')"
python "$s/install.py" Mean2022 Lag02 Lag06
python "$s/session.py"
python "$s/file_protocol.py" head
~~~

Для session.py используется исторический драйвер на базе StructuralTrainingSession. Его можно собрать командой python Scripts/StructuralTraining/probe.py BUILD --historical в окружении разработчика Visual Studio. Ключ --probe указывает путь к драйверу. Для повторения прежней проверки нужен драйвер с библиотеками до исправления чтения. Новая версия также должна дать те же 150 решений.

Для изолированной диагностики на Windows нужен сконфигурированный и уже собранный Release Ninja, Visual Studio 2022 Community, CMake и Ninja в PATH. Путь задаётся IRIS_BUILD, стандартный вариант — build/win-vs2022-ninja-release-localqt. На дереве исходников с исправлением чтения выполняются следующие команды.

~~~powershell
python "$s/causal.py"
python "$s/epoch1.py"
python "$s/boundary.py"
python -c "import sys; sys.path.insert(0,'Scripts/IrisReproduction'); import variant as v; v.compile_units('filefix',{'NNeuronLearner':v.source('NNeuronLearner')})"
python "$s/file_protocol.py" filefix --full
python "$s/timing.py"
python "$s/evidence.py"
# Полная серия вместо двух выборочных этапов
$profiles = 1..14 | ForEach-Object { "Lag{0:D2}" -f $_ }
python "$s/install.py" @profiles
python -c "import sys; sys.path.insert(0,'Scripts/IrisReproduction'); import check; from install import root; check.runtimes['release']=check.Path('Bin/Platform/Win').resolve(); import file_protocol; file_protocol.test('release'); check.run('release','Mean4',src=root/'Mean4'); check.run('release')"
python "$s/evidence.py" --all-stages --boundary --release
~~~

Для проверки границы слияния boundary.py извлекает из Git исходные файлы 91fbfcb705, включая Core и Deploy PulseLib f467334c и изменившийся файл Core/Application/UApplication.cpp из Rdk 92beed009. Вариант merge91core включает также архивные заголовки MotionControlLib для относительных путей, проверяет зависимости компилятора на отсутствие подмены заголовков ядра PulseLib текущей версией и заново компилирует все 80 единиц трансляции ядра PulseLib, UApplication, точку входа консоли и регистрацию библиотек. Параметры Release, двоичные файлы остальных зависимостей, служебная информация о версии и Qt берутся из текущей сборки. Проверка рассчитана на приведённую версию дерева и локальное окружение Visual Studio, а не на произвольное состояние исходников в будущем. При изменении исходников нужно проверить, не расширился ли состав затронутых файлов. Параметр --boundary добавляет этот контроль в runs.json и synapses.csv.

Варианты компилируются в подкаталогах сборки, изменённые объектные файлы передаются перед статическими библиотеками. Исходные тексты модулей не перезаписываются. Скрипт causal.py удаляет только два вызова инициализации мембраны или только вызов UnInit для назначения, затем проверяет их совместное отсутствие. wave.inc снимает Init, Ready, Activity и физические связи, без изменения алгоритмов обучения. В record.py используется штатный регистратор из Fig5. Для регистрации активности всех 22 синапсов первой ветви применяется укороченная последовательность с ранним импульсом. При измерении потенциала № 51 сохранены штатные задержки.

Скрипт file_protocol.py сравнивает два целых объекта без завершающего разделителя, с пробелами и переводами строк и с обрывом третьего вектора. Проверяются ответы и размеры структуры, в том числе после перехода к следующему этапу. Для автоматической сверки со старым поведением требуется первый запуск на версии до исправления.

Команда evidence.py заново формирует таблицы и runs.json по журналам консоли и ранее измеренным ответам из Docs/GUI/ExperimentCatalog/Results. Она не изменяет авторские файлы и эталоны. Ключ --partial предназначен только для промежуточного анализа и даёт сокращённый runs.json. Сверка арифметики часов в timing.py носит поисковый характер. Исполняемый каталог и проверка verify.py не загружают результаты этого поиска.

Скрипты figures.py и report.py используют Matplotlib и python-docx. Для workbook.mjs нужен Node с доступным пакетом @oai/artifact-tool. Выполните эти три генератора после полной сборки доказательств. Для GUI используются probe.py BUILD --scenarios и study_checks.py BUILD ИМЯ_ПАПКИ v8 v9 v10 v11 paper. В каталоге результатов фиксируются действия, снимки и ошибки геометрии.
