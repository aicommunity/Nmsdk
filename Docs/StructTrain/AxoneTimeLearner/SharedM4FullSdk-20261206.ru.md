# Отдельный полный SDK для физических M=4 проверок P8

Этап282 переносит принятую614-файловую C++-проекцию этапа280 в новый SDK.
В корне и основных сабмодулях объявлена дочерняя ветка
work/axone_timelearner/282-shared-m4-full-sdk. PulseLib остаётся67de1168,
Rdk —d59225a7: алгоритмы и физические компоненты этим этапом не меняются.
Bin содержит новый протокол P8-shared-m4-full-sdk-v1.json и прежние80
условий на точных исторических M=4 входах пяти длительностей.

До подготовки проверяются естественно закрытый reader280/02, его14
пройденных source-checks и настоящий /Zs изменённой единицы. Их повтор
не требуется. Все614 Git blobs сравниваются с принятой проекцией;
после checkout проверяются и физические файлы. Бинарные fixtures
сравниваются побайтово; LF/CRLF допускается только для текста.

Новый SDK создаётся проверенным initializer-v4 в собственной папке
C:\Projects\nmsdk-axone-sdks\<root-prefix>. BuildRoot также отдельный;
runtime, журналы и свидетельства размещаются на E: .15. Проверяются
точные gitlinks, восстановление48 путей прежнего sparse checkout,
сохранность SDK3fad7436/732244a2/ce7def2e/b80d969b. Их namespace,
параметры, бинарники и действующие контроллеры не меняются.

Профиль полной сборки сохраняет VS2022/v143, Qt5.15.2 и закреплённые
vcpkg/deps. Две компиляции параллельно; предел Job8GiB/64 процесса/6ч,
перед стартом нужны12GiB доступной физической памяти. Предварительно
компилируются CanonicalStudy.cpp, NativeProbe.cpp,
AxoneArborInterleavedTraining.cpp, AxoneArborSharedTraining.cpp; затем
NeuroModelerConsole и Test_PulseLib_StorageComponents, развёртывается Qt.
Наблюдатель удерживает query-handles принадлежавших Job служебных
процессов; сам он не завершает их и не меняет лимиты. Возможный
отрицательный исходный Job сохраняется даже при готовых артефактах.

После линковки --gtest_list_tests должен найти216 прежних и80 новых
параметризованных M=4 проверок: всего296 требуемых имён. Перечисление
не выполняет модели. Старые216 не запускаются повторно в этом этапе;
их уже назначенная приёмка остаётся в SDK3fad7436. Для исполнения
новых80 нужны отдельные runtime/artifact admission и ресурсные допуски.

Научный объём P8 сохраняется: частные и общие задержки, получатели
1/2/4/8/16, совместимые/конфликтующие цели, последовательность/чередование,
добавление/отключение, свежие совместные readout и независимые Cal/Test.
Подготовленные80 инженерных условий этого объёма не заменяют. Нормализация
Ns/Rs относится к приёмнику; в общем поиске задержек банки фиксированы.

## Фактический запуск

Исходник SDK и управления — 2d04abb47fb0feca0782f0986bd7c254aa43c8aa;
Bin — 61873bfec8ad0490a4e1047a2d0461b5213cbd34. В .15 зарегистрированы
AX282-SharedM4-SDK-n15-01 и AX282-SharedM4-Observer-n15-01 с RunLevel1
и сроком задач PT72H. Внутренние бюджеты этапов сохраняются раздельно.

Source-preflight принят: 3 Python-исходника и PowerShell разобраны,
проверены 5 мест создания OwnedWorker, 614 исходных C++ файлов,
296 объявленных имён, 80 точных конфигов и 48 восстанавливаемых путей.
Job завершился естественно с кодом0 за 51.215039799921215 с;
creation_filetime 134410629275177101. Подготовка SDK также принята,
initializer завершён, namespace сопоставлен с Git и принятой проекцией,
все прежние SDK сохранены. Компиляция и исполнение моделей этими
предварительными проверками не подтверждаются.

В 20:38 UTC начата первая стадия полной сборки. Её контроллер —
PID8292, creation_unix_ms1796589489606; владелец всей последовательности —
PID13532, creation_unix_ms1796589327197. SDK расположен в
C:\Projects\nmsdk-axone-sdks\2d04abb4; BuildRoot —
C:\Projects\nmsdk-axone-builds\2d04abb4-axone-shared-release-01;
RuntimeRoot — E:\Nmsdk-AxoneTimeLearner-Data\Runtime\2d04abb4-axone-shared-release-01;
EvidenceRoot — E:\Nmsdk-AxoneTimeLearner-Data\Builds\build-axone-shared-2d04abb4-01.
Owner — C:\Projects\nmsdk-axone-control\shared-m4-sdk282-build-owner-01\result.json.
Состояние при запуске: configure/build/preflight/deploy и linked inventory
ещё не были завершены. Последующий фактический итог приведён ниже.

В Attempts/shared-m4-sdk-282 сохранены точные закрытые свидетельства:
3 файла preflight/объявления, 16856 B, manifest1199 B/SHA256
13aaffa513b1a8c9b8c9539813941219940596d8ef0baff2f982b861923d389c;
2 файла подготовки, 9631 B, manifest860 B/SHA256
e826e0ce8fb555aa7c22e9b542745ed651ec09792816d48e5c0ff1e1d5e4f652.
Живой owner не выдаётся за закрытый результат сборки.
Native175/195/216 и основная P6 продолжают исходные задания.

## Закрытие исходной сборки

Внутренний контроллер завершён с complete/full_sdk_compiled=true:
configure/build/deploy и все4 preflight имеют код0, проверено296
требуемых имён в сохранённом linked inventory. Исходный внешний Job
Local\AxoneWorker-4db40563-eeff-4f3b-a49c-8c6acb6a5624 имеет returncode0,
validity=valid, all_processes_closed=true, но execution=descendants_remaining
и descendants_terminated=true. Его исходный owner остаётся отрицательным.
Главный процесс: creation_filetime134410630896061899,
exit_filetime134410646403370763; wall1551.103229500004с.

Оставшийся PID5388 — vctip.exe из MSVC14.40.33807. Наблюдатель сохранил
принадлежность Job, hash образа и времена того же query-handle:
creation134410631102650554, exit134410646406273800. Служебный процесс
не определяется по одному повторно использованному PID или имени.
Все исходные файлы отказа и закрытого наблюдателя сохраняются.

Точные9 закрытых свидетельств, включая отрицательный owner, готовый
контроллер, profile-result, исходные Job/identity/request, observer/его
owner и linked inventory, находятся в Attempts/shared-m4-reader-283
по manifest-build.json. См. SharedM4ObservationReader-20261207.ru.md.
Отдельная конечная приёмка готовых артефактов выполнена в283:
естественно закрытый reader принял build и точную проекцию23 runtime-файлов,
не повышая статус исходного owner и не повторяя компиляцию/перечисление.
См. SharedM4ObservationReader-20261207.ru.md и artifacts-verification.json
в Attempts/shared-m4-reader-283. Нужны gate/resource admission и фактическое
исполнение новых80 условий. Полная научная P8 открыта.
