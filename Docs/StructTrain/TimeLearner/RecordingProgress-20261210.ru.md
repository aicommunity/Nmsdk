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
