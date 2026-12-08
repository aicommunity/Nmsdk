# Первая машинная сборка совместной Cal и собственной обратной связи380

## Состав

Новая попытка компилирует `AxoneArborThresholdCalibration.cpp` и полный
изменённый `Test_PulseLib_AxoneNativeProbe.cpp`. Отдельный исполняемый файл
заменяет прежний NativeProbe.obj и добавляет новый Cal.obj к неизменным
объектам и статическим библиотекам base686. Pulse7e24 отличается от
basea4ea только добавлением Cal.cpp/Cal.h и документа; прежние Pulse API
и Rdk сохраняются. Это scoped extension с явной картой происхождения,
а не полная пересборка текущего root. Финальная чистая сборка остаётся
обязательной.

Переносимые124 link-inputs сверяются с принятым build373. Команды обоих
новых TU берутся из настоящего Ninja профиля соответствующих старых TU:
Core/AxoneArborReadout.cpp и NativeProbe.cpp. Сохраняются compiler,
feature flags и floating-point settings; меняются источники, собственные
выходы и путь явного corpus. Профиль окружения361 и helper lifecycle373
используются без нового vcvars-bootstrap и без повторения fault tests.

MSVC `/sourceDependencies` сохраняет фактически потреблённые заголовки,
включая транзитивные; это штатный [контракт Microsoft](https://learn.microsoft.com/en-us/cpp/build/reference/sourcedependencies?view=msvc-170).
Заголовки собственного source сверяются с материализованными Git blobs,
старого SDK — с его точными Git blobs с учётом только CRLF/LF. Внешние
заголовки ограничены объявленными путями pinned toolchain/Qt/vcpkg.
Сохранённые после закрытия компиляции hashes повторно проверяются в конце
сборки; они не являются реконструкцией отсутствующего исторического
namespace snapshot. Тяжёлый исторический Reports не обходится.

## Граница приёмки

После compile/link выполняется только `--gtest_list_tests` с фильтром
20 новых Cal-проверок и трёх контролей собственной обратной связи379.
Требуется фактическое наличие всех23 IDs. Тела проверок и модели на этой
стадии не исполняются. Полная инженерная и научная приёмка этим не заявляются.

Пределы:6ГиБ,16 процессов,7200с; ожидание compiler auxiliaries1800с.
Исходные SDK/build/runtime не изменяются. Весь Windows Job должен закрыться
естественно с0; иначе исходный отказ сохраняется, даже при готовых объектах.
Повторять ту же успешную компиляцию ради упаковки нельзя.

Протокол: `Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-joint-calibration-own-feedback-runtime-v1.json`.
Контроллер: `Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-runtime-380/build-arbor-runtime380.py`.
Код/протокол публикуются до исполнения на .15. Предыдущие14 source tests,
генерация400 Cal-конфигов, два /Zs, старые21/7 и build373 не повторяются.
Отрицательные lifecycle/audit376 остаются такими исходами.

## Статус

Контроллер и протокол подготовлены. Первый машинный compile/link ещё
не выполнен. После его отдельной приёмки необходимы новый ограниченный
Native23 с provenance/capture и независимое чтение фактических результатов.
Далее остаются положительный M4/20кГц Candidate/Confirmation, durable
writer/reader, замороженный Test/холодный повтор и полная P8. P6 работает
в прежней очереди; источник и критерии текущих опытов не меняются.
