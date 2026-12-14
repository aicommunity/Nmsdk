# Привязка artifact reader к фактической компиляции388

Первая настоящая компиляция9475/Pulse7e24/Bin27ff выполнена в
Reviews/arbor-codegen388-build-01.17:47UTC оба compile results имеют
returncode0: Cal.obj6073679B, NativeProbe.obj24621860B.
Compile core result143B SHA
ae6334aaf01e943e9dfeeaa79dda1882ea852c7f80eb7dc15914f4a6fc39970b;
native143B SHA
c6a3c5e4134d4d36d7381920a6cc577f0a2baf105c4c927cc076625cab796485.
Это ещё не whole build admission. Успешные объекты сохраняются;
повторно компилировать их ради metadata запрещено.

Прежний reader383 указывает на output/owner380, который действительно
остановился до compiler, поэтому его нельзя выдать за accepted runtime.
Новая версия389 сохраняет его полный аудит и меняет только paths на388,
свои owner/output/job и дополнительную проверку wrapper provenance.

Проверяются настоящий closed owner388, его proof/hash и естественное
закрытие; обе compile commands/results, link, inventory23, все225
materialized Git blobs,124 carried inputs, фактически потреблённые headers,
EXE/DLL/startup и неизменность base SDK. Дополнительно обязательны root
wrapper a943b070088a652471756bdde92ce4249c6ac064 и его12801B/SHA
1d5e5a370cb664b717ddf73b8c302829d9deddbae35dbdbcbbb05434640760e8,
cache-parser-corrected=true и отсутствие повторов380/387.
Compiled root9475/Pulse7e24/Bin27ff/base686 сохраняются; wrapper389 не
объявляется полным rebuild текущей реализации store382/383.

Задание actual artifact read:2ГиБ/16процессов/1800с. Перед ним отдельный
новый AST/source/main/worker qualification512МиБ/16/600с с ранее принятым
non-spawning helper385. Старые9probes/14checks/400configs/дваZs не повторяются.
Ни qualification, ни actual artifact read не запускают compiler/EXE/models.

После accepted artifact recipe должны содержать реальные owner/proof/
runtime manifest records и fingerprint. Production namespace384 ещё не
занят; исходный квалифицированный Native controller384 может использовать
новый exact source descriptor и активированный Bin protocol без изменения
своего кода. Затем реальный nonmodel preflight и один первый Native23.
Прежний readiness21 и начатые scientific P6 не повторяются.
P6 host/fence/native lock и quota сохраняются. Полная scientific P8,
независимое чтение23 и store382/383 остаются отдельными обязательными этапами.