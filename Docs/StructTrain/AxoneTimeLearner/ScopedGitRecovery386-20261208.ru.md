# Освобождение памяти и восстановление Git metadata386

## Фактическое состояние

Проверка .15 в15:27:39UTC показала28253421568 свободных bytes RAM из
34207805440 (26.3 из31.9ГиБ), свободно255695097856 bytes на C: и
1693761523712 на E:. Чужой PowerShell не изменялся. Watcher381 сам
дождался памяти и зарегистрировал исходную380; повторного dispatcher нет.

Source385 после этого действительно выполнен: все9 probes прошли,
собственный Job natural0/valid/allclosed/no force,18.4899831с. Проверка
source/Git, disabled recipe и non-spawning main/worker/seal dispatch не
является проверкой физической модели. Models/native/compiler=false.
Proof385:1788 bytes, SHA
`d2bf151148e2ba39453c200780e0a9b4d2badbdad9859013019631c3ab6bf20f`.
Creation/exit FT worker134412174019614953/134412174203867613.
Conhost9960 присутствовал при сигнале завершения main и закрылся естественно
до итогового allclosed. Эти9 probes повторять ради metadata не нужно.

Полные raw receipts385 ещё предстоит доставить и включить в Git: после
получения owner/proof через SSH связь с .15 стала завершаться connect timeout;
проверка .14 также дала timeout. Это не terminal evidence остальных задач.
P6/319/375 и удалённые Native не перезапускались; их следующий статус надо
снова проверить по фактическим handles/closed evidence после связи.

## Отказ первой380 до compiler

Первоначальная380 закрылась process_error1/valid/allclosed/no force,
46.5960165с, FT134412171379936398/134412171845152183.
Proof1329 bytes, SHA
`59391ded9b8e8050805c953e03d72914f7f81aa9ead99e7c4f40dca01a8be957`.
Progress остановился на materializing_declared_new_source. Ни objects,
ни compile-results, ни EXE не появилось. Это не отрицательный нейронный
результат: **компилятор и модели ещё не запускались**.

Ошибка helper выглядела как tarfile.ReadError(empty file). Отдельно выполнены
две немодельные диагностики Git archive: исходный вызов и вариант с явным
work-tree. Оба вернули128 и0 bytes архива, stderr совпадает:

```
fatal: unable to read tree (cad850fc372b2d553a80266ad2f26008f21bf8f7)
```

Локальный Git однозначно относит этот tree к
Docs/StructTrain/AxoneTimeLearner/Attempts/accounted-finalization374-accepted-01
в исходном9475. Это metadata вне запрашиваемого Tests/Integration.
Следовательно, scoped ls-tree недостаточно для проверки готовности общего
archive: ему понадобились деревья вне source scope. Явный work-tree данный
отказ не исправляет; менять global core.worktree/safe.directory не требуется.

Диагностика хранится на .15 в
E:/Nmsdk-AxoneTimeLearner-Data/Reviews/arbor-materialization386-diagnostic-01.
Она не перезапускала старый builder, compiler, Train или Native.

## Подготовленный пакет восстановления

Вне репозитория подготовлен
E:/Science-Repo/nmsdk-axone-review/arbor-materialization386-object-repair-02.
Его компактный manifest приложен к этому протоколу. Пакеты содержат только:

- все tree metadata и gitattributes blobs точных frozen commits;
- Root9475:219 source files Tests/Integration;
- Pulse7e24:Cal.cpp и Cal.h;
- Bin27ff:4 файла receiver-activity-controls-v1.

Gitlinks учитываются как отдельные repositories и не разворачиваются через
родительское дерево. Pack строится по прямым OIDs без recursive history.
Непривязанные научные Reports/data blobs в пакет не добавлялись.
Всего3 packs примерно4.4МБ; они не включаются в Git. Первый локальный
payload01 остановился на проверке grammar Gitlink ещё до формирования
пакетов и заменён новым02; для сервера использовать только02.

Пакет пока не импортирован на .15. После восстановления SSH нужно:

1. Доставить и проверить raw hashes3 packs/списки OIDs, импортировать в
   существующие object databases без смены HEAD/worktrees/источников SDK.
2. Проверить наличие/типы каждого заявленного OID, frozen commit/tree/scoped
   blob identities и Git archive требуемых scopes. Не сканировать физический
   namespace Reports и не выдавать scoped recovery за полный clone audit.
3. Сохранить первичные closed receipts380/381/385 и диагностики, не повторяя
   уже закрытые source probes/AST или успешные373/361 компиляции.
4. Выполнить **новую попытку первой реальной компиляции** Cal+NativeProbe
   из9475/Pulse7e24/Bin27ff в новых owner/output/task namespace. Старые380
   не перезаписывать. Можно использовать новый thin control wrapper над
   неизменным оригинальным build(), явно разделяя wrapper root и compiled
   source root и меняя только собственные output/owner paths. Все старые
   flags/limits6ГиБ/16/7200с/aux1800 и23 IDs должны сохраниться.
5. Проверить настоящее полное закрытие новой сборки, actual artifacts,
   manifest/recipe и немодельный preflight перед единственным Native23.

Для первых двух действий подготовлен
`Operations/source-recovery-386/recover-arbor-source386.py`.
Его код ещё не исполнялся и не прошёл server AST/dispatch qualification.
Он требует собственный Job512МиБ/16/1800с и2ГиБ начальной свободной памяти.
Проверяет source/policy/manifest, SHA всех assets, direct object lists,
наличие/типы каждого OID до/после additive index-pack, неизменность cache HEAD
и все225 source blobs в архивах3 repositories. Git stderr сохраняется до
проверки tar, чтобы отказ не скрывался под empty file. Отдельные scope
receipts пишутся только после завершённой проверки данного repository.
Полный blob closure всего repo не заявляется; working tree/refs не меняются.
Запуска compiler/EXE/модели/Native и повторной380 в этом коде нет.

Исполняемый payload уже подготовлен локально вне Git:
E:/Science-Repo/nmsdk-axone-review/arbor-source386-recovery-payload-01,
control root96bf73b91/Binfbc54cc1. Entry12850 bytes,
SHA `8ab0f716658d8d2d4543a5d0e90dcacc1a0e15d2a2cf8a4822153ec6b78c14cd`;
source descriptor3226 bytes,
SHA `f9b69527afeb7df6830857d5ef21a073396105b672a0e897337631469b4bb380`.
В нём2 control packs и6 recovery assets (3 object packs+3 OID lists).
Payload ещё не развёрнут и не исполнялся. Наличие локального пакета не
означает восстановленный серверный cache или выполненную компиляцию.

Ни одна успешная machine-code compile380 пока не существует. Если в следующей
попытке появятся хорошие objects/link, metadata-отказ должен исправляться
с сохранением этих bytes, без повторной компиляции ради оформления.

P6 по последнему доступному authority15:25UTC:170/260 main+50 local=220/310
полных,10 partial отдельно и80 ещё не закрытых. Full P7/P8, store5 runtime,
M4 Cal/Test, финальная интеграция и чистая воспроизводимость ещё нужны.
Дендритное сравнение отложено; единицы потенциала условные.
