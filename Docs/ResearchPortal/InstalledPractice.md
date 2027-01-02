# Занятие 10. Источник импульсов в установленном NeuroModeler / Lesson 10. A pulse source in an installed NeuroModeler

## RU

Рассмотрим, как один и тот же проект ведёт себя при изменении реализации источника. Сначала предскажем форму сигнала, затем измерим её в установленном приложении. После этого отдельно проверим вычисление отсчёта на C++17 и изменим выход компонента на C++20. Для первого измерения компилятор не нужен.

В обновлённом занятии веб-портала для приведённых ниже команд выберите «Архив 0.0.0.20». Для работы [по описи другого комплекта](CoherentBuild.md) сначала проверьте совместимость своей поставки. Не переносите в неё контрольные суммы из этого руководства.

### 1. Выберите маршрут

Руководство относится к испытательным модульным комплектам **Full и Lite 0.0.0.20**. Full содержит архивы компонентов. Для Lite требуется отдельно подтверждённый источник загрузки. Способ получения файлов и состав установки выбираются независимо. В Standalone этого практикума нет.

| Установленный состав | Как работать |
|---|---|
| Все разделы | Откройте «Курс» → занятие 10, если хотите проверить прогноз в браузере. Для расчёта перейдите к шагу 2. |
| Выбран один Developer | Мастер добавляет Проектировщик и консоль. Пример входит в Developer. Можно выполнить все шаги ниже без портала и без отдельного раздела примеров. |
| Developer отсутствует | Закройте приложения. В [мастере](../../Packaging/Installer/README.md) выберите изменение состава, сохраните нужные флажки, добавьте Developer, проверьте план и подтвердите изменение. Аналогично добавляется «Курс». |

При новой установке выберите в мастере весь комплект или только Developer. Каждое изменение состава требует повторной проверки и чтения нового идентификатора. Для установленного практикума Python не требуется. Если компилятора нет, выполните шаги 1–4. В Linux отдельные инструменты шага 6 позволяют пройти и шаг 5. Внутри комплекта приложения сохраняют номера 0.0.0.9 в Windows и 0.0.0.7 в Linux.

### 2. Проверьте установку

Сверьте архив, установщик и в Linux сценарий запуска по [описи испытаний](InstalledLauncher.json) из независимо проверенного источника. Команды ниже относятся только к этим двум редакциям для Windows x64 и Linux x86-64. `Pin` или `PIN` содержит SHA-256 файла `layout.json`. Подтверждение нельзя брать из самой проверяемой копии. Контрольная сумма позволяет проверить совпадение байтов. Вопрос о подписи издателя она не решает.

Работайте от обычного пользователя. В одной сессии своего терминала подставьте абсолютные пути. `NM` задаёт корень установки, `Media` или `MEDIA` — распакованный Full либо Lite. В Linux сохраните права на исполнение. Для `Lab` или `LAB` выберите новое имя в личной папке вне установки. В Windows в примере уже существует доступный для записи каталог `C:\Lab`. Для личных данных укажите прежнюю папку NeuroModeler или новое имя. Её создаст программа запуска. При неожиданном ненулевом коде остановитесь.

**Windows, PowerShell**

```powershell
$NM = "$HOME\NeuroModeler"
$Media = 'C:\Lab\Full'
$Data = "$HOME\NeuroModelerData"
$Lab = 'C:/Lab/Practice01'
$Pin = '101b4f75dade23f27d7fa0572a9d3c9fd4fe9dcbf3b6f37ad811c01d5ce48047'
& "$Media\NeuroModelerSetup.exe" check --root $NM --target win-x64-qt5 --approved $Pin --json
```

**Linux, Bash**

```bash
NM="$HOME/NeuroModeler"
MEDIA="$HOME/Full"
DATA="$HOME/NeuroModelerData"
LAB="$HOME/Practice01"
PIN=dcd9a0ae46441eefff4e86e39c4f7769393f161dd90897ccc56db0a692661eb6
"$MEDIA/StartNeuroModeler" check --root "$NM" --target linux-x64-qt6 --approved "$PIN" --json
```

Убедитесь, что команда вернула 0. В итоговой строке проверьте `"developer":true` и имена `developer`, `designer`, `console` в `installed`. Скопируйте значение `activation` целиком, без кавычек, для ввода на следующем шаге. Это идентификатор выбранного состава, 65 символов. При наличии подтверждённого отчёта для действующей установки можно взять значение из него и работать без носителя. [Правила запуска](../../Packaging/Launcher/README.md) действуют и после обновления.

### 3. Составьте прогноз и получите контрольный ряд

В проекте `Example01` выход `Stimulus.Output` класса `NCoursePulse` соединён с `Recorder.InputMatrixData`. Регистратор записывает безразмерный уровень сигнала. По этому ряду нельзя судить о разрядах нейрона.

| Свойство | Значение | Ограничение |
|---|---:|---|
| `StartTick` | 2 | Целый номер первого активного такта от нуля |
| `PeriodTicks` | 8 | Целое число тактов от 1 |
| `WidthTicks` | 3 | Целое число от 1 до `PeriodTicks` включительно |
| `Amplitude` | 0,75 | Конечное число от 0 до 1 |

После сброса источник вызывается один раз за такт. До такта 2 выход нулевой. Далее найдите остаток от деления `k − 2` на 8 для каждого номера `k`. Если остаток меньше 3, на выходе заданная амплитуда, иначе ноль. Запишите прогноз на такты от 0 до 23, в том числе для первой правой границы. При 1 000 Гц расчёт длится 0,024 с.

Выполните один из двух блоков. Программа запуска проверяет состав. Аргумент `--edition developer` задаёт ожидаемый состав, а роль `developer-console` выбирает консоль с учебным классом. Для эксперимента используется копия всей папки проекта вместе с относительными ссылками. Установленные файлы оставьте без изменений.

**Windows**

```powershell
$ID = Read-Host 'activation'
if ($ID -cnotmatch '^[0-9a-f]{64}d$') { throw 'activation' }
$Program = "$NM\versions\$ID\program"
$Launcher = "$NM\NeuroModelerLauncher.exe"
if (!(Test-Path -LiteralPath $Launcher)) { $Launcher = "$Program\NeuroModelerLauncher.exe" }
if ((Get-FileHash -LiteralPath $Launcher -Algorithm SHA256).Hash -ne
    'fa5c2de6f8c0685b413f1afbac26d6e3e11086d9f456abc54df74c96150d5d48') { throw 'Launcher SHA-256' }
$Base = @('--root',$NM,'--data',$Data,'--target','win-x64-qt5',
          '--approved',$Pin,'--edition','developer','--activation',$ID)
New-Item -ItemType Directory -Path $Lab -ErrorAction Stop | Out-Null
Copy-Item "$Program\Developer\PulseExample" "$Lab/Sample01" -Recurse -ErrorAction Stop
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model01" -Recurse -ErrorAction Stop
$Config = "$Lab/Model01/project.ini"
& $Launcher @Base developer-console '--' --check-config $Config
if ($LASTEXITCODE -ne 0) { throw 'check-config' }
& $Launcher @Base developer-console '--' --config $Config --start-calc --calc-time 0.024 --exit-after-calc
if ($LASTEXITCODE -ne 0) { throw 'calculation' }
Get-Content "$Lab/Model01/StatisticLog/Stimulus.Output.txt"
```

**Linux**

```bash
read -r -p 'activation: ' ID
PROGRAM="$NM/versions/$ID/program"
LAUNCHER="$NM/NeuroModelerLauncher"
if [ ! -f "$LAUNCHER" ]; then LAUNCHER="$PROGRAM/NeuroModelerLauncher"; fi
BASE=(--root "$NM" --data "$DATA" --target linux-x64-qt6
      --approved "$PIN" --edition developer --activation "$ID")
[[ $ID =~ ^[0-9a-f]{64}d$ ]] &&
  printf '%s  %s\n' 9c624138b85abf7e181d25c38c7764d5bfc33148728de24b732aecbe2cf979d9 "$LAUNCHER" |
  sha256sum -c - &&
  mkdir -m 700 "$LAB" &&
  cp -R "$PROGRAM/Developer/PulseExample" "$LAB/Sample01" &&
  cp -R "$LAB/Sample01/Example01" "$LAB/Model01" &&
  CONFIG="$LAB/Model01/project.ini" &&
  "$LAUNCHER" "${BASE[@]}" developer-console -- --check-config "$CONFIG" &&
  "$LAUNCHER" "${BASE[@]}" developer-console -- --config "$CONFIG" --start-calc --calc-time 0.024 --exit-after-calc &&
  cat "$LAB/Model01/StatisticLog/Stimulus.Output.txt"
```

Сверьте все 24 строки `Model01/StatisticLog/Stimulus.Output.txt`. Первый столбец содержит такты от 0 до 23, второй — время начала такта `k/1000` в секундах с допустимым отклонением 10⁻¹² с. Последняя отметка равна 0,023 с. В третьем столбце на тактах **2–4, 10–12 и 18–20** должно быть ровно **0,75**, на остальных 15 тактах — ноль. Длительность одного импульса равна 3 мс. Сохраните ряд отдельно до повторного расчёта.

Если установлен курс, для чтения запустите `& $Launcher @Base portal '--' --port 0` в PowerShell или `"$LAUNCHER" "${BASE[@]}" portal -- --port 0` в Bash. Откройте напечатанный локальный адрес и выберите `#course/10`. Затем завершите процесс портала. Управление расчётами через браузер для этого задания не требуется.

### 4. Проверьте связь и сохранение в Проектировщике

**Windows**

```powershell
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model02" -Recurse -ErrorAction Stop
& $Launcher @Base developer-gui '--' --scenario designer --config "$Lab/Model02/project.ini"
```

**Linux** с X11 или Xwayland и доступными шрифтами

```bash
cp -R "$LAB/Sample01/Example01" "$LAB/Model02" &&
  "$LAUNCHER" "${BASE[@]}" developer-gui -- --scenario designer --config "$LAB/Model02/project.ini"
```

Найдите класс в палитре. Проверьте четыре свойства и связь источника с регистратором. Сбросьте модель, выполните 24 такта, сравните ряд в `Model02` с контрольным. Сохраните проект и закройте окно. Повторите только команду запуска Проектировщика, сохранив ту же копию. Снова проверьте свойства, связь и ряд после сброса. При переносе между системами обозначения типов в XML могут различаться.

Проверьте две разные причины отказа на отдельных свежих копиях `Example01`.

- В команде `--check-config` замените роль `developer-console` на `console`, сохранив `--edition developer`. Обычная консоль должна сообщить об отсутствии `NCoursePulse` и вернуть 1.
- В учебном Проектировщике задайте `WidthTicks=9` при `PeriodTicks=8`. Проверьте диагностику при построении и сбросе. Даже при коде 0 от `--check-config` такую форму принимать нельзя. Проверка загрузки проекта и связей недостаточна для проверки параметров и значений сигнала.

### 5. Проверьте границу импульса на C++17

Понадобятся CMake с CTest версии 3.16 или новее и компилятор C++17. В Windows используйте среду Visual C++ для x64. В обоих терминалах выполните следующие команды с переменными шага 3. В PowerShell регистр имён переменных несущественен.

```sh
cd "$LAB/Sample01"
cmake -S . -B build01 -DCMAKE_BUILD_TYPE=Release
cmake --build build01 --config Release
cd build01
ctest -C Release --output-on-failure
```

Тест `Developer.CoursePulse.Shape` сравнивает функцию из `PulseShape.h` с интервалами, независимо заполненными в `tests/Shape.cpp`. Он охватывает 2 720 сигналов по 97 отсчётов, 14 неверных форм и семь больших номеров тактов. Для этого теста не нужны Qt и регистрация компонента.

В `Sample01/PulseShape.h` замените только `< static_cast<unsigned>(width)` на `<= static_cast<unsigned>(width)`. В папке `build01` выполните `cmake --build . --config Release --clean-first` и `ctest -C Release --output-on-failure`. Ожидается отказ с сообщением `different sample`. Для нашего проекта ошибка добавила бы активные такты 5, 13 и 21. Восстановите строгую границу и повторите сборку и тест. Ожидаемая последовательность кодов CTest — 0, 8, 0. Изменения в этой копии не влияют на установленный класс.

### 6. Измените реализацию класса на C++20

Цель второго эксперимента — уменьшить уровень вдвое при неизменных параметрах проекта. Понадобятся материалы `Developer/Rebuild`. Учебная сборка использует готовые объектные файлы и разрешает подставить собственный `NCoursePulse.h`. Компилируйте только проверенный вами код. Для каждой сборки нужно новое имя папки. При несовпадении версии или контрольной суммы остановитесь, не меняя опись и рецепт.

**Windows.** Нужны CMake 3.21 или новее и [совместимая среда](../../Packaging/Relink/SDK/Exercise.md) с MSVC 14.52.37025 x64, Windows SDK 10.0.26100.0 и английским выводом компоновщика. Рецепт соответствует Qt 5.15.2. Используйте короткий абсолютный путь `$Lab` с прямыми косыми чертами. Проверка `CHECK_ONLY` сверяет материалы, совместимость компилятора проверяется при сборке.

Перед сборкой выполните [проверку средств Windows](WindowsDeveloper.md) из папки с отдельным сверенным файлом `CheckDeveloper.cmake`. Папка `C:/Lab/Check01` должна отсутствовать.

```powershell
cmake '-DOUTPUT=C:/Lab/Check01' -P CheckDeveloper.cmake
```

Сохраните `Check01/check.json`. Проверяются четыре инструмента и 13 системных библиотек, затем компилируется и компонуется пробная программа x64. Она не запускается. При успехе переходите к сборке контрольного класса.

```powershell
Set-Location "$Program\Developer\Rebuild"
cmake -DCHECK_ONLY=ON -P Build.cmake
cmake "-DOUTPUT=$Lab/Control01" -P Build.cmake
Copy-Item "$Program\Developer\PulseExample\NCoursePulse.h" "$Lab/NCoursePulse.h" -ErrorAction Stop
```

**Linux.** Для проверенного варианта на Ubuntu Base 22.04.5, 24.04.5 и 26.04.1 нужен отдельный внутренний архив [DeveloperTools](DeveloperTools.md). Full и Lite его не содержат. Поместите проверенный `DeveloperTools.tar.gz` в `$LAB`. Нужны Bash, системные утилиты, файловая система с правом исполнения и разрешённые пользовательские пространства имён. Используйте чистое окружение загрузчика, без заданных `LD_LIBRARY_PATH`, `LD_PRELOAD` и `LD_AUDIT`. Оставьте распакованный комплект доступным только для чтения. В комплекте применены GCC 11.4.0, GNU ld 2.38 и glibc 2.35 для сборки с Qt 6.2.4.

```bash
cd "$LAB"
printf '%s  %s\n' 1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507 DeveloperTools.tar.gz |
  sha256sum -c - &&
  tar -xzf DeveloperTools.tar.gz
T="$LAB/DeveloperTools/BuildDeveloper"
"$T" check "$PROGRAM" "$LAB/Check01"
"$T" shape "$PROGRAM" "$LAB/Shape01"
```

Вариант `shape` заменяет шаг 5, если собственного компилятора нет. Для проверки границы передавайте изменённый и восстановленный заголовки четвёртым аргументом, например `"$T" shape "$PROGRAM" "$LAB/Shape02" "$LAB/Sample01/PulseShape.h"`. Для повтора выберите `Shape03`.

```bash
"$T" build "$PROGRAM" "$LAB/Control01"
cp "$PROGRAM/Developer/PulseExample/NCoursePulse.h" "$LAB/NCoursePulse.h"
```

**Обе системы.** В личном `NCoursePulse.h` в корне рабочей папки замените только `Output(0, 0) = output;` на `Output(0, 0) = 0.5 * output;`. Оставьте `Amplitude` равной 0,75. Соберите вторую версию и проверьте регистрацию, загрузку и расчёт отдельно для каждой программы.

**Windows** из той же папки `Developer\Rebuild`

```powershell
cmake "-DOUTPUT=$Lab/Half01" "-DCOMPONENT=$Lab/NCoursePulse.h" -P Build.cmake
foreach ($Mode in 'Control01','Half01') {
    $Run = "$Lab/$Mode"
    Set-Location "$Run/Build/runtime"
    .\PublicRegistryProbe.exe ..\..\Kit\Assets
    if ($LASTEXITCODE -ne 0) { throw 'probe' }
    Copy-Item "$Run/Build/Example01" "$Run/Model01" -Recurse -ErrorAction Stop
    $Cfg = "$Run/Model01/project.ini"
    .\NeuroModelerConsole.exe --check-config $Cfg
    if ($LASTEXITCODE -ne 0) { throw 'check-config' }
    .\NeuroModelerConsole.exe --config $Cfg --start-calc --calc-time 0.024 --exit-after-calc --save-project
    if ($LASTEXITCODE -ne 0) { throw 'calculation' }
    Get-Content "$Run/Model01/StatisticLog/Stimulus.Output.txt"
}
```

**Linux**

```bash
"$T" build "$PROGRAM" "$LAB/Half01" "$LAB/NCoursePulse.h"
(
  set -e
  for mode in Control01 Half01; do
    run="$LAB/$mode/Run01"
    "$run/RunDeveloper" probe
    cp -R "$run/Build/Example01" "$LAB/$mode/Model01"
    cfg="$LAB/$mode/Model01/project.ini"
    "$run/RunDeveloper" console --check-config "$cfg"
    "$run/RunDeveloper" console --config "$cfg" --start-calc --calc-time 0.024 --exit-after-calc --save-project
    cat "$LAB/$mode/Model01/StatisticLog/Stimulus.Output.txt"
  done
)
```

После сохранения в одной системе сравните попарно по SHA-256 пять файлов из двух папок `Model01`. В [испытании Linux](DeveloperTools.md) у контрольного и изменённого вариантов совпали все пять — `project.ini`, `Model_00.xml`, `Parameters_00.xml`, `Interface.xml` и `README.md`. Консоль сохраняет конфигурацию, оставляя прежнее описание интерфейса. При сравнении разных платформ сначала проверьте смысловое совпадение свойств и связей.

Сопоставьте записи `Control01/Model01` и `Half01/Model01` по правилу шага 3. На девяти активных тактах теперь ожидаются **0,75** и **0,375** соответственно. Остальные 15 отсчётов в обеих записях нулевые. Множитель применяется после вычисления формы, поэтому не меняет фазу, длительность и значение свойства в проекте.

Для повторения шага 4 возьмите новые копии `Build/Example01`. В Windows из соответствующей `Build/runtime` запустите `.\NeuroModeler.exe --scenario designer --config "$Cfg"`. В Linux используйте `"$run/RunDeveloper" gui --scenario designer --config "$cfg"` без разделителя `--`. Подставляйте пути к новой копии и программе своего варианта. Личные программы оставьте вне установки.

Для каждого варианта сохраните отдельную запись эксперимента. Укажите систему, идентификатор установки, параметры и вывод о границах импульсов. Приложите использованный `NCoursePulse.h` (для контроля из `Sample01`, для изменённого варианта из корня рабочей папки), отчёт `Build/result.json` в Windows либо `Run01/Build/build.json` в Linux и измеренный `Stimulus.Output.txt`. Запишите в одной строке контрольные суммы SHA-256 заголовка, отчёта сборки, запущенной программы и ряда. Для сверки каждого файла используйте `Get-FileHash -Algorithm SHA256 -LiteralPath $Path` в PowerShell или `sha256sum "$path"` в Bash, указав его полный путь. Только по файлам проекта восстановить множитель в коде нельзя.

### Как сверить измерения в браузере

В обновлённом портале откройте занятие 10. В разделе «Сборка» выберите «Установленный Developer» и свою систему. Разверните нужный шаг. Команды для первого расчёта соответствуют проверенным комплектам 0.0.0.20. Архивы этих комплектов сохранены без изменений. В исходной поставке 0.0.0.20 вкладка «Протокол» читает только `summary.json`. Для новой формы нужна новая сборка портала.

1. Во вкладке «Протокол» выберите «Исходный класс». Откройте `StatisticLog/Stimulus.Output.txt` из рабочей копии. Для первого сравнения подойдёт результат шага 3.
2. Выберите на графике такты 4 и 5. Объясните, почему между ними уровень падает с 0,75 до нуля. Сравните с прогнозом для тактов 12 и 13.
3. Если выполнили шаг 6, откройте исходный ряд из `Control01`. После успешной проверки нажмите «Сравнить с записью Half01» и выберите второй файл из `Half01`. Слева в каждом такте показано исходное измерение, справа второе. Сопоставьте такты 1, 2, 4 и 5. Изменились девять значений из 24, первое на такте 2. На такте 4 видны 0,75 и 0,375, на такте 5 оба уровня нулевые. Границы импульсов совпали.
4. Для проверки метода выберите через ту же кнопку исходный ряд ещё раз. Оба ряда совпадут, а условие уменьшения уровня вдвое окажется нарушено. Объясните, почему одинаковый результат можно получить, изменив код или изменив параметр `Amplitude`. Какой вариант исключает сравнение параметров в двух копиях проекта?
5. Выберите «Выход вдвое меньше». Останется только исходная запись, первое расхождение с новым прогнозом появится на такте 2. Загрузите `Half01` как единственный ряд. Все 24 значения должны совпасть с прогнозом. Нажмите «Убрать измерения». Данные остаются в ваших файлах. Тетрадь курса не меняется.

Проверка читает файл до 16 КиБ в браузере. Для каждого такта сверяются номер, время начала и выход. Допускаются десятичная точка и запятая. Ошибка в строке или времени требует проверки исходной записи. Расхождение с прогнозом требует сверки параметров, программы и сброса. По форме сигнала нельзя установить происхождение файла.

### 7. Когда нужны полные исходники

Для регистрации другого класса, изменения движка или получения `summary.json` для вкладки «Протокол» перейдите к [руководству исходного проекта](../../Developer/PulseExample/README.md). Подберите соответствующую редакцию с подмодулями по `Developer/PulseExample/SourceVersion.json`. Команды варианта «Полные исходники» выполняются из корня полного проекта. Файл `CMakeLists.txt` установленного примера предназначен для шага 5. Копировать его в исходный проект нельзя.

Подготовьте C++20, Qt, зависимости проекта, Ninja и для полной проверки Python 3.10 или новее и модуль Qt `offscreen`. В разных каталогах соберите обычную консоль с `NMSDK_DEVELOPER_EXAMPLE=OFF` и учебные приложения с `NMSDK_DEVELOPER_EXAMPLE=ON`. Для исходной амплитуды выполните [roundtrip.py](../../Developer/PulseExample/tests/roundtrip.py) с `--console`, `--gui`, `--standard` и `--out evidence01` согласно руководству. Из рассмотренных способов только этот даёт ожидаемый `evidence01/summary.json`.

Форма «Протокол полной сборки» читает файл объёмом до 16 КиБ локально. Она сверяет входные данные, отрицательные случаи и три ряда по 24 отсчёта при сохранении и повторном открытии в консоли и Проектировщике. Проверка подтверждает согласованность представленного протокола. Для недопустимой ширины обязательно явное сообщение компонента в `invalid-width/log.txt`. Код команды `--check-config` сам по себе не подтверждает, что проверена именно ширина. Отдельно проверьте отказ при построении и сбросе. По протоколу одному нельзя установить факт исполнения программы. Ряд с уровнем 0,375 и отчёты компоновки нужны для отдельного сравнения. Они не подходят для этой формы. Результат в тетрадь не записывается.

---

## EN

Consider how changing the implementation of a source affects the same model. First predict the waveform and measure it with the installed application. Then test the sample calculation separately in C++17 and modify the component output in C++20. The first measurement needs no compiler.

### 1. Choose a route

This guide covers the **Full and Lite 0.0.0.20** modular trial media. Full carries the component archives. Lite needs a separately approved download source. The delivery method and the installed selection are independent. Standalone does not include this exercise.

| Installed selection | How to proceed |
|---|---|
| All sections | Open Course → lesson 10 for the optional browser prediction exercise. Continue to step 2 for the calculation. |
| Only Developer selected | Setup adds Designer and the console. Developer includes the example. All the steps below can be completed without the portal or the separate examples section. |
| Developer missing | Close the applications. Choose the option to change the selection in [Setup](../../Packaging/Installer/README.md), retain the sections you need, add Developer, review the plan and confirm the change. Use the same procedure to add Course. |

For a new installation, select all sections or just Developer in the wizard. Check the installation and obtain the new activation identifier after each change. The installed exercise requires no Python. Without a compiler, complete steps 1–4. On Linux the separate tools in step 6 also cover step 5. The applications in these packages retain version 0.0.0.9 on Windows and 0.0.0.7 on Linux.

### 2. Verify the installation

Check the archive, installer and, on Linux, the start script against an independently verified copy of the [trial inventory](InstalledLauncher.json). The commands below apply only to these Windows x64 and Linux x86-64 builds. `Pin` or `PIN` is the SHA-256 digest of `layout.json`. Do not obtain approval from the copy being checked. A matching digest confirms byte equality. Publisher signature verification is a separate matter.

Work as an ordinary user. In a single terminal session, substitute your absolute paths. `NM` is the installation root. `Media` or `MEDIA` points to the extracted Full or Lite folder. Preserve execute permissions on Linux. For `Lab` or `LAB`, choose a new directory name in a private folder outside the installation. The Windows example assumes an existing writable `C:\Lab`. For personal data, specify your previous NeuroModeler data directory or a new name. The launcher creates the latter. Stop on any unexpected nonzero exit code.

**Windows, PowerShell**

```powershell
$NM = "$HOME\NeuroModeler"
$Media = 'C:\Lab\Full'
$Data = "$HOME\NeuroModelerData"
$Lab = 'C:/Lab/Practice01'
$Pin = '101b4f75dade23f27d7fa0572a9d3c9fd4fe9dcbf3b6f37ad811c01d5ce48047'
& "$Media\NeuroModelerSetup.exe" check --root $NM --target win-x64-qt5 --approved $Pin --json
```

**Linux, Bash**

```bash
NM="$HOME/NeuroModeler"
MEDIA="$HOME/Full"
DATA="$HOME/NeuroModelerData"
LAB="$HOME/Practice01"
PIN=dcd9a0ae46441eefff4e86e39c4f7769393f161dd90897ccc56db0a692661eb6
"$MEDIA/StartNeuroModeler" check --root "$NM" --target linux-x64-qt6 --approved "$PIN" --json
```

Check for exit code 0 and a final report with `"developer":true` and `developer`, `designer` and `console` in `installed`. Copy the full `activation` value without the quotes for the next step. This 65-character identifier describes the active selection. With a verified report for the current installation, you can obtain it there and work without the installation media. The [launch rules](../../Packaging/Launcher/README.md) also apply after an update.

### 3. Predict and measure the reference signal

In `Example01`, the `NCoursePulse` instance feeds `Stimulus.Output` into `Recorder.InputMatrixData`. The recorder measures a dimensionless signal level. This trace gives no evidence of neuronal firing.

| Property | Value | Constraint |
|---|---:|---|
| `StartTick` | 2 | Nonnegative integer index of the first active tick |
| `PeriodTicks` | 8 | Integer tick count of at least 1 |
| `WidthTicks` | 3 | Integer between 1 and `PeriodTicks` inclusive |
| `Amplitude` | 0.75 | Finite value between 0 and 1 inclusive |

After reset the source is called once per tick. The output is zero before tick 2. From tick 2 onwards, compute the remainder of `k − 2` divided by 8 for each index `k`. A remainder below 3 gives the specified amplitude, otherwise the output is zero. Predict ticks 0 through 23, including the first right boundary. At 1,000 Hz the run lasts 0.024 s.

Run one of the following blocks. The launcher checks the selection. `--edition developer` specifies the expected installation and the `developer-console` role selects the console with the teaching component. Use a copy of the entire project folder to preserve relative references. Leave the installed files unchanged.

**Windows**

```powershell
$ID = Read-Host 'activation'
if ($ID -cnotmatch '^[0-9a-f]{64}d$') { throw 'activation' }
$Program = "$NM\versions\$ID\program"
$Launcher = "$NM\NeuroModelerLauncher.exe"
if (!(Test-Path -LiteralPath $Launcher)) { $Launcher = "$Program\NeuroModelerLauncher.exe" }
if ((Get-FileHash -LiteralPath $Launcher -Algorithm SHA256).Hash -ne
    'fa5c2de6f8c0685b413f1afbac26d6e3e11086d9f456abc54df74c96150d5d48') { throw 'Launcher SHA-256' }
$Base = @('--root',$NM,'--data',$Data,'--target','win-x64-qt5',
          '--approved',$Pin,'--edition','developer','--activation',$ID)
New-Item -ItemType Directory -Path $Lab -ErrorAction Stop | Out-Null
Copy-Item "$Program\Developer\PulseExample" "$Lab/Sample01" -Recurse -ErrorAction Stop
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model01" -Recurse -ErrorAction Stop
$Config = "$Lab/Model01/project.ini"
& $Launcher @Base developer-console '--' --check-config $Config
if ($LASTEXITCODE -ne 0) { throw 'check-config' }
& $Launcher @Base developer-console '--' --config $Config --start-calc --calc-time 0.024 --exit-after-calc
if ($LASTEXITCODE -ne 0) { throw 'calculation' }
Get-Content "$Lab/Model01/StatisticLog/Stimulus.Output.txt"
```

**Linux**

```bash
read -r -p 'activation: ' ID
PROGRAM="$NM/versions/$ID/program"
LAUNCHER="$NM/NeuroModelerLauncher"
if [ ! -f "$LAUNCHER" ]; then LAUNCHER="$PROGRAM/NeuroModelerLauncher"; fi
BASE=(--root "$NM" --data "$DATA" --target linux-x64-qt6
      --approved "$PIN" --edition developer --activation "$ID")
[[ $ID =~ ^[0-9a-f]{64}d$ ]] &&
  printf '%s  %s\n' 9c624138b85abf7e181d25c38c7764d5bfc33148728de24b732aecbe2cf979d9 "$LAUNCHER" |
  sha256sum -c - &&
  mkdir -m 700 "$LAB" &&
  cp -R "$PROGRAM/Developer/PulseExample" "$LAB/Sample01" &&
  cp -R "$LAB/Sample01/Example01" "$LAB/Model01" &&
  CONFIG="$LAB/Model01/project.ini" &&
  "$LAUNCHER" "${BASE[@]}" developer-console -- --check-config "$CONFIG" &&
  "$LAUNCHER" "${BASE[@]}" developer-console -- --config "$CONFIG" --start-calc --calc-time 0.024 --exit-after-calc &&
  cat "$LAB/Model01/StatisticLog/Stimulus.Output.txt"
```

Compare all 24 rows in `Model01/StatisticLog/Stimulus.Output.txt`. Column one gives ticks 0 through 23. Column two gives the start time `k/1000` in seconds, with a tolerance of 10⁻¹² s. The last timestamp is 0.023 s. Column three should give exactly **0.75** on ticks **2–4, 10–12 and 18–20**, and zero on the other 15 ticks. One pulse lasts 3 ms. Save a separate copy of the trace before running again.

If Course is installed, start the reader with `& $Launcher @Base portal '--' --port 0` in PowerShell or `"$LAUNCHER" "${BASE[@]}" portal -- --port 0` in Bash. Open the printed local address and select `#course/10`. Stop the portal process afterwards. Browser-based control of calculations is unnecessary for this exercise.

### 4. Check the connection and save the project in Designer

**Windows**

```powershell
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model02" -Recurse -ErrorAction Stop
& $Launcher @Base developer-gui '--' --scenario designer --config "$Lab/Model02/project.ini"
```

**Linux** with X11 or Xwayland and available fonts

```bash
cp -R "$LAB/Sample01/Example01" "$LAB/Model02" &&
  "$LAUNCHER" "${BASE[@]}" developer-gui -- --scenario designer --config "$LAB/Model02/project.ini"
```

Locate the class in the palette. Check the four properties and the connection from the source to the recorder. Reset the model, run 24 ticks and compare the trace in `Model02` with the reference. Save the project and close the window. Repeat just the last Designer launch command, keeping the same project copy. Check properties, connection and the trace after reset again. XML type labels can differ across platforms.

Investigate two different failures on separate fresh copies of `Example01`.

- In the `--check-config` command, replace the `developer-console` role with `console` and retain `--edition developer`. The standard console should report a missing `NCoursePulse` and return 1.
- In the teaching version of Designer, set `WidthTicks=9` with `PeriodTicks=8`. Check the diagnostic during model build and reset. Reject this waveform even if `--check-config` returns 0. Loading a project and checking connections alone cannot validate parameters or signal values.

### 5. Test the pulse boundary in C++17

Use CMake with CTest 3.16 or later and a C++17 compiler. On Windows use the Visual C++ x64 environment. In either terminal, run the following commands with the variables from step 3. PowerShell variable names are case-insensitive.

```sh
cd "$LAB/Sample01"
cmake -S . -B build01 -DCMAKE_BUILD_TYPE=Release
cmake --build build01 --config Release
cd build01
ctest -C Release --output-on-failure
```

The `Developer.CoursePulse.Shape` test compares the function in `PulseShape.h` with intervals populated independently in `tests/Shape.cpp`. It covers 2,720 signals of 97 samples each, 14 invalid shapes and seven large tick indices. This test needs neither Qt nor component registration.

In `Sample01/PulseShape.h` change only `< static_cast<unsigned>(width)` to `<= static_cast<unsigned>(width)`. From `build01` run `cmake --build . --config Release --clean-first` and `ctest -C Release --output-on-failure`. Expect a failure with `different sample`. In our project the error would add active ticks 5, 13 and 21. Restore the strict boundary and repeat the build and test. The expected sequence of CTest exit codes is 0, 8, 0. Edits to this copy have no effect on the installed class.

### 6. Modify the component implementation in C++20

The second experiment halves the output level while keeping the project parameters unchanged. It uses `Developer/Rebuild`. The teaching build reuses supplied object files and accepts a personal `NCoursePulse.h`. Compile only code you have reviewed. Use a new directory name for each build. If a version or digest differs, stop and leave the manifest and recipe unchanged.

**Windows.** Use CMake 3.21 or later and a [compatible environment](../../Packaging/Relink/SDK/Exercise.md) with MSVC 14.52.37025 x64, Windows SDK 10.0.26100.0 and English linker output. The recipe targets Qt 5.15.2. Use a short absolute `$Lab` path with forward slashes. `CHECK_ONLY` verifies the supplied files. The build checks compiler compatibility.

Before building, run the [Windows toolchain check](WindowsDeveloper.md) from the directory containing the separately verified `CheckDeveloper.cmake` file. The directory `C:/Lab/Check01` must not exist yet.

```powershell
cmake '-DOUTPUT=C:/Lab/Check01' -P CheckDeveloper.cmake
```

Keep `Check01/check.json`. The check verifies four tools and 13 system libraries, then compiles and links an x64 sample without executing it. Proceed to the control build only on success.

```powershell
Set-Location "$Program\Developer\Rebuild"
cmake -DCHECK_ONLY=ON -P Build.cmake
cmake "-DOUTPUT=$Lab/Control01" -P Build.cmake
Copy-Item "$Program\Developer\PulseExample\NCoursePulse.h" "$Lab/NCoursePulse.h" -ErrorAction Stop
```

**Linux.** The tested route on Ubuntu Base 22.04.5, 24.04.5 and 26.04.1 uses the separate internal [DeveloperTools archive](DeveloperTools.md). Neither Full nor Lite contains it. Place a verified copy of `DeveloperTools.tar.gz` in `$LAB`. You need Bash, system utilities, an executable filesystem and permission to use Linux user namespaces. Start with a clean loader environment, with `LD_LIBRARY_PATH`, `LD_PRELOAD` and `LD_AUDIT` unset. Keep the unpacked tools read-only. The build environment uses GCC 11.4.0, GNU ld 2.38 and glibc 2.35 for Qt 6.2.4.

```bash
cd "$LAB"
printf '%s  %s\n' 1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507 DeveloperTools.tar.gz |
  sha256sum -c - &&
  tar -xzf DeveloperTools.tar.gz
T="$LAB/DeveloperTools/BuildDeveloper"
"$T" check "$PROGRAM" "$LAB/Check01"
"$T" shape "$PROGRAM" "$LAB/Shape01"
```

Use `shape` in place of step 5 if you have no local compiler. For the boundary test, pass the modified and restored headers as the fourth argument, for example `"$T" shape "$PROGRAM" "$LAB/Shape02" "$LAB/Sample01/PulseShape.h"`. Choose `Shape03` for the repeat.

```bash
"$T" build "$PROGRAM" "$LAB/Control01"
cp "$PROGRAM/Developer/PulseExample/NCoursePulse.h" "$LAB/NCoursePulse.h"
```

**Both platforms.** In your personal `NCoursePulse.h` at the root of your working directory, change only `Output(0, 0) = output;` to `Output(0, 0) = 0.5 * output;`. Keep `Amplitude` at 0.75. Build the second version and test registration, loading and calculation separately for each program.

**Windows** from the same `Developer\Rebuild` directory

```powershell
cmake "-DOUTPUT=$Lab/Half01" "-DCOMPONENT=$Lab/NCoursePulse.h" -P Build.cmake
foreach ($Mode in 'Control01','Half01') {
    $Run = "$Lab/$Mode"
    Set-Location "$Run/Build/runtime"
    .\PublicRegistryProbe.exe ..\..\Kit\Assets
    if ($LASTEXITCODE -ne 0) { throw 'probe' }
    Copy-Item "$Run/Build/Example01" "$Run/Model01" -Recurse -ErrorAction Stop
    $Cfg = "$Run/Model01/project.ini"
    .\NeuroModelerConsole.exe --check-config $Cfg
    if ($LASTEXITCODE -ne 0) { throw 'check-config' }
    .\NeuroModelerConsole.exe --config $Cfg --start-calc --calc-time 0.024 --exit-after-calc --save-project
    if ($LASTEXITCODE -ne 0) { throw 'calculation' }
    Get-Content "$Run/Model01/StatisticLog/Stimulus.Output.txt"
}
```

**Linux**

```bash
"$T" build "$PROGRAM" "$LAB/Half01" "$LAB/NCoursePulse.h"
(
  set -e
  for mode in Control01 Half01; do
    run="$LAB/$mode/Run01"
    "$run/RunDeveloper" probe
    cp -R "$run/Build/Example01" "$LAB/$mode/Model01"
    cfg="$LAB/$mode/Model01/project.ini"
    "$run/RunDeveloper" console --check-config "$cfg"
    "$run/RunDeveloper" console --config "$cfg" --start-calc --calc-time 0.024 --exit-after-calc --save-project
    cat "$LAB/$mode/Model01/StatisticLog/Stimulus.Output.txt"
  done
)
```

After saving on the same system, compare the SHA-256 digests of the five project files pairwise between the two `Model01` directories. In the [Linux trial](DeveloperTools.md), the control and modified variants had identical copies of all five files, `project.ini`, `Model_00.xml`, `Parameters_00.xml`, `Interface.xml` and `README.md`. The console saves the configuration while retaining the existing interface description. Across platforms, first check that the properties and connections have the same meaning.

Compare `Control01/Model01` with `Half01/Model01` using the rule from step 3. Expect **0.75** and **0.375**, respectively, on the nine active ticks. The remaining 15 samples in both traces are zero. The multiplier acts after the waveform calculation, so the phase, duration and stored property value stay the same.

To repeat step 4, use fresh copies of `Build/Example01`. On Windows run `.\NeuroModeler.exe --scenario designer --config "$Cfg"` from the corresponding `Build/runtime`. On Linux use `"$run/RunDeveloper" gui --scenario designer --config "$cfg"` without the `--` separator. Set the paths to the fresh project copy and the correct application for each variant. Keep personal builds outside the installation.

Save a separate experiment record for each variant. Include the system, activation identifier, parameters and conclusions about pulse boundaries. Attach the exact `NCoursePulse.h` used (from `Sample01` for the control or the working directory root for the modified version), the `Build/result.json` report on Windows or `Run01/Build/build.json` on Linux, and the measured `Stimulus.Output.txt`. Record the SHA-256 digests of the header, build report, executable used and trace together in one row. Use `Get-FileHash -Algorithm SHA256 -LiteralPath $Path` in PowerShell or `sha256sum "$path"` in Bash for each file, substituting its full path. The project files alone cannot identify the factor applied in the code.

### Checking measurements in the browser

In the updated portal choose the installed Developer route in lesson 10 and select your operating system. The first calculation uses the tested 0.0.0.20 instructions. The original 0.0.0.20 archives still contain the earlier report form for `summary.json` only. The new form requires a rebuilt portal.

Open the Report tab, select the original class and load the working copy's `StatisticLog/Stimulus.Output.txt`. Compare ticks 4 and 5, then 12 and 13. Explain the falling edge. After a successful control check, compare it with the second recording from `Half01`. Both traces should be active on the same nine ticks and differ first at tick 2. Try selecting the control file twice to see why two identical traces fail the halving criterion. Check both models for a change to `Amplitude`. Select the halved output while keeping the control file. The first mismatch should occur at tick 2. Load the file from `Half01` to verify all 24 samples, then clear the measurements. The browser checks the tick, start time and output locally, accepting decimal points or commas. File size is limited to 16 KiB. No result is written to the workbook. Agreement alone cannot establish provenance.

### 7. When to switch to full sources

To register another class, modify the engine or produce `summary.json` for the Report tab, proceed to the [source project guide](../../Developer/PulseExample/README.md). Use `Developer/PulseExample/SourceVersion.json` to match the revision and its submodules. Run the full-source commands on the Build tab at the full project root. The installed example's `CMakeLists.txt` is for step 5. Do not copy it over the source project file.

Prepare C++20, Qt, project dependencies, Ninja and, for the complete check, Python 3.10 or later and the Qt `offscreen` plugin. In separate directories build a standard console with `NMSDK_DEVELOPER_EXAMPLE=OFF` and teaching applications with `NMSDK_DEVELOPER_EXAMPLE=ON`. With the original amplitude run [roundtrip.py](../../Developer/PulseExample/tests/roundtrip.py) with `--console`, `--gui`, `--standard` and `--out evidence01` as documented. Of the workflows in this guide, only this one produces the expected `evidence01/summary.json`.

The full build report form reads a file of up to 16 KiB locally. It checks the input data, negative cases and three traces of 24 samples each, recorded while saving the project and when reopening it in the console and Designer. This confirms consistency of the submitted report. The report must explicitly record the component’s invalid width diagnostic. A configuration check exit code alone is insufficient. Verify the Build and Reset refusals separately. The file alone cannot establish that the program ran. Keep the 0.375 trace and link reports for the separate comparison. They are unsuitable for this form. No result is recorded in the workbook.
