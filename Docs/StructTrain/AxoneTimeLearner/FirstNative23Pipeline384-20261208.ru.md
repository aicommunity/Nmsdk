# Первый запуск Native23: подготовленный контроллер384

Подготовлен `Operations/arbor-native-384/run-arbor-native384.py`.
Тела контроллеров и Native ещё не исполнялись. Два файла прошли только
короткую AST-проверку на .15; source unit tests и main-dispatch ещё нужны.
Новых моделей, сборок или scheduled tasks в этом шаге не запускалось.
Существующий watcher381 и target380 не менялись.

После наблюдения свободных1.27ГБ в14:46UTC предпринята только подготовка
малой синтаксической проверки двух controller-файлов на .15. Проверка
свободной памяти перед созданием каталога отказала: доступно меньше768МиБ
по свежему progress watcher381. Каталог не создавался, SCP/Python/AST
не запускались. Это ресурсный отказ подготовки, а не ошибка синтаксиса.
Локально проверено только точное соответствие bytes двух файлов их Git blobs.

После нового прохождения memory gate каталог был создан и два точных Git
файла доставлены SCP. Длинная inline SSH-команда была отклонена до Python;
после передачи того же скрипта отдельным файлом AST успешно выполнен
в14:53:32UTC на .15. Проверены admit-arbor-runtime380.py (16755 bytes) и
run-arbor-native384.py (23338 bytes), исходный root115d4e713. Код модулей
не импортировался, Python PID6740/FT134412152119465648 закрылся с exit0,
0.2074101с. Это наблюдение одного короткого процесса с retained handle;
полная Job ownership для этого AST-наблюдения не заявляется.

Raw proof/logs и скрипт проверки сохранены без newline-нормализации в
`Attempts/source-syntax384-01`. SHA proof:
`9e5dd8f42f08f6f0fe2b70655286779cd19da28f5d4ffe605828235175ebdecb`.
Полноценные dispatch/wrapper/preflight и физические тесты этим не заменяются.

## Что должен выполнить контроллер

1. Принять опубликованный в Bin recipe с точными records закрытого
   artifact-owner/proof383 и сформированного runtime manifest. Сверить
   scoped lineage root9475/Pulse7e24/Bin27ff/base686. Native23 проверяет
   первую версию Cal и own-feedback379; последующий store382/383 в неё
   не входит. Показать новый runtime как полный текущий SDK нельзя.
2. Отдельно выполнить немодельный preflight: source/Git, actual manifest,
   DLL/compiler bytes,23 IDs, спецификация native_gate7, независимые
   source-configs379, archive.root.json/NTFS/volume и disk registry.
   Не создавать Native claim и не резервировать количество в этом режиме.
3. Принять receipt этого preflight с тем же controller/root/policy/runtime.
   Дождаться существующего host-slot lock, отсутствия P6 group fence,
   12ГиБ свободной памяти и запаса диска. Дедлайн ожидания48ч не сбрасывается
   при повторной проверке ресурсов. После ожидания снова сверить bytes.
   Живые P6, чужие процессы, claims и ограничения не менять.
4. Зарезервировать количество, записать единственный permanent claim,
   запустить ровно23 IDs штатным `native_gate.run_native_gate` specification7.
   Использовать существующий общий native-worker lock, Windows Job,
   cooperative loaded-runtime capture и OutputBudgetGuard. Другой backend
   и новые OBSERVATION_COUNTS kinds не добавляются.
5. Сохранить runtime/specification, все XML/JSON/raw/logs и фактическую
   inner-process closure. Отдельно сохранить whole worker Job. Не путать
   resumed EXE с доказанным Calculate: при неполном/ошибочном наборе
   models_executed остаётся неизвестным до независимого чтения, если
   нет подтверждения, что Native вообще не был запущен.
6. После закрытия worker выполнить seal и полную проверку архива отдельным
   bounded reader. Посчитать реальный объём в ledger только по проверенному
   pointer. Settlement записать в owner на C:, не менять уже запечатанные
   Native данные. Отрицательный/частичный результат также сохраняется;
   claim никогда не удаляется и автоматического повтора всего23 нет.

## Ограничения первого инженерного запуска

Предусмотрены6ГиБ/16 процессов/28800с для Native. Для самого controller-worker
с ожиданием —8ГиБ/32 процесса/203400с. Немодельный preflight —2ГиБ/16/1800с;
sealer —2ГиБ/16/7200с. Primary output имеет sampled stop8ГиБ/log64МиБ;
для архивирования и quantity предусмотрено10ГиБ с пределом50000 файлов,
минимальный остаток диска64ГиБ. Sampled stop не является атомарным пределом.

28800с — заранее выбранный инженерный предел с учётом фактических26339.9с
старого первого readiness21. Это не измерение длительности новых23 и не
обещание завершения в пределах8ч. Старый21 не повторяется. Исчерпание
лимита сохраняется как технический результат, без автоматического изменения
лимитов и повторения начатого набора.

## Граница готовности

В Bin опубликован **отключённый source template**
`protocols/P8-first-joint-native23-source-v1.json`:
source_only=true, runtime_execution_allowed=false, реальные artifact/runtime
records пока null. Контроллер явно отвергает такой template. После настоящего
закрытия380 и успешного383 нужно подготовить и закоммитить новый recipe с
фактическими records, затем квалифицировать source/AST/dispatch/wrapper на .15
и выполнить немодельный preflight. Существующий template не доказывает запуск.

Accounting complete и отсутствие ошибок assertions — разные поля.
Полный набор из23 завершённых cases с assertion failures может быть полностью
учтён и запечатан, сохраняя native_checks_passed=false. Это не инженерная
приёмка. После запуска требуется независимое чтение **всех23 JUnit cases и
всех физических окон**, включая12 pure checks,8 Cal fixtures и3 own-feedback
controls. Positive Cal/own-output нельзя выводить из одного общего PASS.

Далее остаются новые5 store checks с настоящим round-trip, реальная M4/20кГц
Cal/Confirmation, фиксация моделей и независимая Test/cold replay, полная
матрица P8, P7 и финальная интеграция. Дендритное сравнение отложено по
решению пользователя. Единицы потенциала по-прежнему условные.
