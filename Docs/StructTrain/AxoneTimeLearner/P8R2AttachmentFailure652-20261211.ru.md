# P8: первая физическая R2 пара652 — отказ подключения контроллеров

## Подтверждённое исполнение

Оригинальные два условия647 выполнены впервые на .15 из producer Rootba23d410646b9a23fe24ce67215b41b112db6881/Binffe3e4ddcf84ef0a034654f1735239b510695ee4. Предварительный650 отказал до Native/claims; его история сохранена отдельно. Полный monitor651 прошёл actual preflight; в packet652 13исходников,11critical source records совпадают с651.

| Условие | Native PID / creation FILETIME | Exit FILETIME | Закрытие |
|---|---|---|---|
| seq |9052 /134414949801854883|134414949899854043|code1,valid,allclosed,noforce|
| roundrobin |8684 /134414949802414064|134414949903174039|code1,valid,allclosed,noforce|

Aggregate16368/FT134414949464969527→134414950125998725 завершён естественно,66.125с; Job bfee2a79-64e9-40be-aea3-be22724b4610. Native wall accounting25.105/24.973с включает preparation; gtest body5.264/5.592с. Cooperative capture completed,45modules observed. Обе исходные claim directories употреблены и остаются на месте. Runtime/tickets/данные не подменялись. Resource guards не запрашивали остановку.

## Результат и его границы

seq: C++ exception `arbor_sequence_controller_attachment_failed`.
roundrobin: C++ exception `arbor_interleaved_attachment_failed`.

Это технический отказ подключения контроллеров до обучающих окон; не отрицательный результат способности обучаться и не завершённый Train/Cal. Assertion inventory полный(1/1), assertion failed; complete в case controller означает завершённый сбор закрытого исхода, а не научный успех. Полная scientific TrainCal/Test/cold acceptance отсутствует.

По чтению исходников e9d93b800014f5de3201ed1738d5c33a896848c8 оба пути вызывают AttachControllerImpl через sequence/cohort. Этот helper возвращает подробный report.reason, но внешние Need исключения сохраняют только общий attachment_failed. Поэтому из сохранённого stdout нельзя честно определить внутренний провал: dependency checks, factory/Build/Init, lifecycle и остальные проверки пока остаются кандидатами, а не установленной причиной. Проверка полного причинного соответствия исходников бинарнику и детализация причины ещё нужны. Не ослаблять защиту retained physics ради прохода.

## Сохранение и следующий шаг

Все367файлов исходного aggregate/primary скопированы и побайтно сверены по SHA256 на .15E: Reviews/p8-original-R2-pair652-closed-01. Полный inventory сохранён;38compact metadata +inventory/attrs в Git Attempts/p8-closed652. Тяжёлые бинарные/модельные данные в Git не добавлялись. Исходные каталоги неизменны. Попытка live-startup snapshot опоздала к естественному закрытию; незавершённый Reviews/p8-original-R2-pair652-startup-01 не является доказательством live или научного успеха.

Далее: получить детальный attachment reason (предпочтительно из существующих журналов; если его нет — отдельная диагностическая сборка с сохранением report.reason), воспроизвести на инженерном тесте подключения без обучения, исправить причину, проверить retained physics и несколько roster. Только затем оформить новый контролируемый технический повтор с явной lineage652/новым runtime и отдельным допуском. Исходные scientific keys/claims не сбрасывать, Native652 автоматически не повторять. Исходные tickets не переиздавать; их учёт/закрытие требует отдельного проверенного archive contract. Остальные14Native не изменялись. ПолнаяP8, P7 и общая цель остаются открытыми.