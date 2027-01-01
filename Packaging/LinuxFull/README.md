# Внешний запуск Full в Linux с Qt 6.2.4

## RU

Это отдельный технический вариант для локального испытания 0.0.0.4 на Linux x86-64 с файловой системой Ubuntu Core 22 ревизии 3177. Передача пользователям и разрешение на выпуск не входят в область испытания. Для доставки другого выпуска нужно отдельно подтвердить состав и повторить проверки. Профиль фиксирует конкретные файлы и версию.

## Причина отдельной подготовки

На минимальной системе загрузчик не может открыть libQt6Widgets.so.6 ещё до обработки установщиком аргумента --help. Поэтому рядом с неизменённой папкой Full размещаются 31 дополнительная библиотека общим объёмом 63 682 280 байт и проверяемый сценарий StartLinux. Контрольные суммы, имена пакетов Ubuntu и версии собраны в [Profile04.json](Profile04.json). Право распространения каждого стороннего компонента должно рассматриваться отдельно.

Для запуска установленной консоли используется штатный режим --launch программы NeuroModelerSetup. Исполнитель получает собственные пути к библиотекам из двух проверенных подкаталогов установленного комплекта. В индексе 0.0.0.4 по сравнению с 0.0.0.3 добавлено по 46 файлов в каждый lib у приложений и по восемь файлов в каждый lib у портала. Без этого изменения в 0.0.0.3 консоль на исходной минимальной системе не загружала libicui18n.so.70. Внешняя папка с библиотеками установщика относится только к запуску самого мастера.

## Подготовка на сборочной машине

См. [подготовку основного пакета](../README.md) и [результаты проверки](../../Docs/ResearchPortal/Delivery.md). Требуются Linux, Python 3.10 или новее со стандартной библиотекой, оригинальный Full.zip, доступ к проверенным файлам 31 библиотеки и новая личная папка. Выберите доверенный каталог для сборки. Не используйте для записи существующие установки и пользовательские данные. Пути в примере задаются в терминале сборочной машины.

~~~bash
set -eu
umask 077
full="$HOME/Approved04/Full.zip"
libs=/usr/lib/x86_64-linux-gnu
work=$(mktemp -d "$HOME/Full04.XXXXXXXX")
python3 -B -I Packaging/LinuxFull/test_prepare.py --full "$full" --libraries "$libs" --scratch "$work"
python3 -B -I Packaging/LinuxFull/prepare.py --full "$full" --libraries "$libs" --out "$work/Medium"
python3 -B -I Packaging/LinuxFull/prepare.py --full "$full" --libraries "$libs" --check "$work/Medium"
~~~

Входные имена библиотек разрешаются только внутри выбранного каталога. Требуется совпадение полного имени при размещении, длины и SHA-256 исходных байтов. В производных файлах символические ссылки не допускаются. Собираются ровно три элемента верхнего уровня.

| Имя | Состав |
|---|---|
| StartLinux | Сформированный запускаемый сценарий Bash |
| Full | Исходные NeuroModelerSetup, layout.json и два ZIP в payload |
| lib | 31 обычный файл, имена и байты которых проверены по профилю |

Носитель содержит 36 файлов. Контрольные суммы на входе и выходе сверяются независимо. Для каждой новой папки проверяется наличие места под несжатое содержимое Full, внешние библиотеки, сценарий и 8 МиБ запаса. Проверочный сценарий освобождает свою временную папку до создания рабочего носителя. Сценарий отказывает при занятом назначении. Проверка охватывает также незаявленный файл, возможность записывать в библиотеку и неверные байты. Повторный запуск проверяет уже подготовленную папку через --check. На целевую машину переносится только содержимое Medium с сохранением имён и признаков исполнимости. Сценарии Python, шаблон и среда сборки на ней не требуются.

| Объект | SHA-256 для проверки 0.0.0.4 |
|---|---|
| Full.zip | `9d926ba71d27cb29ddf058896fc752fda639c8c7deba0969ff03ee124cf67e2d` |
| NeuroModelerSetup | `77099d848c97609915a6be8a6dc4aae5f77f7c7ac0185d34d5b704d67498df88` |
| layout.json | `135437c6f6573ebdd20da5041fa5e0cce46eea0f8dacfcb3006e9fb631350382` |
| StartLinux | `3e927efe42fbf66a1f658c2d6daefcd1c81b928701e82ced695888066bc0e5fe` |

## Испытание на целевой машине

Требуется исходная система с Bash, dirname, realpath, sha256sum и env. Установку выполняет обычный пользователь. Используйте доверенный носитель, подключённый только для чтения с разрешением выполнения. В примере это /mnt. Каталоги с двоеточием, точкой с запятой, знаком доллара и управляющими символами в пути не допускаются. Домашняя папка должна быть доступна для записи. Окружение загрузчика должно быть чистым. Независимо получите и сверьте хеши сценария и индекса до запуска. Сведения о хеше, считанные с того же изменяемого носителя, не подтверждают его происхождение.

~~~bash
set -eu
umask 077
cd /mnt
printf '%s  %s\n' 3e927efe42fbf66a1f658c2d6daefcd1c81b928701e82ced695888066bc0e5fe StartLinux | /usr/bin/sha256sum --strict -c -
pin=135437c6f6573ebdd20da5041fa5e0cce46eea0f8dacfcb3006e9fb631350382
work=$(mktemp -d "$HOME/NM04.XXXXXXXX")
root="$work/Program"
data="$work/Data"
./StartLinux --help
./StartLinux --approved "$pin" verify
./StartLinux --approved "$pin" install --root "$root" --plan
~~~

Проверьте выбранную папку и предложенный план до явного подтверждения. Сохраните путь к рабочей папке. Последующие команды выполняются в той же сессии. Вариант проверки расчётов использует отдельные копии обоих примеров и требует команд mkdir и cp из состава системы.

~~~bash
./StartLinux --approved "$pin" install --root "$root" --yes
./StartLinux --approved "$pin" check --root "$root"
./StartLinux --approved "$pin" --launch --root "$root" --data "$data" --edition base console -- --version
fig="$data/Profile/Configs/Fig5"
mkdir "$fig"
cp -R "$root/versions/$pin"b/program/Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/. "$fig/"
./StartLinux --approved "$pin" --launch --root "$root" --data "$data" --edition base console -- -c "$fig/project.ini" -s -t 0.4 -x
~~~

Результат Fig5 содержит три файла в StatisticLog и по 3 200 тактов в каждом. После проверки полезно сравнить все семь выходов с исходным архивом. Далее можно явно подключить средства разработчика к той же установке и выполнить пример на собственной копии.

~~~bash
./StartLinux --approved "$pin" developer --root "$root" --yes
./StartLinux --approved "$pin" check --root "$root"
./StartLinux --approved "$pin" --launch --root "$root" --data "$data" --edition developer developer-console -- --version
example="$data/Profile/Configs/Example01"
mkdir "$example"
cp -R "$root/versions/$pin"d/program/Developer/PulseExample/Example01/. "$example/"
./StartLinux --approved "$pin" --launch --root "$root" --data "$data" --edition developer developer-console -- -c "$example/project.ini" -s -t 0.024 -x
~~~

В файле Stimulus.Output.txt ожидается 24 такта. Амплитуда равна 0,75 в тактах 2–4, 10–12 и 18–20 при нумерации с нуля. На остальных тактах выход равен нулю.

Только в отдельной тестовой папке после закрытия приложений можно проверить возврат к основному комплекту той же версии. После возврата вновь проверьте состояние и сохранность обоих расчётов. Последняя команда удаляет проверенные файлы установки. Личные данные остаются отдельно в Data.

~~~bash
./StartLinux --approved "$pin" rollback --root "$root" --yes
./StartLinux --approved "$pin" check --root "$root"
./StartLinux --approved "$pin" --launch --root "$root" --data "$data" --edition base console -- --version
./StartLinux --approved "$pin" remove --root "$root" --yes
~~~

Выполнение испытано только в терминале. Примеры команд копирования проектов описывают ручной эквивалент действий проверочного сценария, который создавал копии снаружи гостевой системы. Путь запуска ограничен Full 0.0.0.4 и двумя консольными ролями. Нет автоматического подтверждения, сетевого обновления, первого запуска графического интерфейса и разрешения на выпуск. Каждый запуск повторно читает содержимое носителя и требует сохранения доверия к нему на протяжении испытания.

## EN

This [local packaging trial](../README.md) is restricted to Full 0.0.0.4 for Linux x86-64, Qt 6.2.4 and Ubuntu Core 22 revision 3177. It exercises only the console roles. The original Setup needs 31 extra libraries on the medium. The installed executables use their own per-edition library directories. Check the [profile](Profile04.json) and obtain the expected hashes independently. Review notice and redistribution requirements separately. No release is authorized.

On the build host, follow the commands above with Python 3.10 or later, the pinned archive and verified library files. Use a fresh private destination. Check the generated tree before transfer. Mount it read-only with execution enabled. As a normal user with a clean loader environment, check the script and index against trusted hashes. Review the installation plan before confirmation. Run Fig5 and Example01 on fresh copies. Expect 3200 and 24 ticks respectively. Rollback and removal apply only to the private test installation. Verify the personal results afterwards. See the [limitations](../../Docs/ResearchPortal/Delivery.md) before interpreting this as an offline test.
