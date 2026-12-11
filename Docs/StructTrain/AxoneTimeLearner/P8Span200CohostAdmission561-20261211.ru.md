# Допуск200мс во второй научный канал .15 — 561

Следующее неизменное условие521:
`p8s_span200_r01_same_o7_uniform_managed_seq`.
Source32929B/38826349… и candidate38583B/5884f886…,
physical key1bdd7498889960dd58f818fe57da3fe773fe9325294d97033df2b9a0209c0ecb.
Планируемая первая попытка562:
`p8-traincal562-n15-span200-r01-cohost-01`.
Входная пачка, receiving bank, алгоритм, runtime c1 и native budgets
6GiB/16/108000с остаются прежними; owner8GiB/32/118800с.
Новые дендритные расчёты и независимый Test сюда не входят.

User разрешил параллельные расчёты. При нынешних лимитах на32ГиБ .15
вводится один дополнительный научный канал, параллельный исходному525.
Старые D/Locks/native-worker.lock, host slot, budgets, SDK и runtime525
не меняются. Новые owner/native locks —
`Locks/p8-n15-cohost-owner.lock` и `Locks/p8-n15-cohost-native.lock`.
Новый канал допускает только одного scientific owner одновременно.
Его8ГиБ считаются вместе с8ГиБ исходного канала, даже если525 уже закрыт.

`p8_server15_cohost_resources.py` читает только два заданных actor525:
owner15796/creation134414036739645376/Job70e4f97f… и
Native11484/creation134414038362443504/Jobe87b0270….
Для живых процессов проверяет retained kernel identity, executable,
членство в конкретном named Job, его реальные kernel limits;
для закрытых использует полные closed receipts. Не перечисляет PID,
не меняет процессы или Jobs и не требует преждевременного late capture.

Перед запуском нужны≥12ГиБ available RAM. Дополнительный memory monitor
декорирует принятый guard524 и на его частоте проверяет actual OS memory.
При available<2ГиБ пишет только own cancel file; закрытие собственного
Native Job выполняет штатный backend. Чужие задачи, включая прежний
CUDA/SmarTrain, не затрагиваются. Это контроль доступного запаса,
не обещание резерва физической RAM или максимального числа процессов.

561 выполняется на .15 как metadata-only OwnedWorker2GiB/16/1800с:
2actual original actor checks,3PID/creation/wallfaults,2изолированных
RAM-monitor fixtures=7checks. Fixtures не нагружают реальную память
и не создают/не останавливают процессы. Затем проверяются accepted520
server15 runtime, исходные521 inputs/candidate и pool quantity.
Резервируется только8ГиБ для200мс; общий preflight32ГиБ покрывает четыре
оставшихся стартовых TrainCal, не весь P8. Claim200мс не потребляется.

Результат — exact runtime-case для публикации в Bin/Configs перед562,
cohost-admission с действительными observations и ticket.
562 обязан повторить preflight, занять новые locks, проверить bytes/SDK,
создать schema2 claim с actual contained owner и запустить только один
исходный Native. Эти обязанности561 сам не исполняет; source561
до AST/actualrun не принят. Full P8 открыт, P7 отложен.

## Фактическая приёмка подготовки

Source561 Root0759968c07876f75ff49c97569fb3482bd42f8a1 /
Bin7f1ac05a20cb4692bb219efaf32f37659c18bded;
AST5, два finite Git packets и ValidateOnly пройдены, задача создана один раз.
Worker3992/creation134414348896584747→exit134414349157633075,
Job `Local\AxoneWorker-6fabbcd0-3ef8-42cb-ad59-b4b6ab6f469b`,
natural0/valid/allclosed/noforce,26.117с. Все7checks пройдены.
Proof1525B/SHAd8d46d73b32cb469a2d5130e24037304c7ac2d2c52f9e6498532ed21511c9ab2;
checks10989B/SHA2759ea8658775d91e7da5ef0c49e0b1872ad58686edb58eaf2814c32cc5d7e7c.

Original525 owner и Native найдены живыми с исходными creation times,
доказанными memberships и kernel limits8/6GiB. Actual available RAM
25096335360B из34207805440B. Три неверных identity/budget отклонены;
оба RAM-monitor fixtures дали ожидаемые own-cancel результаты без процессов.

Runtime-case39950B/SHA542d1b73bddc9ff37f4083d1ae168b5a92eaf6cbc3f90558de6a9845b4902031
публикуется byte-exact в Bin/Configs; cohost admission9638B/c482a5e4….
Единственный ticket8GiB779B/SHA342f00ce5a51e83a039ab3158abce3d8025b04f05f854f7dfedf4f881ab0dd09
зарезервирован, исходный physical claim ещё не потреблён.
19технических receipts82092B сохраняются exactbytes в Root/Bin
под `Attempts/p8-span200-admission561`. Ни Native562, ни Train/Cal/Test
здесь не запускались; после публикации нужен отдельный first-execution stage.
