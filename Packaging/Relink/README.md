# Повторная сборка учебного компонента

## RU

В [практикуме](../../Docs/ResearchPortal/Delivery.md) мы проверяем, как замена одного метода C++ изменяет сигнал в том же проекте. Обычная проверка [формы импульса](../accept_course.py) использует C++17. Для регистрации класса в программе нужны C++20 и дополнительные файлы компоновки. Здесь описано внутреннее испытание сборки 0.0.0.7. В этой первой серии файлы переносились отдельно. [Испытание Developer с комплектом компоновки](SDK/README.md) описывает их включение в установку. Для воспроизведения 0.0.0.7 используйте исходную редакцию до изменения диагностики STDP, включая подмодуль PulseLib. Сценарии намеренно отклоняют профиль 0.0.0.8.

Сохраните исходные файлы в неизменном виде. В отдельной копии `NCoursePulse.h` замените только `Output(0, 0) = output;` на `Output(0, 0) = 0.5 * output;`. Программный код для компиляции должен быть проверен. Не принимайте код с сервера или из загруженного проекта автоматически. Мы собираем две версии консоли, Проектировщика и программы контроля регистрации. Сценарии сборки не запускают полученные приложения.

Используйте доверенную редакцию сценариев, контрольные суммы из независимого протокола и исходную конфигурацию Release. Все пути абсолютные, каталоги вывода новые, их родительские каталоги уже существуют. Нужны отдельные каталоги вне исходников, рабочей установки, инструментальных средств и самого набора. Прекратите последовательность при первом ненулевом коде. Изменение сборки, среды или окончания строк может нарушить точное совпадение. Для другой конфигурации потребуется отдельная проверка состава и разрешённых входных файлов.

### Проверка перед переносом набора

Проверку выполняют на компьютере, где будет собран компонент. Она применима к дополнительному набору 0.0.0.7. Сначала сверьте по доверенной ревизии состав и контрольные суммы маленького каталога проверки. Подготовьте пустое место для отчёта вне этого каталога. Указанная папка отчёта не должна существовать. Режим `--inspect-only` позволяет выяснить, каких средств не хватает. Режим `--out` повторяет проверку, компилирует и компонует небольшой пример C++20. Полученная программа не запускается. При расхождениях изучите `issues` и отложите перенос до выбора совместимой среды.

На Linux нужны [сценарий проверки](Linux/preflight.py), `relink_common.py` и [ведомость заголовков](Linux/Toolchain07.json) из одной ревизии. Команды приведены для запуска из корня проекта с Python 3.10 или новее. В первом режиме вызывается также препроцессор.

```sh
set -e
script="$PWD/Packaging/Relink/Linux/preflight.py"
pin=b4d3f2e01ab4c108e041cc7f6f45b537e6fcf702d8b227aa240f9ea0f8a05eaf
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -B "$script" --local-test --sha256 "$pin" --inspect-only
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 /usr/bin/python3 -I -B "$script" --local-test --sha256 "$pin" --out "$HOME/Probe07"
```

На Windows нужны [сценарий проверки](Windows/preflight.py), `kit.py`, `rebuild.py` и `recipe.json`. Укажите полные пути к установленному Python x64 версии 3.12 или новее и инструментам сборки. Для разбора отчёта компоновщика требуются сообщения на английском языке.

```powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$Py = 'C:\Python314\python.exe'
$Vc = 'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025'
$Sdk = 'C:\Program Files (x86)\Windows Kits\10'
$Pin = '624425ac6ad43c8c8ee028f0df6f18c9561d9233081bbee4cc6de6a7f67bb3c2'
$Check = @('-I','-B','-X','utf8','Packaging\Relink\Windows\preflight.py','--local-test','--approved',$Pin,'--vc',$Vc,'--sdk',$Sdk)
& $Py @Check --inspect-only
if ($LASTEXITCODE) { throw 'Проверьте состав среды' }
& $Py @Check --out "$HOME\Probe07"
if ($LASTEXITCODE) { throw 'Проверьте отчёт о сборке' }
```

Успешная проверка означает, что доступны проверенные инструменты и компонуется пробная программа. Для вывода о совместимости учебного класса всё ещё нужны сборка с полным набором, регистрация и сравнение сигналов.

### Linux x64

На машине подготовки использованы исходники `Source`, каталог сборки Developer с Makefiles `Build`, проверенный индекс `Layout` выпуска 0.0.0.7, индекс `Previous` и архив `Runtime` версии 0.0.0.6. Из архива взяты только 73 библиотеки, для каждой сверены размер и SHA-256 по обоим индексам. В `Tools` укажите каталог [Linux](Linux). Перед началом задайте также пути `Kit`, `Report`, `Control`, `Changed` и `Header` к набору, отчёту, двум вариантам сборки и изменённому файлу.

```sh
export LC_ALL=C.UTF-8
python3 -I -B "$Tools/prepare_relink.py" --local-test \
  --source "$Source" --build "$Build" --approval "$Tools/Approval07.json" \
  --layout "$Layout" --runtime-layout "$Previous" --runtime-zip "$Runtime" \
  --output "$Kit" --report "$Report"
```

Перенесите проверенный каталог вместе с `manifest.json`. Для повторной сборки нужны [relink.py](Linux/relink.py) и [relink_common.py](Linux/relink_common.py). Проверенная среда содержит Python 3.10, GCC 11.4.0, GNU binutils 2.38, glibc 2.35, заголовки C++20, glog и gflags. Сценарий сверяет инструментальные средства, 369 системных заголовков, размер и выравнивание пяти типов, состав и порядок компоновки. По умолчанию собираются все три программы. Для части задания укажите `--target NeuroModelerConsole`. В чистом окружении оставьте системный путь к инструментам и не задавайте дополнительные каталоги поиска библиотек и заголовков.

```sh
Pin=78909082304c40e4de6a9cd6bf616bf2989954881aedc3fa7f6c62c131dd33be
python3 -I -B "$Tools/relink.py" --local-test --kit "$Kit" --sha256 "$Pin" --out "$Control"
python3 -I -B "$Tools/relink.py" --local-test --kit "$Kit" --sha256 "$Pin" --out "$Changed" --subject "$Header"
```

Сверьте `build.json` в обеих папках. В контрольном варианте ожидаются три значения `matchesApprovedImage=true`. В изменённом варианте должны измениться хеши всех трёх программ. При переносе с L12 на L11 установленный Qt 6 не потребовался. Для запуска без экрана дополнительно использовали внешний модуль Qt 6.2.4 и отдельно взятую обычную консоль для проверки отсутствия класса. Сборка и запуск выполнялись в разных изолированных каталогах.

### Windows x64

Укажите путь `$Py` к установленному Python 3.12 или новее, `$Script` к [kit.py](Windows/kit.py), `$Vc` к каталогу MSVC 14.52.37025 с английской диагностикой и `$Sdk` к корню Windows Kits 10 с SDK 10.0.26100.0. Нужны короткие локальные пути и отдельная рабочая папка. Проверены пути с пробелами. На подготовительной машине требуются исходники, сборка Developer с Ninja, Qt 5.15.2, каталог зависимостей, план и архив Full именно этой версии. На втором этапе достаточно набора, доверенного сценария управления и проверенной инструментальной среды.

```powershell
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$Flags = @('-I', '-B', '-X', 'utf8')
$Pin = '624425ac6ad43c8c8ee028f0df6f18c9561d9233081bbee4cc6de6a7f67bb3c2'
$Common = @('--local-test', '--approved', $Pin, '--vc', $Vc, '--sdk', $Sdk)
$Inputs = @('--source', $Source, '--build', $Build, '--qt', $Qt, '--deps', $Deps,
            '--plan', $Plan, '--full', $Full)
& $Py @Flags $Script plan @Common @Inputs
& $Py @Flags $Script stage @Common @Inputs --kit $Kit
& $Py @Flags $Script verify @Common --kit $Kit
& $Py @Flags $Script build @Common --kit $Kit --out $Control
& $Py @Flags $Script build @Common --kit $Kit --out $Changed --component $Header
```

Проверьте 373 файла и 2 510 190 633 байта на первых трёх шагах. В каждом новом каталоге `result.json` указывает фактические хеши исходников и программ. Контрольные суммы Windows-программ из разных сборок могут различаться. Загрузку нужной реализации проверяют по регистрации и по сигналам. Команда `verify` сверяет состав, драйвер, четыре инструмента и 13 библиотек. Подмена проверенных средств другой версией не допускается для этого испытания.

### Перенос между двумя машинами Windows

В испытании 0.0.0.9 выбрана другая пара средств разработки. Для этой редакции используйте [сценарии и опись Windows09](Windows09/kit.py) вместе с [проверкой среды](Windows09/preflight.py). Файлы закреплены в той редакции, в которой их испытывали. В приведённых выше командах для Windows поменяйте три значения.

- Укажите путь к `Windows09/kit.py` и значение `$Pin` равным `c2c458e6d0d01de6bd33d1b31a6ec1151265d6fe5b417547446dac9a11ea2fa8`.
- При подготовке (`plan` и `stage`) укажите в `$Vc` каталог MSVC 14.44.35207. Используйте исходники и план именно сборки 0.0.0.9 и её Full. Выбор библиотек привязан к трём каталогам сборки, Qt и внешних зависимостей.
- После переноса пересоздайте `$Common` с путём к MSVC 14.52.37025 для `verify` и `build`. На обеих машинах используется SDK 10.0.26100.0. Перед переносом проверьте среду получателя сценарием `Windows09/preflight.py`.

Общая проверка обеих редакций не запускает прикладные программы. Для сверки уже полученных результатов к последней команде можно дописать `--evidence $Control $Changed $Report`, где в последней папке находятся `runtime.json`, журналы и выходные сигналы именно этого испытания.

```powershell
& $Py -I -B -X utf8 Packaging/Relink/Windows/test_kit.py --local-test --profile 07
& $Py -I -B -X utf8 Packaging/Relink/Windows/test_kit.py --local-test --profile 09
```

### Сверка наблюдений

Архивы в этом репозитории не хранятся. Для повторной обработки укажите в `Evidence` корень внутреннего архива испытаний. Требуются `developer05/observations.zip`, `developer07/observations.zip` и подкаталоги `control`, `half`, `trial01/report` из `developer06`. Запустите из корня репозитория.

```sh
python3 -I -B Packaging/Relink/check_trials.py --local-test --evidence "$Evidence"
```

[Проверка](check_trials.py) сопоставляет файлы с [протоколом](../../Docs/ResearchPortal/DeliveryEvidence.json), связывает запуски с фактически собранными программами и проверяет каждый отсчёт. На тактах 2–4, 10–12, 18–20 ожидается 0,75 или 0,375, на остальных тактах ноль. Параметр амплитуды в проекте равен 0,75 в обоих случаях. При сравнении исходных файлов сигналов учитывается различие CRLF и LF. Повторную обработку нельзя засчитывать как новый запуск.

В объектных файлах остались локальные пути. Перед поставкой требуется исключить такие строки, проверить условия распространения объектных файлов и библиотек, заново сверить состав и проверить чистые машины. Ни разрешение на распространение, ни самостоятельное выполнение задания исследователем этими сценариями не подтверждаются.

## EN

For Windows build 0.0.0.9 the 374-file internal kit moved from W08 with MSVC 14.44 to a second Windows machine with MSVC 14.52. Six linked programs, eleven process outcomes and 144 samples were verified. The component change halved the pulse amplitude from 0.75 to 0.375. The six new intermediate objects contained local build paths and stayed on the build host. This trial used preinstalled tools and offscreen Qt.

Run the small toolchain checks above before transferring a 0.0.0.7 kit. Use a trusted copy of the listed files and a fresh output directory. First inspect the installed prerequisites. Then compile and link the standalone C++20 probe. Neither command executes the generated binary. Full component registration and signal comparisons are separate checks.

This private 0.0.0.7 exercise replaces only the C++20 course factory in three programs. It requires a preinstalled toolchain. These original trials used separate inputs. See [integrated Developer media](SDK/README.md) for the later packaging trial. Use only a reviewed local header and the exact trusted scripts, recipes and build trees. Run each command above separately with absolute paths and fresh output locations. Stop on failure. Never accept a replacement hash from the input being verified.

Linux uses GCC 11.4, binutils 2.38, glibc 2.35 and the glog and gflags development headers. The producer uses 73 identical shared libraries from the pinned 0.0.0.6 archive after comparison against both indexes. For Windows use MSVC 14.52.37025 and SDK 10.0.26100.0 with English diagnostics. Use the wrapper for all four operations. Neither workflow installs software or runs the resulting applications.

The [archived trial checker](check_trials.py) reads the two Linux ZIPs and Windows logs under the same evidence root. It compares all 432 samples against the two expected pulse trains. Linux reproduced six executables on a second machine. Windows ran locally only. Host paths remain embedded in some inputs. Redistribution, clean system acceptance and independent user trials remain open. See [delivery results](../../Docs/ResearchPortal/Delivery.md).
