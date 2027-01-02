# Проверка графических модулей установленной программы

## RU

[Сводка этапов](Progress.md) · [Запуск Проектировщика](InstalledLauncher.md) · [Сборка своего класса](DeveloperTools.md)

### Назначение

Приложение с графическим интерфейсом Qt может успешно создать окно благодаря модулю из другого каталога. После переноса на новую машину такой модуль может оказаться недоступным. Для проверки поставки нужно установить, какой файл использовал процесс. Прежние тесты требовали Qt 5.15 и имена файлов Windows на обеих системах. В тесте инициализации также создавался второй объект `QApplication` внутри уже запущенного приложения Qt Test.

[PluginLoadingTest](../../Tests/Integration/GUI/test_plugin_loading.cpp) читает метаданные обязательных модулей в каталоге поставки. Сравниваются старший и младший номера версии Qt из заголовков и загруженной библиотеки. В сборке Release проверяются признаки отладочных модулей. Для графической системы Linux в комплекте ожидается модуль X11, пригодный также для Xwayland. Для Windows проверяется и оформление окон.

[AppStartupTest](../../Tests/Integration/GUI/test_app_startup.cpp) использует единственный экземпляр `QApplication`. [Проверка пути](../../Tests/Integration/GUI/DeploymentChecks.h) сопоставляет файл в подкаталоге `plugins/platforms` с фактическим модулем процесса. В Windows путь получает операционная система, в Linux используется карта памяти данного процесса. Нужен активный графический сеанс. Внеэкранный модуль не подтверждает работу рабочего стола и не засчитывается. Тест проверяет также наличие исполняемого файла NeuroModeler рядом с тестовым приложением. Саму модель открывают в отдельных испытаниях.

### Как запустить

В проекте Nmsdk включите `NMSDK_ENABLE_DEPLOYED_QT_TESTS=ON`. Для сборки только этих двух тестов без остальных проверок интерфейса используйте [отдельный проект CMake](../../Tests/Integration/GUI/Deployment/CMakeLists.txt). Скопируйте дерево графической программы вместе с `qt.conf`, библиотеками и подкаталогом `plugins` в новую испытательную папку. Поместите туда исполняемые файлы тестов и предоставьте Qt Test той же версии. Используйте отдельную копию для каждого испытания, оставляя установленную программу без изменений.

В примере для Linux переменная `BIN` содержит абсолютный путь к подготовленной копии программы. При необходимости укажите префикс соответствующей версии Qt при конфигурации. Для Windows задайте 5 вместо 6, используйте среду сборки Visual C++ и рабочий стол Windows. Для генераторов с несколькими конфигурациями укажите также `CMAKE_RUNTIME_OUTPUT_DIRECTORY_RELEASE` и передайте CTest параметр `-C Release`.

```bash
cmake -S Tests/Integration/GUI/Deployment -B build-qt01 -DQT_VERSION_MAJOR=6 -DCMAKE_BUILD_TYPE=Release "-DCMAKE_RUNTIME_OUTPUT_DIRECTORY=$BIN"
cmake --build build-qt01 --config Release
ctest --test-dir build-qt01 -N -L deployment
LD_LIBRARY_PATH="$BIN/lib" FONTCONFIG_FILE="$BIN/fonts.conf" ctest --test-dir build-qt01 -L deployment -V
```

### Результаты испытаний

| Стенд | Подготовка | Результат |
|---|---|---|
| Windows x64, Qt 5.15.2, MSVC 14.44 | 47 файлов из обычного приложения внутри Full 0.0.0.20 | CTest обнаружил обе цели. При раздельном запуске на закрытых рабочих столах обе завершились с кодом 0. Загружен локальный `qwindows.dll`. |
| Linux x86-64, Qt 6.2.4, GCC 11.4 | 117 файлов из контрольного варианта практикума C++ | В отдельном сеансе Xwayland CTest принял обе цели. Загружен локальный `libqxcb.so`. |

Для каждого из четырёх запусков Qt Test сообщил об успешных трёх предметных проверках, инициализации и завершении, без пропусков. Исходные файлы обеих копий сохранили свои контрольные суммы. В двух дополнительных испытаниях Linux сначала исключили из тестовой копии модуль JPEG, затем указали для X11 побайтно совпадающий модуль из другого каталога. Первый случай обнаружил PluginLoadingTest, второй — AppStartupTest. В обоих случаях получен ожидаемый код 1.

Отдельно в журнале ранее скомпонованного Проектировщика 0.0.0.7 при запуске на Linux остались ложные сообщения об отсутствии модулей Windows. В [исходниках программы](../../App/NeuroModeler/main.cpp) соответствующий участок уже ограничен Windows. Для проверки исчезновения сообщений нужен обновлённый комплект приложения. В эту серию не входили нативный Wayland, чистая Windows, измерение физического масштаба и просмотр исследователем.

### Клавиатура и масштабирование в Windows

Из [комплекта F](Transfer.md#комплекты-для-наблюдения-на-windows) взяли Проектировщик 0.0.0.24 с библиотеками и Fig5. На W08 в служебном сеансе 0 программа зарегистрировалась, но окна не получили фокус. Эту попытку не засчитывали. На локальном компьютере создали отдельный рабочий стол Windows без переключения экрана пользователя. До начала каждого испытания драйвер активировал окно графиков, если ни одно окно не было активно. Затем он направлял сообщения нажатия и отпускания F6 в окно с фокусом. Между нажатиями драйвер не менял фокус.

На экране 1920 × 1080 с системной плотностью 120 DPI изменяли только переменную `QT_SCALE_FACTOR` дочернего процесса. В таблице приведены размеры клиентской области в пикселях без заголовка и рамки.

| Коэффициент Qt | Графики | Проектировщик | Переходы по F6 |
| ---: | ---: | ---: | ---: |
| 1 | 1789 × 905 | 1080 × 685 | 3 из 3 |
| 1,25 | 1788 × 1041 | 1350 × 856 | 3 из 3 |
| 1,5 | 1787 × 1041 | 1620 × 1028 | 3 из 3 |

Во всех сериях получена последовательность «Графики → Проектировщик → Графики → Проектировщик». Фокус клавиатуры принадлежал активному окну. Хотя внешняя рамка иногда выходила за экран, все 12 клиентских областей оставались в его границах. При возврате в каждое окно его снимок совпал с первым. Это проверка расположения окон и клавиатурного перехода до расчёта. Видимость каждого вложенного элемента, удобство чтения надписей, физическая клавиатура и смена системного масштаба здесь не оценивались.

[Протокол](WindowsFocus.json) можно сверить командой `python -B Scripts/ResearchPortal/windows_focus.py C:/nm-portal/stage15/coherent24/windows/local05` из корня Nmsdk на машине с сохранёнными материалами. Снимки содержат рабочие пути, поэтому в репозиторий включены только их контрольные суммы и измерения. Приёмка на чистой Windows остаётся открытой.

## EN

[Windows keyboard trial](WindowsFocus.json). At a fixed 120 DPI on a private Windows desktop, three Qt scale factors were tested using the Fig5-F kit. Nine F6 transitions followed the active window. All twelve client rectangles fit within 1920 × 1080. The trial used window messages and window captures, without changing system DPI. Session 0 on W08 did not provide keyboard focus and was excluded.

[Progress](Progress.md) · [Designer trials](InstalledLauncher.md) · [Developer builds](DeveloperTools.md)

Use the standalone CMake project above with the deployed Qt major version, or enable `NMSDK_ENABLE_DEPLOYED_QT_TESTS`. Run the two executables beside a private copy of the application in a desktop session. The tests inspect Qt metadata and verify the actual path of the platform module in the test process. Application launch and model execution have their own acceptance trials.

Both targets passed with Qt 5.15.2 on private Windows desktops and Qt 6.2.4 on Linux through Xwayland. Linux detected a missing JPEG module and an identical X11 plugin loaded from the wrong directory. The old application image still prints Windows plugin warnings on Linux. Native Wayland and clean Windows remain open in this series.
