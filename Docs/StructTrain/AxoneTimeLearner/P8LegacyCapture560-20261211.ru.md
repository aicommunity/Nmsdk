# Явный контракт старых физических metadata P5 — 560

559 закрыт с reader KeyError `source_events`: worker14728,
creation134414324233214623→exit134414324365296624,
Job `Local\AxoneWorker-37ba2d3e-c4e5-4202-9025-45b68289e548`,
return1/valid/allclosed/noforce,13.234с. Отказ и предыдущий558 сохраняются.

Исторический producer Test_PulseLib_AxoneCanonicalStudy.cpp записывает
полную dense/feedback трассу, probe evidence, actual model identities,
delay before/after, capture/packet flags и source_history с явным scope
native_cache_at_window_end. Source/terminal/reason event tables современного
P8 TrainJson он не записывал. Нельзя считать cache полной историей событий
или дописать реконструированные события в primary как native таблицы.

Для квалификации на этом архиве вводится отдельный явный
`legacy_P5_dense_events_only_v1` capture profile вместе с legacy report557.
Он требует отсутствия новых таблиц и packet_preserved=true, независимо
реконструирует все четыре полные терминальные пачки из dense и проверяет
исходный пакет по объявленным ticks и actual probe. Статус сериализованных
native event tables остаётся unavailable; ничего не фабрикуется.

Default `current_P8_full_native_events_v1` продолжает требовать source,
terminal и reason tables. Каждый из четырёх случаев дополнительно
проверяет отклонение старых metadata современным контрактом до чтения
трасс; метод local при этом не переименовывается в managed.
Основной read_parent новых P8 условий использует только current defaults.

560 сохраняет полную квалификацию512paired windows/480batches,
typed auxiliary, journal/certificates,4withheld format controls и весь
managed50 regression vs accepted547; теперь9positive+28negative=37checks.
.15 2GiB/16/14400с, производные≤64MiB, весь P5 seal/SDK до-после.
Source до AST/actualrun не принят. Современный local P8 coordinator/cleanup
ещё требует фактического P8 исполнения; история P5 его не заменяет.
Native/Train/Cal/Test/компилятор/claims/reserves не запускаются.
Действующие525/527/551/554/555 не меняются, fullP8 открыт/P7 отложен.

## Фактическое начало проверки

Root560 `2f3046eab76657f052677faa8830f2cc9999ac32`,
Bin560 `7690997a75acc80c388c3761b93eb7df570acac1` опубликованы до запуска.
На .15 прошли AST восьми файлов, два finite Git packets и ValidateOnly.
Задача зарегистрирована один раз. Worker13392,
creation134414327848154870,
Job `Local\AxoneWorker-a9a7bb0e-d5f5-43f3-81ae-54ad08130f09`
подтверждён живым с исходным creation time на03:29:50UTC, CPU576.313с.
Чтение дошло до третьей, activity/plastic, истории; полного результата
37checks/managed regression ещё нет. По каталогам промежуточного вывода
не объявляется окончательная приёмка всех случаев.

На03:29UTC исходный100мс Native551 жив с тем же creation time:
14закрытых Train-окон и1Cal. Первичная25мс Evaluation525 имеет92из266
закрытых Test-окон. Ничего из этого не перезапускалось.
