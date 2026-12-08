# Первая компиляция durable ObservationStore и изменённого Cal394

Runtime388 принят и остаётся неизменным источником ожидающего первого
Native23. Его Cal/Pulse7e24 не содержит нового store. Подготовка394
компилирует действительно другой C++: PulseD497 против7e24 добавляет
AxoneArborObservationStore.cpp/.h и меняет Cal.cpp/.h; Root Tests против9475
меняет NativeProbe.cpp и добавляет ObservationStoreChecks.inc.
Diff/commit identities проверяются до compiler, повторного codegen388 нет.

Новая область строится из всего Tests/Integration, четырёх Pulse source
файлов и тех же scoped Bin fixtures. Для Git-материализации используются
ls-tree и cat-file --batch только объявленных blobs, с проверкой Git SHA1
и file SHA256. Git archive здесь не вызывает чтение отсутствующих Docs
вне scopes. До первой компиляции отдельно выполняются новая AST/source
declaration, genuine deltas, полная материализация228 blobs, чтение настоящих
Ninja templates и построение трёх compiler argv без запуска compiler,
а также non-spawning main/worker probes квалифицированным helper385.

Настоящая сборка использует существующие MSVC14.40.33807, Qt5.15.2,
Ninja/CMake cache, saved environment и124 carried objects/libraries
принятой373/base686. Vcpkg/vcvars/новая CMake конфигурация не запускаются.
Заново компилируются только изменённый Cal, новый Store и изменённый
NativeProbe. Объекты Cal/Store добавляются к линковке, Native заменяет
старый Native object. Истинные consumed headers проверяются после каждого
compile и повторно перед закрытием. Runtime размещается отдельно от388;
полный текущий SDK и P7 corpus310 не объявляются пересобранными.

Только list пяти новых Store/Declare tests, без исполнения тел:
3 pure Declaration и2 настоящих filesystem/model fixtures. Model fixtures
ожидают отдельного запуска после closed accounting первого23; очередь391
и исходные P6 не перезапускаются и их frozen sources не изменяются.
Реальные runtime artifact admission, Store5 Native и независимое чтение
ещё обязательны. Эти пять инженерных проверок не заменяют научную P8.

Сборка:6ГиБ/16process/7200с,priority BELOW_NORMAL,auxiliary1800с,вывод2ГиБ.
Предварительная проекция:2ГиБ/16/1800с. Память и диски проверяются до
реального запуска. Новая компиляция может готовиться одновременно с
действующими P6: её own paths не меняют frozen SDK/build/runtime, а тела
моделей5 не запускаются. Все процессы собственные, учёт через Windows Job.

При успешном obj/EXE и последующем metadata failure использовать готовые
артефакты. Если компиляция остановится на Store, уже успешный Cal также
нужно сохранить; целую такую же сборку ради оформления не повторять.
Local разрешён только source/config/doc/Git/transport; AST/compile/models
и обработка выполняются на.15. Source-only статус сохраняется до фактов.