# Независимое наблюдение живого kernel процесса первого Native396

Подготовка8.12.2026UTC. Native396 уже зарегистрирован один раз, его worker
17860/creation134412325386635700 ещё ждёт разрешённый host slot. Для будущего
чтения403 нужен независимо наблюдённый live PID/FILETIME/executable Native.
Повторять Native ради этого свидетельства нельзя. Новый observer не меняет
controller396, его claims, архив, runtime, очередиP6 или host admission.

native_kernel_witness.ReadOnlyProcess открывает только
PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE (0x101000). До/после получения
QueryFullProcessImageName/GetProcessTimes проверяется живое состояние того же
удерживаемого handle. PID reuse, чужой exe/runtime, закрытый процесс и неверные
limits/job context не принимаются. Закрывается только handle наблюдателя.
Observed original worker/Native не присоединяются к Job наблюдателя и не
получают права termination через его handle. Job содержит только Python worker.

observe-native396-404.py держит query/synchronize handle исходного17860,
проверяет FILETIME и ждёт конкретный owned-process.json первого396 с шагом
200мс. После появления metadata открывается отдельный kernel handle Native;
PID/FILETIME/exe сверяются с объявленным runtime и исходной записью. Immutable
kernel-witness.json на .15E содержит наблюдённую identity, SHA metadata/source,
UTC и точный scope. Это не доказательство lifetime loader closure или kernel
membership чужого Job: эти проверки остаются403/402 и исходному backend.

Ограниченный observer256MiB/8process ждёт до48ч; внешний Job174600с. Малый
progress пишется раз в10с, foreign original handle проверяется kernel wait.
Исчезновение/exit до live sample не превращается в «модель не запускалась».
Неполученное свидетельство сохраняется отказом без автоматического Native retry.
Факт наблюдения процесса не является научной/engineering приёмкой его результатов.

Квалификация:8 новых pure tests exact access/close, PID reuse/exe/fingerprint,
exit during query, смена identity, усиленные rights и missing context. Затем
два реальных sample собственного Python-процесса и read-only sample живого
original17860 по известному FILETIME. Это не Native witness и не модель.
Штатная source closure SDK686 сверяется до/после. Квалификация только .15,
256MiB/8process/900с. Исходный протокол в Bin source_only/observation_allowed=false.

После положительного результата точные квалифицированные entry/module bytes
получают отдельный опубликованный admitted recipe с реальными proof/owner refs.
Наблюдатель регистрируется однократно, без повторения8 tests для metadata.
Настоящий Native witness не заявляется до фактического kernel sample.
Затем закрытый396 читается403; Store5, полная научнаяP8 и вся P7 остаются
самостоятельными незавершёнными задачами.
