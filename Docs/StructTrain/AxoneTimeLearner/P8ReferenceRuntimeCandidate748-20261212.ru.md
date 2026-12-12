# Кандидат runtime и фактический профиль748

Отдельная Root ветка work/axone_timelearner/748-reference-runtime-sdk:
8765214eaff4c04c3abe72f260e03130db3c1535, parent
870813fdf0f8fcd241bc640178185e1bcf09fe64. Отличие tree ровно одно:
Libraries/Nmsdk-PulseLib закреплён на cdf64ee8fed7c1e7ccf204ff463fc9d801cbb16f.
Коммит создан через отдельный временный Git index, опубликован в origin;
индекс/HEAD/рабочая копия текущего Root и прежний Pulse checkout не изменялись.
Это кандидат для сборки и проверки, не приёмка и не merge в axone_timelearner.

## Реальная проверка748

На .15 metadata-only748 natural0/valid/allclosed/noforce за3.21954s,
creation134415349372554245, exit134415349404234850. Исходный735protected index
и единственный actual CMakeCache проверены по размерам/SHA.
Cache C:/Projects/nmsdk-axone-builds/686dbaf1-axone-packet-ready-release-01/CMakeCache.txt:
43816B/754f2aca1deabb2a907a84a7da9ff155c83268f5a82e0c39f6d489da3a0e0ec9.

Подтверждённые параметры:
- CMAKE_COMMAND C:/Qt/Tools/CMake_64/bin/cmake.exe;
- Ninja C:/Qt/Tools/Ninja/ninja.exe, генератор Ninja, Release;
- compiler C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Tools/MSVC/14.40.33807/bin/Hostx64/x64/cl.exe;
- Qt C:/Qt/5.15.2/msvc2019_64;
- dependencies C:/Projects/nmsdk-axone-deps/v143-5cad-localqt-tests;
- vcpkg C:/Projects/vcpkg-5cad, triplet x64-windows;
- BUILD_TESTING ON, toolchain исходного SDK cmake/vcpkg_toolchain_from_env.cmake.

Доступная RAM23118778368B, freeC246631006208B/freeE1664836018176B.
Сборка не запускалась, SDK не менялись, scientific_runtime_admitted=false.
Результат сохранён .15E Reviews/p8-reference748-build-inspection-01 и
C:/Projects/nmsdk-axone-control/p8-peer748-aqua3060-01.

## Следующие проверяемые действия

Подготовить8private repositories нового SDK в C:/Projects с точными
Root8765214e/Pulsecdf64ee8 и остальными gitlinks кандидата; заморозить source
closure до компиляции. Не копировать старый CMakeCache с прежним source root.
Выбрать новые build/runtime/evidence каталоги и перенести подтверждённые
compiler/toolchain/features в новый configure. Старые SDK, deps и binaries
действующих опытов не модифицировать. Все потребители изменённого C++header
должны быть пересобраны; прежние96OBJ не являются ABIдоказательством.

Перед компиляцией заново проверить ресурсы; ограничить собственный aggregate
Job и compiler parallelism. Сначала build, затем3новых integration cases и
обычные teacher/activity регрессии, самостоятельное runtime/provenance чтение.
После этого — научный D2 с полным сохранением данных и отдельным claim.
P7 удерживается до полного научного аудита/отчёта и обсуждения с пользователем.