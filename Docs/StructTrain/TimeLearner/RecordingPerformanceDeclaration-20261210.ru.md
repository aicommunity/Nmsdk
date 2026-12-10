# Технические измерения памяти и IO

Это подготовка измерений R1–R4, не положительная приёмка производительности.

Recording-WriterMemory-20261210-a1 использует отдельный Rdk source projection
505e0ad29e1547bce62f7d502ab0ba43831436fd: только Core/Utilities/Recording и
Tests/Recording, 15 выбранных файлов. Exact pack/файлы проверяются до и после
сборки; compiler/CMake/make совпадают с проверенной Linux SDK. Отдельные source,
build и readback каталоги, cgroup1GiB/tasks64, Main1slot/1GiB/256MiB disk,
max192MiB новых файлов, floor16GiB, nice10, один CPU. Полную SDK эта сборка
не изображает; loaded-process maps вспомогательного codec CLI остаются unknown.

Каждый memory profile запускается новым процессом. IDs: memory-1, memory-4,
memory-256. Первые два используют 1024×1024 float64 matrices без большого
входного vector; последний — 256 активных потоков по17 каналов и128 samples.
Фиксируются реальный RSS до writer, прежний HWM и итоговый getrusage HWM,
после закрытия и строгого C++ readback. Python повторяет полную semantic closure
и counters. Числа включают codec, allocator и readback; import/export нейронной
модели не измеряется. Если все RSS deltas ≤8MiB, это более строгий верхний
результат для этих профилей. Если нет, требование памяти не объявляется закрытым:
нужны измерение live allocations/codec либо исправление, а не вычитание
предполагаемой памяти codec из наблюдённого RSS.

Дополнительные IDs: permission-denied (реальный EACCES в собственном chmod0555
каталоге непривилегированного user) и file-limit (RLIMIT_FSIZE=4096 только в
отдельном exec-child, SIGXFSZ ignored). Оба должны отказать; корректный префикс
partial file не должен объявляться complete. Это не реальный ENOSPC и не
обрыв общего SMB mount. Чужие mounts, процессы и права не меняются.

Для последующего A/B NativePerformanceCapture читает /proc main process после
реального native work и до существующего capture-ack. Проверяются pid/start,
executable, boot/uid и подписанный contained request. Записываются CPU ticks,
VmHWM/VmRSS и logical/kernel IO counters. Это не измерение SMB network traffic;
поздний teardown после ack не измеряется. Отсутствие counters блокирует только
performance claim, не превращает законченные физические observations в invalid.
Native import/export входит в этот интервал; память writer рассматривается отдельно.

recording_storage_stats проверяет wire и semantic closure без materialize и
сводит каждый physical byte в trace/events/model_objects/snapshots/metadata/
container framing. Model objects уже qCompress: raw payload не означает
развёрнутый размер native model. Результат не является коэффициентом экономии
или scientific verdict. Пять local/SMB чередующихся пар и их ≤5% gate остаются
отдельными обязательными проверками.
