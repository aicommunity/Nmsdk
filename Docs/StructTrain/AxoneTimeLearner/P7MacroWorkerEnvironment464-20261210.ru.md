Срез10.12.2026/464: полный CPP corpus462 принят и не меняется. Первая macro46301 остановилась до compiler из-за Git PATH фонового User; исходный process_error1/allclosed/noforce22.8454985с и12 raw receipts41206B сохранены. Новая02 с явным Git PATH и теми же четырьмя compile-дельтами зарегистрирована один раз:AX464-P7-Complete-Corpus-Macro-n15-02, PID17072/FT134413345243977412, JobLocal\AxoneWorker-ea644951-54c4-4956-a8c3-4fc6ebfa17f1 подтверждён живым00:02:08UTC. Compiler/артефакт ещё не приняты. Далее artifact/runtime/1+10/независимое чтение/16740/1674 P7, scientific P8, интеграция, чистая воспроизводимость и отчёт. См. P7MacroWorkerEnvironment464-20261210.ru.md.

# Git в собственном worker новой scoped-сборки

46301 завершилась до compiler: исходный worker1976,
FT134413342636640733→134413342864950701, process_error1/allclosed/noforce
22.8454985с. Proof34997B SHA256
a59cdac828cf17570fff34392bd79d28fcb74e976e7f15537a1f442eaf4dcfa3.
Причина — отсутствие git в PATH фонового User при source_closure(BASESDK).
Compile/link/listing не запускались, OBJ/EXE не создавались.

464 вводит source/output/job02 и явный каталог проверенного Git в PATH
worker до импорта/вызова runtime.source_closure. Compiler получает прежнюю
saved environment отдельным объектом; его переменные не заменяют PATH
управляющего Python-процесса. Проверяется исходный отрицательный46301;
старые namespace и результат не исправляются на месте.

Принятый полный corpus462 не создаётся повторно. Ровно одна новая TU,
четыре разрешённые compile-дельты, фактические старые linker inputs и
полный16751 listing сохраняются. После codegen нужны закрытый lifecycle,
artifact/runtime admission и реальный1+10, затем16740/1674 P7 и научныйP8.
