# Исходные условия локального P8 с общими входами — 565

Дополнительная заранее объявленная когорта содержит56 новых локальных
условий. Она готовит следующий научный блок; семь первых managed
условий и остальные сценарии полного P8 сохраняются.

40 условий:25/50/100/200/480мс, один получатель, matrix_7, uniform/hetero,
teacher plastic/frozen и activity plastic/frozen, complete_sessions.
Ещё16условий:25мс, два получателя matrix_0/1, uniform/hetero, те же4
метода, оба complete_sessions/safe_step_round_robin. Получаются8 пар,
различающихся только расписанием; его safe-step — целая локальная эпоха
с вызванным итоговым проходом. Это не переключение после каждого окна.

Частота20кГц,30001samples,128 окон на получателя и120 learning windows,
физика P5 и receiving bank сохраняются. Исторические ISI binary64,
полные annotations и ticks берутся из принятого Bin8f985b17. Для каждого
случая Cal и будущая отдельная оценочная декларация точно совпадают с
managed counterpart. Все методы получают всю пачку на каждый путь;
teacher использует прежний объявленный offset, а activity — настоящий
выход получателя. Потенциалы в условных единицах. Frozen-режимы остаются
отрицательными контролями пластичности.

Генератор вызывает прежний проверенный private source builder488 и
long-wall binder521 без правки их Own/SDK.111 исходных локальных файлов
и11 managed references (6bindings+5prototypes) читаются как exact Git
blobs. Создаются56 source cases,56 c1 runtime candidates и2 отдельных
индекса —114конфигов, максимум8MiB. Они всё ещё не разрешают запуск.
Проверяются повторная генерация всех56sources, детерминированность
кандидатов, неизменность всех122inputs и реальных authority references,
отсутствие всех56first-claim directories.

8 проверок: семантика всех56 локальных профилей/общие managed targets,
все8 пар расписаний и6 искажений настоящего source: runtime flag,
одинULP inputISI, одинULP teacher, Cal target, доступ кTest и physical key.
Ни эти controls, ни создание конфигов не исполняют нейронную модель.
В будущем TrainCal получит только private case и receiver reference;
256Test-фонов в него не переносятся.

565 только .15, OwnedJob2GiB/16/1800с, весь output≤24MiB.
Новых tickets/reservations/claims, Native, compiler и Train/Cal/Test нет.
Перед научным запуском каждого условия нужны отдельные runtime/resource
и permanent claim admissions, публикация exact config в Bin/Configs и
независимое чтение текущего local/interleaved coordinator. Квалификация
560 на прежних P5 данных не подтверждает current P8 cleanup; interleaved
reader ещё требуется. Общая пластичность, конфликтные требования,
growth/attachment, lifecycle, cold imports и full P8 остаются в плане.
P7 отложен и для565 не требуется. Source до AST/actualrun не принят.

Фактическая565 принята как подготовка inputs: sourceRoota551e03209e7512ed98168d54c5a104708eca6e4/Binb393f249f5d67bec174d093264cdc6d580f82f6f, AST3/3finitepacks (включая122historic input scopes)/ValidateOnly. Worker14600/FT134414380476102970→exit134414381266017588, Jobe01ea5af-b7d3-413b-a9f2-cbd39dd7c98a, natural0/valid/allclosed/noforce79.007с. Все8controls;56sources+56runtimecandidates+2indexes=114конфигов4139585B,122inputsнеизменны,56claimsотсутствуют. Proof948B/SHAe8bb70b17bc5debf4b34987f797a56f3ae5ad2162b2ecc54145d25c041265655.16technicalraw76944B сохраняютсявAttempts/p8-local565;114конфиговпубликуются вBin/Configs побайтово. ActualnewlocalTrain/cleanup/interleaved/nativeadmission/fullP8 не приняты. Первый prospective local-case —25мс/R1/matrix7/uniform/teacher_plastic/seq; будущий запуск имеет отдельный ресурсный admission и не повторяет текущие managedTrain.
