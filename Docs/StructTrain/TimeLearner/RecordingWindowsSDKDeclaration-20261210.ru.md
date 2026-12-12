# Изолированная локальная Windows SDK

Цель — полная сборка Console и Test_PulseLib_StorageComponents, затем исполнение
прежних 27 native checks и трёх новых: адресная диагностика, общие объекты
job/envelope/snapshots и controller tick-boundary events. Синтаксические проверки
не заменяют эту приёмку. До результата новый default и интеграционные merges
не выполняются.

Восстанавливаются точные Git projections восьми репозиториев от root
9e45c0b63897157f17d9b2f81f5acc958e2c5bd4. Для каждой попытки используются
новые source/build/runtime/readback под C:/nmrec-windows/sdk-aN.
Основная пользовательская копия E:/Science-Repo/nmsdk-git не используется
для записи. Набор source-файлов сверяется с выбранными prefixes, включая
SHA/длины, перед CMake; затем проверяется неизменность всего materialized tree.
Policy-файлы вне выбранных prefixes присутствуют в Git pack, но не объявляются
материализованными исходниками.

Qt5.15.2/MSVC14.44; существующие read-only зависимости получают полные
before/after inventories. Максимум одного compiler job, Windows Job Object
4 GiB committed memory/32 processes, 7200 s на стадию. Это build containment,
не научный допуск машины. Новые данные ограничены 8 GiB; свободное место C:
не ниже 64 GiB. Дисковый контроль — консервативная оценка логических размеров,
округлённых до cluster size тома, с добавочным кластером на entry. Это не
измерение physical IO или фактической компрессии NTFS.

Попытки сохраняются отдельно. a1 остановилась до CMake из-за ошибочного
сравнения namespace с policy-файлами вне выбранных prefixes. a2 закрыта после
ошибки Linux-only st_blocks в build monitor. a3 CMake завершилась отказом:
в текущем E:/vcpkg installed отсутствуют требуемые Boost libraries, а BOOST_PATH
указывает на отсутствующий E:/boost_1_82_0. Ни одна попытка не считается успешной
SDK. Для a2/a3 Windows backend подтвердил all_processes_closed.

Продолжение использует отдельную копию существующих headers Boost1.82 и
сохранённых vc142 DLL/import libraries той же версии из build cache. Глобальный
vcpkg не изменяется и установка пакетов не запускается. Оригинальные dependency
bytes и результаты отказов сохраняются. Полная исходная приёмка R1–R4 этим
build-only этапом не объявляется.
