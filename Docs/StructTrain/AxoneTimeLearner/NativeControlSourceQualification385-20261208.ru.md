# Немодельная проверка границ контроллеров383/384

Подготовлен `Operations/native-control-385/qualify-native-control385.py`.
Он ещё не исполнялся. Это следующий source-check после двух реальных AST
в384; повторять уже выполненный AST ради оформления не нужно.

Проверка должна работать на .15 в собственном Windows Job512МиБ/16 процессов/
1200с. Для неё предусматриваются отдельные source/output/owner/job каталоги
`native-control385-*`. Она не запускает compiler, EXE, Calculate, Train,
Cal или Native, не принимает закрытый runtime и не создаёт его first claim.

Девять проверок:

1. Настоящая source/Git declaration383: точные controller/helper/recipe bytes
   и gitlink. Это metadata-проверка; закрытые объекты380 не читаются.
2. Настоящая declaration384 должна отвергнуть текущий отключённый recipe с
   null runtime records до какой-либо приёмки артефактов или модели.
3. Main383 передаёт ровно `--worker`,2ГиБ/16/1800с в non-spawning backend spy.
4. Main384 Native передаёт `--worker`,8ГиБ/32/203400с в такой же spy.
5. Main384 preflight передаёт `--worker --preflight`,2ГиБ/16/1800с.
6. Route383 `--worker` вызывает только назначенный stub.
7. Route384 `--worker` вызывает только назначенный stub.
8. Route384 `--worker --preflight` выбирает нужный режим.
9. Route384 `--seal` вызывает только seal stub.

Worker bodies/audit/run_native_gate заменяются запретами до проверки main.
Синтетический backend ничего не порождает и помечает свои metadata явно
synthetic_source_spy. Его owner-файлы пишутся только внутри qualification
output. При отсутствии реального result main обязан остаться incomplete;
фиктивного Native PASS/Job proof не появляется.

Source descriptors для этих probes размещаются в отдельных каталогах
native-control385-artifact383-source-01 и native-control385-native384-source-01.
У импортированного target-модуля только OWN перенаправляется на такую копию;
исходные controller bytes не меняются. Настоящие arbor-artifacts383-source-01
и arbor-native384-source-01 остаются свободными для будущей приёмки и
активированного actual recipe. Отключённый template не занимает их навсегда
и не требует переписывания замороженного источника при активации.

Настоящие attempt/owner/job/claim каталоги383/384 должны отсутствовать до
и после проверок. Если настоящий этап уже начат, этот source-check не следует
повторять. Собственный qualification Job, напротив, должен закрыться реально
и естественно; его proof отличается от синтетических main-spy записей.

Подготовка source payload и Git packs — metadata-синхронизация, не сборка.
Она не меняет HEAD/worktrees старых SDK, чужие процессы или P6. Исполнение
будущей проверки допускается только при свободной памяти; новая очередь
ожидания или автоматическая регистрация target380 для этого не создаётся.

Успешные source probes не заменяют реальный wrapper/preflight, приёмку
закрытой380 через383, публикацию actual runtime recipe, единственный Native23
и независимое чтение всех физических окон. Полная программа P7/P8 остаётся
незавершённой; дендритное сравнение отложено, потенциалы в условных единицах.
