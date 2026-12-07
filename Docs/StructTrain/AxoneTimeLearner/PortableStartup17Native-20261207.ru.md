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
