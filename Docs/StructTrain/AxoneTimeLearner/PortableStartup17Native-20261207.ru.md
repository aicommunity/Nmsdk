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
