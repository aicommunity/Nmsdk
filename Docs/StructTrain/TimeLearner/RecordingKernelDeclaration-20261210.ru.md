# Проверка нового scheduler и прежнего владения процессами

Recording-Kernel-20261210-a1 использует frozen Python actor dd2686d8f3.
Выполняются97 recording unit checks, прежние actual Linux contained-process/
contained-runner tests и шесть pure policy tests. Точный список IDs сохраняется
в suite.json; пропуск не считается прохождением. Нейронные модели не запускаются.

Новый actual test создаёт только свою sleep unit с CPUAffinity/Nice/CPUQuota,
проверяет kernel proof до exec и фактическую affinity/nice после exec. Затем
проверяет отказы на подменах quota/priority/identity и закрывает всю unit.
Исходный kernel proof, request, binding и closure сохраняются в stdout владельца
с меткой contained_scheduling_actual_kernel, без расширения whitelist окружения.

Все temporary paths лежат в отдельном readback. Main1slot/2GiB RAM/256MiB disk;
outer1GiB, отдельные системные test units до128MiB, последовательно с ограниченным
перекрытием; предел192MiB новых файлов и floor16GiB. Собственные новые units
дополнительно определяются по новому UUID и ExecStart внутри точного TMPDIR
этого задания. Только они могут закрываться после тестов. Чужие units,
реестры и исследования не меняются. Запуски Python descendants, импортирующих
SDK, используют -B. Дерево actor проверяется до и после.

SDK-a7 строится независимо на CPU11; Python driver использует CPU10/nice10.
Старые contained-unit tests намеренно проверяют прежние requests1 без нового
scheduler, выполняя системные sleep/sh/Python fixtures. Для performance
потребуется отдельно actual native pilot с process policy3.
