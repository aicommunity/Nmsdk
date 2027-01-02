# Проверка Developer в Windows

## RU

[Занятие 10](InstalledPractice.md) · [Результаты Windows](WindowsDeveloper.json) · [Три выпуска Ubuntu](DeveloperTools.md) · [Сводка этапов](Progress.md)

### Проверка перед занятием 10 в версии 0.0.0.25

Для изменения класса на Windows x64 нужны CMake 3.21 или новее, MSVC 14.44.35207 с англоязычной диагностикой и Windows SDK 10.0.26100.0. Это версии, с которыми собран [Developer 0.0.0.25](CoherentBuild.md#комплекты-для-приёмки-00025). Один и тот же пакет `payload/developer.zip` размером 381 654 742 байта используется в Lite и Full. Проверить инструменты можно до загрузки этого пакета.

Вместе с комплектом организатор передаёт отдельный файл `CheckDeveloper.cmake` из каталога сборки `Standalone25/windows/developer`. В PowerShell перейдите в папку с этим файлом и выберите новое имя для каталога результата. В примере используется CMake из Visual Studio 2022 Community. Если CMake есть в PATH, в первой строке достаточно указать `$cmake = "cmake"`.

```powershell
$cmake = "$env:ProgramFiles\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
$scriptPath = (Resolve-Path -LiteralPath .\CheckDeveloper.cmake).Path
$expected = "e37ddb778c72d98dae10e12b29691a39f0b7cedd6ad794dc4ab882a4e2f117c5"
if ((Get-FileHash -LiteralPath $scriptPath -Algorithm SHA256).Hash -ne $expected) {
    throw "Нужен файл проверки из сборки 0.0.0.25"
}
$outputDir = Join-Path (Get-Location).Path "DevCheck25"
& $cmake "-DOUTPUT=$outputDir" -P $scriptPath
if ($LASTEXITCODE -ne 0) { throw "Проверьте сообщения CMake" }
Get-Content -LiteralPath (Join-Path $outputDir "check.json") -Raw
```

В [протоколе W08](DeveloperCheck25.json) проверены четыре инструмента и 18 библиотек. При сборке примера прочитано 296 заголовков. Коды возврата компилятора и компоновщика равны нулю. Значение `executed: false` означает, что собранный пример не запускали. Проверка не устанавливает компилятор и не засчитывает практикум. Для нестандартных каталогов передайте перед `-P` параметры `-DVC` и `-DSDK` с путями к папке 14.44.35207 и корню Windows Kits/10 соответственно.

### Перед распаковкой прежнего комплекта C++20 версии 0.0.0.20

При установке Developer можно сразу открыть учебный проект и выполнить расчёт. Для изменения кода источника импульсов понадобится компилятор. При одинаковой версии языка библиотеки и средства компоновки могут различаться. Поэтому до распаковки комплекта размером 2 542 609 055 байт проверьте средства разработки. Проверка относится к испытательной поставке 0.0.0.20 для Windows x64, где используется рецепт приложений 0.0.0.9.

Файл `CheckDeveloper.cmake` передаётся отдельно. Для него нужны CMake 3.21 или новее, установленные MSVC 14.52.37025 с английской диагностикой и Windows SDK 10.0.26100.0. Python и сам NeuroModeler при этой проверке не используются. Из каталога с проверенным файлом выполните команды в PowerShell. Каталог `C:/Lab` в примере уже существует. Выберите новое имя для результата.

```powershell
$Expected = '5779720b6fc54bf36e92ee4af5106cdd58b1b279896c5a97a2fa5870ee1810fb'
if ((Get-FileHash -LiteralPath .\CheckDeveloper.cmake -Algorithm SHA256).Hash -ne $Expected) {
    throw 'Проверьте файл CheckDeveloper.cmake'
}
cmake '-DOUTPUT=C:/Lab/Check01' -P .\CheckDeveloper.cmake
if ($LASTEXITCODE) { throw 'Проверьте версию и пути к инструментам' }
Get-Content -LiteralPath C:/Lab/Check01/check.json -Raw
```

По умолчанию используются Visual Studio 18 Community и системный каталог Windows Kits 10. Для другой папки укажите перед `-P` параметры `"-DVC=$VC"` и `"-DSDK=$SDK"`, где переменная `$VC` указывает на каталог с именем `14.52.37025`, а `$SDK` на каталог с подкаталогами `bin`, `Include` и `Lib`. Те же параметры потребуются при сборке в [практикуме](InstalledPractice.md). Используйте короткие абсолютные пути на локальном диске.

Проверка сверяет хеши четырёх инструментов и 13 системных библиотек. Затем она компилирует небольшой пример C++20, проверяет пути заголовков, порядок компоновки, пять дополнительных библиотек и формат исполняемого файла x64. Образец не запускается. При успехе в `check.json` оба кода `exit` равны нулю, поле `executed` равно `false`. Вывод компилятора сохранён в `cl.log`, компоновщика в `link.log`. Отдельная команда `-DCHECK_ONLY=ON` из поставки проверяет установленные входные файлы. Для работы нужны обе проверки.

### Что проверено

| Условие | Наблюдение |
| --- | --- |
| Основное рабочее место, MSVC 14.52.37025 | Пробная сборка прошла. Прочитаны 298 заголовков, при компоновке найдены 18 библиотек. |
| W08, MSVC 14.44.35207, и W15, MSVC 14.40.33807 | На каждой машине зафиксированы два отказа до создания папки результата. В стандартном пути нет нужных средств. При явном указании каталога получена диагностика версии. |
| W08, только флажок Developer | В Lite и Full совпали пути и SHA-256 всех 530 файлов. Установлено 526 программных файлов, включая общую часть, консоль и Проектировщик. Обе копии запустили пример, все 24 отсчёта совпали. |
| Lite для Windows | Штатный клиент отверг HTTP и недоверенный сертификат. Четыре архива общим объёмом 473 183 397 байт переданы через испытательный клиент с локального сервера. Штатный установщик проверил обе установки. Успешная загрузка штатным клиентом с доверенного сервера остаётся открытой. |
| Full на основном рабочем месте | Проверены 373 файла комплекта, среди них 170 объектных файлов и 34 библиотеки. Собраны два варианта консоли, Проектировщика и программы проверки регистрации. После проверки каждого варианта временные объектные файлы и библиотеки удалены из личной распакованной копии. |
| 11 запусков в Windows | В обоих вариантах проверены 325 классов, 324 строки справочника и 9 648 связей свойств. Обычная консоль вернула код 1 при отсутствии учебного класса. Исходные данные сохранились. В шести рядах после расчёта, сохранения и повторного чтения совпали 144 отсчёта. |
| Ещё 12 запусков в Windows | Для каждого из трёх выпусков Ubuntu Base взяты две сохранённые копии. Консоль и Проектировщик каждой версии класса дали ожидаемые ряды. Все 288 отсчётов сверены с соответствующими контрольными значениями. |

Все пять файлов сохранённого проекта совпали для двух реализаций внутри одной операционной системы. При переносе между системами различаются два файла XML, как показано при [сравнении типов](DeveloperTools.md). В проекте указана амплитуда 0,75. При умножении выхода в классе на 0,5 получено 0,375 на тактах 2–4, 10–12 и 18–20. Остальные отсчёты нулевые. Для воспроизведения эксперимента вместе с проектом сохраните исходный код класса, отчёт о сборке, контрольную сумму программы и ряд измерений.

Проектировщик работал на отдельном рабочем столе с внешним модулем Qt для работы без экрана. Испытания проведены с предустановленными средствами разработки. Отдельно остаются проверка на чистой Windows, поставка средств разработки, оценка участником, проверка условий распространения и окончательных сборок.

### Повторная сверка

Для подготовки проверочного файла из корня репозитория выполните `python -B Packaging/Relink/Windows09/build_check.py CheckDeveloper.cmake`. Генератор сверит рецепт и исходный сценарий сборки. Полученный файл работает самостоятельно. Проверить [архивные журналы](../../Packaging/verify_windows_developer.py) можно командой `python -B Packaging/verify_windows_developer.py ../stage14`. Нужны каталоги `WDev20`, `winDev20/parts01` и `dev20/linux01` на контроллере. Эта команда читает отчёты и сверяет данные без запуска приложений.

---

## EN

For [0.0.0.25](DeveloperCheck25.json), use the matching standalone CheckDeveloper.cmake with MSVC 14.44.35207, English diagnostics and Windows SDK 10.0.26100.0. The PowerShell example above checks the file hash before use. W08 compiled and linked the sample without running it. The older 14.52 recipe below applies only to 0.0.0.20.

[Lesson 10](InstalledPractice.md) · [Windows evidence](WindowsDeveloper.json) · [Ubuntu trials](DeveloperTools.md)

For the private Windows x64 0.0.0.20 kit, run the separate verified CMake script above before unpacking the C++20 kit. The recipient needs MSVC 14.52.37025, English diagnostics, Windows SDK 10.0.26100.0 and CMake 3.21 or newer. Supply a short new output path and optional `-DVC` and `-DSDK` roots. The probe verifies four tools and 13 libraries, compiles and links a small x64 image and leaves it unexecuted. Use the installed `CHECK_ONLY` command as well.

The supported workstation completed both builds. Two other workstations reported incompatible profiles before creating output. Full and test-client Lite matched across 530 files. Eleven local runs verified 144 samples. Twelve more runs checked 288 samples from three Ubuntu Base releases. The five project files are identical across variants on each system. Keep the header, build record, binary digest and trace with the project. Qt ran offscreen with an additional plugin. Positive production-client HTTPS, a clean Windows system, tool redistribution, user trials and final builds remain open. The Python commands above regenerate the probe and audit the retained records on the build host.
