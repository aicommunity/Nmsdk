# Проверка Developer в Windows

## RU

[Занятие 10](InstalledPractice.md) · [Результаты Windows](WindowsDeveloper.json) · [Три выпуска Ubuntu](DeveloperTools.md) · [Сводка этапов](Progress.md)

### Перед распаковкой комплекта C++20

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

[Lesson 10](InstalledPractice.md) · [Windows evidence](WindowsDeveloper.json) · [Ubuntu trials](DeveloperTools.md)

For the private Windows x64 0.0.0.20 kit, run the separate verified CMake script above before unpacking the C++20 kit. The recipient needs MSVC 14.52.37025, English diagnostics, Windows SDK 10.0.26100.0 and CMake 3.21 or newer. Supply a short new output path and optional `-DVC` and `-DSDK` roots. The probe verifies four tools and 13 libraries, compiles and links a small x64 image and leaves it unexecuted. Use the installed `CHECK_ONLY` command as well.

The supported workstation completed both builds. Two other workstations reported incompatible profiles before creating output. Full and test-client Lite matched across 530 files. Eleven local runs verified 144 samples. Twelve more runs checked 288 samples from three Ubuntu Base releases. The five project files are identical across variants on each system. Keep the header, build record, binary digest and trace with the project. Qt ran offscreen with an additional plugin. Positive production-client HTTPS, a clean Windows system, tool redistribution, user trials and final builds remain open. The Python commands above regenerate the probe and audit the retained records on the build host.
