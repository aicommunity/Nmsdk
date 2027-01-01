# Пробный графический запуск Full 0.0.0.4 в Linux

## RU

### Состав и границы

На исходной файловой системе Ubuntu Core 22 ревизии 3177 для первого запуска мастера установки Qt 6.2.4 нужны дополнительные библиотеки и модуль платформы Qt. Режим `--desktop` собирает отдельный носитель из одного проверенного архива Full.zip. Установщик, архивы, индекс и [консольный профиль](README.md) сохраняются без изменений. Подготовка выполняется один раз на сборочной машине. На целевой машине не требуется установка пакетов, перенос библиотек вручную, Python или подключение к сети.

Требуется отдельный локальный сеанс X11 с разрешённым доступом для участника, работающего в изолированном окружении. Сам носитель не создаёт графический сеанс. В испытании использовались внешний Xwayland, виртуальный монитор и отдельное пространство без сетевого доступа. Нативный Wayland, аппаратный видеодрайвер и работа на физическом экране не проверялись. Область применения ограничена Linux x86-64 с Qt 6, тестовым выпуском 0.0.0.4 и его утверждёнными хешами. Разрешение на распространение не предоставлено.

| Путь на носителе | Файлов | Назначение |
|---|---:|---|
| Medium | 36 | Прежний консольный комплект целиком, в том числе оригинальная папка Full, StartLinux и 31 библиотека |
| Xcb/lib | 18 | Дополнительные библиотеки для X11 |
| Xcb/plugins/platforms | 1 | Модуль libqxcb.so |
| Xcb/fonts.conf | 1 | Путь к шрифтам самой Core 22 и личному кешу |
| StartDesktop | 1 | Проверка 57 файлов и запуск штатного мастера или Проектировщика |

[Профиль](Desktop04.json) задаёт имена, размеры и SHA-256 дополнительных 19 файлов объёмом 1 475 040 байт из Bin/Platform/Linux в payload/base.zip. Проверяются точный состав базы, записи архива и соответствие каждого файла профилю и индексу. При несовпадении источника подготовка прекращается. Отдельно проверяются шаблон запуска, содержание fonts.conf и изготовленный сценарий. Сторонние шрифты не добавляются. В испытании использовался штатный Plymouth.ttf.

### Сборочная машина

Используйте доверенную копию сценариев, архив и новую личную папку, как в [основной инструкции](README.md). Параметры --desktop и --libraries несовместимы. Не изменяйте права отдельных частей при переносе.

~~~bash
set -eu
umask 077
full="$HOME/Approved04/Full.zip"
work=$(mktemp -d "$HOME/Full04.XXXXXXXX")
python3 -I -B Packaging/LinuxFull/test_desktop.py --full "$full" --scratch "$work"
python3 -I -B Packaging/LinuxFull/prepare.py --full "$full" --desktop --out "$work/Desktop"
python3 -I -B Packaging/LinuxFull/prepare.py --full "$full" --desktop --check "$work/Desktop"
~~~

В пробном комплекте только каталоги, исполняемые сценарии и установщик имеют права 0500. Остальные файлы имеют права 0400. Символические и жёсткие ссылки на файлы не допускаются. Переносится вся папка Desktop, доступная выбранному обычному пользователю. Проверяйте перенесённый носитель в режиме только чтения с разрешением выполнения.

### Целевая система

Кроме утилит консольного профиля нужны stat и отдельный графический сеанс. Оболочка принимает только локальный DISPLAY вида `:77` или `:77.0` с сокетом в /tmp/.X11-unix, существующую абсолютную домашнюю папку и личный XDG_RUNTIME_DIR, принадлежащий пользователю, с правами 0700. Работайте в специально созданном сеансе, без доступа к рабочему столу пользователя. Локальный номер дисплея сам по себе не доказывает изоляцию. Сценарий не открывает сетевых соединений и не настраивает права доступа к серверу. При запуске окружение очищается, передача произвольных переменных, включая XAUTHORITY, не предусмотрена. Не отключайте контроль доступа к существующим дисплеям.

Суммы StartDesktop и layout.json нужно независимо получить и проверить до запуска. В примере папка Desktop подключена в /mnt. Штатный установщик сохраняет обычный набор доступных операций. Для этой проверки используйте только Full в новой личной папке и Linux с Qt 6.

~~~bash
set -eu
umask 077
cd /mnt
printf '%s  %s\n' 2c41ae20511b0457aebd741554041230bb919b50c4ec465e3347691c287872db StartDesktop | /usr/bin/sha256sum --strict -c -
pin=135437c6f6573ebdd20da5041fa5e0cce46eea0f8dacfcb3006e9fb631350382
./StartDesktop --approved "$pin" --wizard
~~~

1. Выберите установку базовой версии и Full. **Смените linux-x64-qt5 на linux-x64-qt6.** Проверьте путь комплекта /mnt/Medium/Full.
2. Задайте новую личную папку программы. Введите в поле контроля SHA-256 ранее полученный хеш layout.json. Параметр --approved проверяется оболочкой отдельно и не заполняет поле мастера.
3. Проверьте план и подтвердите установку. Выберите запуск Проектировщика, запомните путь к личным данным и откройте программу. Закройте её и мастер после проверки.
4. Для отдельного повторного запуска укажите фактические абсолютные пути к установленной программе и личным данным. Дополнительный аргумент --config принимает путь к project.ini личной копии. Подготовить её можно по [примеру Fig5](README.md). Не изменяйте проект в каталоге установленных программ или Runtime.

~~~bash
./StartDesktop --approved "$pin" --launch --root "$root" --data "$data" --config "$fig/project.ini"
~~~

Значения root, data и fig задайте перед выполнением. Без --config запускается Проектировщик без явно заданного проекта. Поддерживается базовая редакция.

При открытии окна из мастера Проектировщик наследует QT_PLUGIN_PATH с носителя. Проверенный модуль libqxcb.so используется непосредственно из Xcb/plugins/platforms. При повторном запуске через --launch сценарий не задаёт QT_PLUGIN_PATH, поэтому модуль берётся из проверенной рабочей копии. Суммы модуля в обоих местах совпадают. Сохраняйте доступ к защищённому носителю до завершения процессов. Автоматического подтверждения установки или проверки прав на выпуск нет.

## EN

The optional --desktop profile prepares a local trial for the pinned Linux x64 Full 0.0.0.4 and Qt 6.2.4. Use the build commands above on a trusted Linux host. The original 36-file console companion stays in Medium. The extra 18 libraries and the X11 platform plugin come from the same verified base archive. The included Fontconfig file uses the original system fonts. No downloads or Python are required on the target.

Provide a separate, isolated local X11 display with a private XDG_RUNTIME_DIR (0700). Keep the entire 57-file tree on a trusted read-only, executable medium. Check the script and layout hashes independently. Run --wizard, choose Full and **linux-x64-qt6**, enter the approved layout hash again and confirm the plan manually. Use a fresh private destination. A Designer started by the wizard inherits the verified plugin directory on the medium. A separate --launch selects the plugin from the checked runtime copy. Keep the medium mounted throughout. This automated test used an external Xwayland session with the Core 22 revision 3177 filesystem and the host kernel. It does not cover native Wayland, a physical display or public distribution.
