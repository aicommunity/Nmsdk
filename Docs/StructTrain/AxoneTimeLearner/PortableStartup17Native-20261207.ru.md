# Подготовка первого физического startup17 на отдельном Windows-узле

Продолжение [проверенного переноса SDK](PortableStartup17Recovery-20261207.ru.md).
Скомпилированный d23/Pulse20/Bin512 и исходный recipe9559B/SHAe77bf442
не меняются. Перенос исполняет ровно17 полностью названных исходных tests,
одним Native, с прежними24ч/8GiB RAM/8GiB primary. Подмножества, case-id
и автоматический повтор того же Native запрещены. Эти проверки инженерные
M=2/2kHz, не заменяют научные M=4/Cal/Test и полную P8.

Внешний metadata helper portable_startup17_native вводит отдельную роль
axone_windows_portable_startup17_native_gate на RYZEN7-5825U. Она не
маскируется под cpp_metadata_only или исполнение на .15. Новый sealer
проверяет неизменный первый claim, точный17-case spec и реальную закрытую
cooperative-capture process evidence. Положительный JSON без process
evidence не принимается. Старые роли и замороженные SDK не изменяются.

Runtime manifest использует SDKd23 и его настоящий windows_process backend.
Пути executable/INI/DLL и private compiler-provenance copy переназначаются
с обязательным равенством каждого size/SHA исходной записи. Сохраняются
original compiler/build flags; копия cl.exe не означает установку или
вызов компилятора. Manifest имеет отдельную portable-engineering role,
собственную identity и ограниченный loader environment. Работающий
контроллер должен импортировать backend из d23 в новом процессе, не смешивая
его с модулями прежнего SDK.

Source-preflight316 содержит12 проверок metadata/role/path faults и
пассивную проверку реальных файлов исходного runtime/compiler copy.
Fixtures не содержат нейронных данных. Лимиты1GiB/8/600с; никакие Native,
компиляция, gtest_list_tests, Train или first-claim этой проверкой не запускаются.

До первого Native ещё нужны положительный закрытый stage314 на .14,
публикация точного runtime-протокола в Bin/Configs, первичный постоянный
claim и quantity reservation на .15, node/native locks и bounded owner
на .14, последующая побайтовая консолидация и независимое чтение на .15.
Source qualification не заменяет эти этапы и не является runtime admission.

## Принятый срез316

Stage314 на .14 закрыт естественно с кодом0 за1157.93с, все процессы
закрыты без принудительного завершения. Проверены113381 файл/1471320650B,
полный functional inventory, runtime и неизменность трёх прежних AX SDK.
Proof2426B/SHA41cbce9149e6d02d58b02e2be049009ff3b95e71d700455e7c7df9369090f287.
Stage не является допуском Native и не подтверждает численное совпадение.

Source-preflight316 по Root72907e4b8f2874b9a7cecc7424a84f79aadf66fc
прошёл12/12 checks, 0failures/errors/skipped. Фактические файлы runtime
и compiler-provenance copy проверены пассивно; SDKd23 неизменен.
Внешний owner закрыт natural0/allclosed, без завершения потомков.
Proof645B/SHA98eebf23bf419424cc32a2ff1b0c97a4d0406ff0eb9aba264bc35d1b3aacce36.
В Attempts/portable-native-316 сохранены10 технических файлов26955B,
их точные bytes/SHA и отдельный manifest; тяжёлый inventory не включён.

На этом срезе Native17 ещё не запускался и first-claim не создавался.
Следующий этап — опубликованный bounded controller, центральный claim
с quantity reservation, node locks, фактическое исполнение на .14 и
консолидация с независимым чтением. Полные P6/P8 остаются открытыми.

## Объявленный первый запуск317

Bin a9ad885daa5e65731b0daf527e4eb601ab8ee0ef публикует
P8/startup17-portable-d23db61e-n14-v1/first-native-launch.json
(3662B/SHA9e02eaf553c8c6665f78b4a9f5472ba664de1651e44e993367cfe66ff36f013c).
Controller запускает исходный frozen d23 backend в новом Python-процессе.
Предварительно сверяет реальный полный functional inventory, stage/owner,
исходный recipe и новый manifest; SDK и runtime не меняются.

Metadata admission на .15 проверяет синтаксис опубликованных Python-файлов,
повторяет12 проверок роли/claim и лишь затем резервирует8GiB в существующем
quantity pool. Claim в C:/Projects/nmsdk-axone-control и каноническая копия
в E:/Nmsdk-AxoneTimeLearner-Data/NativeChecks/startup17-d23-n14-01 постоянны.
Сама операция admission не исполняет модель.

На .14 owner удерживает существующие node/admission locks. Native имеет
24ч/8GiB/8 процессов; внешний owner —87000с/10GiB/32 процесса. Новые
выходы в собственном C:/Projects/nmsdk-axone-staging/startup17-d23-n14-01
ограничены8GiB, логи16MiB, файлы1000000; сохраняется свободными64GiB,
перед стартом нужны12GiB доступной RAM. Пределы выходов — sampled stop,
не атомарный запрет записи байта. Останавливается только собственный Job.

Перед единственным вызовом run_native_gate контроллер эксклюзивно создаёт
на .15 first-native-start.json. Эта отметка не удаляется даже при отказе.
После настоящего старта весь Native17 не повторяется ради transport,
seal, reader или другого metadata-исправления. Неизвестный/отрицательный
результат сохраняется. Публикация этого протокола не означает исполнения
или приёмки317. Консолидация, seal/accounting и независимый engineering
reader следуют после подтверждённого закрытия Job; полная научная P8
остаётся отдельной незавершённой задачей.

## Фактический допуск317

Metadata admission Rootcb92d7d724793dc6a0851b6a1c50a194c81ed26c закрыт
natural0/allclosed за5.37с, без принудительного завершения потомков.
Повторные12/12 source checks и синтаксис controller положительны.
Proof2070B/SHAefd693e44a0b4fd53d3f7da29ad1d7bcbca66c3952a01c6599f8a9bbc90c8f3f.
Создан постоянный claim4415B/SHA14a202b09da0e2d3655f4a8ccb321b9ca94bffe880e7c5bb595a060cfd14012f
и reservation8GiB. Ни claim, ни reservation не освобождаются по возрасту.
В Attempts/portable-native-317-admission сохранены8 технических файлов13953B.

Точный node-source2059B/SHA069294e647b94fc78c9159df76dfb42bb3f3a859999104398e5eded868c1a6d3
опубликован в Bin85ab6c4a63b36f239facc1bef06a133c91855224 до исполнения.
Task AX317-Startup17-Native-n14-01 стартовал в интерактивном User/RunLevel0.
Предварительный worker PID23736/creation_filetime134411154951430295
реально наблюдался живым в Job ea260703-def1-4e8b-8276-7de257797545.
На этом наблюдении он проверял полный inventory; фактический Native17
ещё не наблюдался. Результат дальнейшего gate устанавливается по
реальному процессу и закрытым первичным документам, а не по Task state.

## Наблюдавшийся физический старт

После полного preflight реально стартовал Test_PulseLib_StorageComponents.exe:
PID14708, creation_filetime134411160332300254, собственный runtime
C:/Projects/nmsdk-axone-runtimes/d23db61e-startup17-n14-01.
Job Local\\TimeLearner-0e23fc17-60b2-4a3f-a169-7fb44d527cd7 имеет
memory_bytes8589934592/maximum_processes8. Его identity и применённые
limits получены из штатного backend. Runtime fingerprint
6595e2a9133327bdc818b24adf3dd006980cbbd24b530d64590630bf04ba423e.
Внешний owner сохраняет прежний10GiB/32/87000с.

В Attempts/portable-native-317-start сохранены7 технических файлов18524B:
фактические process identities/limits, полный preflight, runtime manifest
и постоянная отметка первого запуска. Это свидетельство старта,
не закрытия, успешных17 assertions или полной научной P8. Действующий
Native не перезапускается; его консолидация, seal/accounting и независимый
engineering reader выполняются после подтверждённого закрытия Job.

## Первые отрицательные наблюдения действующего Native

При живом PID14708 журнал уже зарегистрировал исключение
arbor_interleaved_invalid_whole_model в трёх новых startup checks
(managed/local/mixed), а также в managed-проверках2/4/8 получателей.
Проверка отклонения чужого пакета до Start завершилась положительно.
На момент этого чтения исполнялась следующая managed-проверка16.
Это промежуточный фрагмент; итоговое число прошедших/отказавших cases
и закрытие устанавливаются только по полному JUnit и backend result.

В исходнике исключение выдаёт Whole() после IdentifyModel(network),
когда valid=false. В startup fixtures конструктор уже прошёл, а Start
отказал после попытки подключения cohort. Whole() не переносит массив
diagnostics IdentifyModel в текст исключения, поэтому конкретная причина
не установлена. Нельзя объявить её ошибкой физиологического правила,
неудачным обучением или следствием числа получателей только по этому тексту.
Следующий разбор должен сохранить исходные17 исходов и получить точную
диагностику идентификации в отдельной версии/пробе. Работающий d23 и
первый Native17 не меняются и не повторяются ради диагностики.

## Закрытый отрицательный результат и консолидация320

Первый unsplit Native17 завершился естественно с кодом1 за740.61с:
все17 cases наблюдались и завершены, пропусков нет,16 failed/1passed.
Backend validity=valid, cooperative_capture=completed,
runtime_provenance=loaded_files_captured; Job и потомки закрыты без
принудительного завершения. Внешний owner закрыт с1 за1286.08с.
Четыре AX SDK сохранились. Это валидно наблюдавшийся отрицательный
инженерный gate; успешное обучение или научная P8 им не подтверждаются.
Неопределённое models_executed исходного результата сохраняется.
Attempts/portable-native-317-terminal содержит6 технических файлов20529B,
включая полный17-case JUnit; тяжёлые модельные данные в Git не включены.

Объявленная отдельная операция320 копирует только закрытые данные и
не исполняет модель. На .14 её own Job ограничен1GiB/8/1800с. Реальный
closed output помещается в отдельный транспортный предел2GiB; исходные
лимиты Native24ч/8GiB этим не меняются. Переносится каждый фактический
файл, включая исходные отрицательные результаты, и неизменные owner proofs.

По Rootf412be396f28158632ba424d396a4fad23e18303 копирование завершено
natural0/allclosed за38.72с. Все229 исходных Native-файлов и7 дополнительных
owner/source proofs консолидированы в236 файлов684981703B на .15:
E:/Nmsdk-AxoneTimeLearner-Data/NativeChecks/startup17-d23-n14-01.
SHA проверены, исходные файлы .14 и SDK не изменены; существовавшие
центральные claim/start markers совпали, не перезаписывались.

На .15 отдельный bounded metadata Job по Root0322edc32919e346904441cbb6865cdcac88224d
проверил полный каталог, точные PID/FILETIME и закрытие Native, независимо
прочитал исходный JUnit и подтвердил тот же17-case/16failed результат.
Использован прежний проверенный typed sealer316, его файлы сверены с Git72907e4b.
Пакет запечатан и повторно проверен. Pointer:
Seals/startup17-d23-n14-01/pointer.archive.json,
1276B/SHAbc1772c4796fc35ff255e52225e577c1d5e900f5afcd603b380ca30b27829136.
Quantity reservation8GiB закрыта по этому pointer с фактическим объёмом;
превышения и over-capacity нет. Native17 не повторялся.

Положительная консолидация/независимое чтение сохраняет отрицательный
вердикт algorithm_passed=false. Следующая разработка должна установить
точные diagnostics IdentifyModel и исправить взаимодействие контроллеров,
сохраняя сами проверки целостности. Полные M=4/Cal/Test и P8 ещё открыты.
