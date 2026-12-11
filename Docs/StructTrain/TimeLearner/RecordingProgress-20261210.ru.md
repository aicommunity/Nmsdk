# Продолжение R1–R4, 10.12.2026

Пауза снята пользователем. Исходная сохранённая точка86fca1b3f0 проверена:
tracked status чистый, child heads совпали с gitlinks. Основная autoPreset и
Axone не менялись. Целевые origin/dendr_timelearner не продвинулись относительно
checkpoint (roote51baba427, Rdk33e9b664, Pulse48bfa118, Basic2927cad5, Bin74d1ca74).
Root fetch получил новые сторонние refs; последующие refresh ограничивать
нужными refs и --no-recurse-submodules. Отсутствующие sparse child directories
не являются ошибкой выбранного полного source projection.

## Проверенный следующий блок

- Model transport schema2: точные SHA объекты пишутся один раз как members
  recording.nmrec; физических model-object .qz files нет. Console хранит growing
  dictionary позиций/SHA и список model artifact records на диске и удаляет
  служебные temp files при успешном Close. Schema1 читается по прежнему контракту.
- C++ ArtifactContainer: полная wire/semantic проверка, pinned SHA frames,
  дисковые индексы, отказ до allocation при недопустимом объёме. Scratch задаёт
  верхний job directory; исходный model directory не используется для temp files.
- Python ModelObjectEmitter/resolver используют общие nmrec members/ArtifactRef;
  ошибки имени/member/position/stored/raw SHA не скрываются legacy fallback.
- [Codec cross-read](RecordingPackedModelCrossLanguage-20261210.json): C++→Python
  и Python→C++, 4 изменённые ссылки C++ отвергнуты. Для одинаковых before/after
  C++ writer оставил 5 обычных файлов на Close, без object directory.
- [Technical v1](RecordingTechnicalValidation-20261210-v1.json): 81 Python tests,
  11 C++ contracts, без ошибок и пропусков. Windows MSVC/Qt5 compile checks прошли.
  Новые native packed roundtrip tests только скомпилированы; исполнение не зачтено.
- Rdk feature checkpoint56a3f751b опубликован. Root закрепляет точный gitlink.

## Полная SDK / native проверки

Новая попытка Recording-SDK-20261210-a1 отказала до spawn/lease: старый Python
runtime manifest обнаружил изменившуюся /usr/lib/x86_64-linux-gnu/libc.so.6.
Отказ сохранён в controls/a1/preflight-failure.json. Проверка не ослаблялась.
Свежий manifest используется в Recording-SDK-20261210-a2; compiler/CMake/make
побайтно прежние. Её source closure — root86fca1b3f0 и старые принятые feature
children из checkpoint, **до нового model packing**. Native gates этой попытки
относятся к этим версиям. Начальный gate/spec и новые native IDs объявлены в
RecordingValidationDeclaration-20261210.ru.md. SDK/native результаты ещё ожидаются.

M40 paths: /media/user/Data/TimeLearnerRefactor, controls/readbacks
Recording-SDK-20261210-a2, source/build/runtime с тем же suffix. Actor остаётся
frozen recording-a350824e-20261207-a2; one CPU, nice10, 4GiB, 6GiB новых файлов,
floor16GiB и существующая Main lease. Старые a7/a8 не изменялись.

Остальные acceptance gates из RecordingPauseCheckpoint-20261207.ru.md сохраняются:
новая native science матрица/recognition/shared UStatistic, embedded primary CSV
и inline proof arrays, controller/diagnostic adapters и budgets, policy independence,
SaveProject dedup, IO faults/RSS, пять local/SMB пар, большие закреплённые corpora,
Data4 publication/restore/scorer/plots и финальное согласованное no-ff closure.
Default остаётся legacy. Полная приёмка и target integration ещё не объявлены.

## Проверки и следующий блок, 10.12

Предыдущая пометка ожидания SDK-a2 снята: полная сборка завершена, исходники,
namespace и framework guards прошли. [Native21](RecordingNative21Validation-20261210-v1.json):
18 recording regressions, deferred-reference cancellation и два schema1 native
roundtrip — 21/21, skipped/errors/failures=0. Main leases SDK-a2 и Native21
released; оба kernel groups закрыты. Это root86fca1b3, до model packing schema2.
Следующая SDK-a3 строится отдельно на roota3f38462/Rdk56a3f751, с двумя новыми
PackedTransportPreservesNativeGraphAndWaveform IDs. Старые SDK не меняются.

[Linux125](RecordingLinuxValidation-20261210-v1.json): sourcea3f38462,
81 recording + 13 composite + 12 statistic + 19 owned Python, без пропусков,
ошибок и failures. Worker .4 closed/released. Отрицательный collision CLI
диагностирован отдельно от результата тестов.

[Data4 restore](RecordingData4Restore-20261210-v1.json): опубликованы точные
R0 objects, восстановлены 529/529 файлов, 88 trials/29646 samples прочитаны
и дали прежние score. В .4 runtime отсутствует Matplotlib: исходный отказ
отрисовки сохранён; native/restore не повторялись. В проверенной локальной
среде отдельно построены 12 Classic и 6 Branch PNG без автоматического CSV.
Оба overview просмотрены: видны фактические input и Soma, заголовки/оси читаемы.
В этих старых данных нет LT/threshold/spike readout: их приёмкой эти графики
не являются. Большой исторический корпус этой квитанцией не закрывается.

Найден и исправляется consumer defect streaming recognition: calibration
assessment/proposal/confirmation использовали пустой samples vector.
Общий cursor читает vector либо bound reader, проверяет truncation/extra rows.
Observation SHA сохраняет прежнюю canonical identity, вычисляя samples array
потоково. Новая native technical parity fixture объявлена до запуска; она
пока только скомпилирована. Ошибка mandatory reader open/Next отравляет recording
session, блокирует completed Close и пишет отдельный marker с null scientific/
physical verdict. [Technical v2](RecordingTechnicalValidation-20261210-v2.json):
81 Python +11 C++ checks пройдены, без ошибок и пропусков. Windows compile
прошёл для calibration consumers и нового native test; это не native execution.

## Packed native и явный legacy rollback

[Packed native v1](RecordingNativePackedValidation-20261210-v1.json): полная
SDK-a3 на roota3f38462/Rdk56a3f751 завершена; два новых roundtrip на 2000/20000Hz
прошли без skips/failures/errors. Сравнены actual Console packed schema2,
strict native import, asymmetric/high-precision heterogeneous graph identity,
inputs/Soma/clock/waveform. При Close пять физических файлов; общие before/after
objects сохранены один раз. Native/SDK whole groups закрыты, Main leases released.
Полную Classic/Branch job matrix или performance этим результатом не подменять.

SDK-a4 отдельно строится на root88460b6181/Rdka1b4d85d/Pulse5931ab12,
для нового shared cursor/calibration parity test. В её source ещё нет
последующего UStatistic native fixture и explicit legacy policy.

Добавлен [explicit legacy rollback](RecordingLegacyRollback-20261210.ru.md):
подписанная новая оболочка с прежним inner job, отдельная capability и attempt
identity. Console использует старые writers; envelope не означает наличие nmrec.
Прежний CSV/JSON audit проверяет exact namespace/SHA; recording summary не
выдумывает binary counters или scientific verdict. Препарер --legacy не
перезаписывает источник/старое задание. [Technical v3](RecordingTechnicalValidation-20261210-v3.json):
84 Python и 11 C++ tests прошли, без пропусков. Фактический C++ envelope decoder
и отсутствие binary files проверены. Native сравнение трёх представлений
(unwrapped legacy / explicit legacy / nmrec) ещё предстоит на следующей SDK.

UStatistic actual graph fixture с Double/Int, 1×17→1025×257, Reset и mid-run
AverageMode failure скомпилирована Windows. Исполнение ожидается на следующей
source closure; standalone и полный IO matrix пока не закрыты. Аудит
[History.xml](RecordingProjectHistoryAudit-20261210.ru.md) не обнаружил embedded
model copies: каждая save point сохраняется как отдельная логическая запись.
