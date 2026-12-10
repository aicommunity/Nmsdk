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
