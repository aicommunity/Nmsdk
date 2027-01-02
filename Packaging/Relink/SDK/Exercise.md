# Повторная сборка учебного компонента

## RU

Внутренняя проверка Developer. Сначала установите базовый пакет, затем добавьте Developer из того же комплекта. Проверьте установку командой `check` установщика. На каждом компьютере используйте согласованный с его платформой комплект и сверенный индекс. Сценарий рассчитан на Windows x64 0.0.0.9 с MSVC 14.52.37025, Windows SDK 10.0.26100.0 и Qt 5.15.2 или Linux x86-64 0.0.0.7 с GCC 11.4.0, GNU ld 2.38, glibc 2.35 и Qt 6.2.4. Инструменты сборки, включая CMake 3.21 или новее, заранее устанавливают отдельно. В Windows требуется английский вывод компоновщика.

### Как поставить эксперимент

Сохраняйте установленное дерево в исходном виде. В каталоге версии `program/Developer/Rebuild` откройте командную строку. Выберите новые рабочие каталоги за пределами установки. В Windows используйте короткие абсолютные пути с прямыми косыми чертами, например `C:/Lab/Run01`. В Linux можно взять `/home/user/Lab/Run01`. Родительский каталог должен существовать. Замените обозначения в угловых скобках своими путями.

```text
cmake -DCHECK_ONLY=ON -P Build.cmake
cmake "-DOUTPUT=<Run01>" -P Build.cmake
```

Первая команда сверяет файлы комплекта и контрольные суммы установленных зависимостей. Вторая создаёт личный набор `Kit` и каталог результатов `Build`, проверяет компилятор и библиотеки, собирает проверочную программу, консоль и Проектировщик. Программы автоматически не запускаются. В Windows результаты находятся в `Build/runtime`, в Linux в `Build/bin`. В Linux для самостоятельного запуска проверки регистрации перейдите в `Build/bin` и выполните `LD_LIBRARY_PATH="$PWD/lib" ./PublicRegistryProbe "../../Kit/Assets"`. В Windows в `Build/runtime` выполните `.\PublicRegistryProbe.exe ..\..\Kit\Assets`. Для следующих запусков используйте те же библиотеки версии. Параметры среды задавайте только для конкретного процесса.

### Контроль и изменение

В отдельной папке создайте свою копию `Developer/PulseExample/NCoursePulse.h`. Перед изменением предскажите высоту и длительность импульса. В копии замените выражение `Output(0, 0) = output;` на `Output(0, 0) = 0.5 * output;`. Собирайте только собственный проверенный код. Не берите исходники для сборки из загруженного проекта.

```text
cmake "-DOUTPUT=<Run02>" "-DCOMPONENT=<путь к личному NCoursePulse.h>" -P Build.cmake
```

Используйте копии проекта `Build/Example01` и новые исполняемые файлы из соответствующего каталога. Сопоставьте в каждом варианте 24 такта после сброса, сохранения и повторного открытия в консоли и Проектировщике. При исходных параметрах активны такты 2–4, 10–12 и 18–20. Объясните, почему изменилась амплитуда и почему остались прежними границы импульсов. Сверьте отличия от штатной сборки без учебного класса на отдельной копии. Сохраните отчёт `Build/result.json` в Windows или `Build/build.json` в Linux отдельно от проекта. Нельзя переносить изменённые программы поверх штатной установки.

## EN

Internal Developer trial only. Install the matching base and Developer, verify the installation, and prepare the toolchain listed above. Run the commands from the installed `Developer/Rebuild` folder, replacing the placeholders with new absolute output paths outside the installation. Use a short path on Windows. The first command checks the supplied files. A build also checks the toolchain. The separate `Kit` and `Build` directories belong to the researcher. Compile only a trusted personal header. Compare the same 24 ticks for the original and modified component in the console and Designer. Applications are never launched by the build script.
