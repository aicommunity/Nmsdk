# Независимая привязка процесса scoped Native23

Подготовка8.12.2026. Прежний readiness21_closed_reading.process_binding
относится к иному запуску:8GiB/8/86400с, перенесённый runtime и другие пути
манифеста. Он не допускает новый Native396 с6GiB/16/28800с автоматически.
Новый scoped_native_process_reading.py проверяет отдельно объявленные лимиты,
точный source/runtime/manifest, целый фильтр, JUnit/capture paths и kernel
PID+creation FILETIME по внешнему свидетельству. Старый reader не меняется.

Проверяются suspended-before-limits, один и тот же Job в трёх документах,
естественное закрытие без force, допустимый завершённый code0 либо code1,
kernel creation/exit/CPU times, полное равенство request.runtime, fingerprint
и backend/build_flags coupling. Отрицательный assertion exit1 допускает
учёт завершённого исполнения, но не превращается в passed engineering gate.
Эта функция не проверяет физические hashes, loaded-module capture, JUnit
или научные окна; эти проверки остаются обязательными для полного reader.

13 source checks покрывают новый профиль ресурсов, удержанный failure,
подмену прежних readiness budgets, PID reuse/FT, неверный exit/CPU time,
живой/forced/unresumed процесс, другой Job, исходную пропущенную backend
связь, другой EXE/fingerprint/runtime, split/omit/reorder/add фильтра,
JUnit/capture escape и source/manifest/cooperative/artifact bindings.
Fixtures рукописные: OS Job, EXE, модели и старый readiness21 не запускаются.
Старый сохранённый readiness21 process-result только прочитан по schema/
полям на .15 для сверки с фактическим контрактом backend; не пересчитан.

Qualification только на .15, OwnedWorker512MiB/16/600с. До её фактического
закрытия это подготовленные исходники. Внешний witness настоящего Native396
ещё должен быть получен после его создания, до независимой итоговой приёмки.
Функция не подменяет full23 reading или научнуюP8 и не разрешает Native5.
