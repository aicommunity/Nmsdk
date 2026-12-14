# Повторение проверки develop2

Приведённые команды выполняются в PowerShell из корня отдельной рабочей копии. Для новых измерений выбирается пустой каталог в .lab. Прежние XML, протоколы MATLAB и результаты 1.2.3.0 используются только для чтения. Работа с интерфейсом проводится на копиях. Вариант Qt для автоматических запусков требует доступного модуля qoffscreen и шрифтов в lib/fonts рядом с приложением.

## Сборка

Вначале получают версии сабмодулей, закреплённые в основном репозитории. Для сборки нужны поддерживаемые проектом зависимости, в том числе Qt 5 и GoogleTest. Каждый вариант можно собрать в отдельном каталоге. В используемой конфигурации включён Release, отключены WebEngine и встраиваемая языковая модель. Все проверки проводят последовательно.

~~~
$common = @('-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON',
            '-DCMAKE_AUTOGEN_PARALLEL=1','-DNMSDK_BUILD_PARALLEL_JOBS=4',
            '-DNMSDK_USE_WEBENGINE=OFF','-DRDK_LLM_BUILD_EMBEDDED=OFF',
            '-DBUILD_SHARED_LIBS=OFF')
cmake -S . -B .lab/ordinary @common -DNMSDK_EDUCATION_TEST=OFF -DNMSDK_CONTROL_TEST=OFF
cmake -S . -B .lab/measuring @common -DNMSDK_EDUCATION_TEST=ON -DNMSDK_CONTROL_TEST=OFF
cmake -S . -B .lab/controller @common -DNMSDK_EDUCATION_TEST=OFF -DNMSDK_CONTROL_TEST=ON
cmake --build .lab/ordinary -j 4 --target NeuroModeler NeuroModelerConsole
cmake --build .lab/measuring -j 4 --target NeuroModeler NeuroModelerConsole
cmake --build .lab/controller -j 4 --target NeuroModelerConsole
~~~

Для модульных проверок цели из таблицы [результатов](Regression-Results.csv) с именами Test_* собирают в обычной конфигурации и запускают по одной. Для автономных расчётов связанных пар, из консоли разработчика Visual C++ с настроенной архитектурой x64, используют следующие команды.

~~~
foreach ($name in 'N02PairTiming','N02PairSeed','CoupledCells') {
    cl /nologo /EHsc /std:c++20 /utf-8 /O2 "/Fo.lab/$name.obj" "/Fe.lab/$name.exe" "Scripts/Education/Comparison/$name.cpp"
    if ($LASTEXITCODE) {throw $name}
}
~~~

## Подготовка данных

В примере ниже для каждого варианта подготовлена отдельная копия среды Bin со стилями, описаниями, шаблонами, библиотеками и модулями Qt. Укажите относительные или абсолютные пути к этим копиям. Обычная версия служит для открытия проекта и штатного запуска. Измерительная версия использует те же вычислительные компоненты и дополнительно позволяет записать внутренние ряды, открыть справку и сохранить снимки. Для прямого сопоставления исторических схем дополнительно требуется измерительная версия консоли 1.2.3.0. Для проекта 2022 года достаточно записей соответствующих таблиц выпуска, уже включённых в основной репозиторий.

Рекомендуется Python 3.11 или новее с зависимостями скриптов Scripts/Education, включая NumPy, lxml и psutil. Установленный MATLAB для повторения данной проверки не требуется. В переменной $matlab указывается родительский каталог семи архивов записей Simulink. В $archive указывается каталог исходных опытов с XML и контрольными записями trace.tsv. В отдельной исследовательской копии эти файлы входят в History-Inputs.zip. Для запуска их распаковывают с сохранением каталогов. Группы и частоты определяются по [карте](../Neuron-Models-Comparison/Model-History/Selection.csv), а путь к входам — функцией source_group.

~~~
$env:PYTHONPATH = "$(Resolve-Path Scripts/Education/Comparison);$(Resolve-Path Scripts/Education);$env:PYTHONPATH"
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$out = '.lab/check-replay'
$matlab = '.lab/input/Simulink'
$archive = '.lab/input/History'
$regular = '.lab/copy-ordinary/Bin/Platform/Win'
$capture = '.lab/copy-measuring/Bin/Platform/Win'
$controller = '.lab/copy-controller/Bin/Platform/Win/NeuroModelerConsole.exe'
$release = '.lab/copy-release/Bin/Platform/Win/NeuroModelerConsole.exe'
$console = "$capture/NeuroModelerConsole.exe"
$gui = "$capture/NeuroModeler.exe"
$test = 'Scripts/Develop2'
~~~

## Последовательность

Переходить к очередной строке следует после успешного завершения предыдущей. Утверждения Python включены. В режиме оптимизации с отключёнными утверждениями проверка недопустима. Завершённые группы в том же каталоге допускают пересчёт таблицы только при совпадении контрольных сумм. При смене исполняемых файлов или условий требуется новый каталог.

~~~
python "$test/check_bin.py"
python "$test/control.py" .lab/check-control "$regular/NeuroModelerConsole.exe" $controller
python "$test/verify_references.py" $matlab $out
python "$test/validate.py" samples $out --console $console --gui $gui --regular "$regular/NeuroModeler.exe"
python "$test/parameters.py" $out
python "$test/watch.py" $out $gui "$capture/lib/fonts" dark N02Inputs N02Rate N02Tree
python "$test/watch.py" $out $gui "$capture/lib/fonts" light-single N02Inputs N02Rate N02Tree
python "$test/validate.py" matrix $out --console $console
python "$test/common64.py" $out
python "$test/validate.py" history $out --console $console --archive $archive --baseline $release
python "$test/paired.py" $out
~~~

Матрица и проверка проектов не зависят друг от друга. Модуль history повторно использует измерения C2 на 32 кГц из матрицы при совпадении постановки. В проверке 64 кГц из новых массивов заново рассчитываются таблицы сравнения с MATLAB, независимые численные проверки Python и расстояние до оцифрованных точек. Временная привязка следует фактическому фронту входного сигнала. Никакая выравнивающая поправка к кривым не подбирается.

После расчёта проверяют сохранённые снимки схем, вкладок наблюдения и справки. Для визуальной оценки важно, чтобы в окно наблюдения попадал интервал действия стимула. При малом размере окна Qt может сокращать текст длинных подписей. Исходные имена сигналов следует сверять с данными Interface.xml и протоколами измерения.
