Production observer зарегистрирован однократно8.12.2026:
AX404-Observe-Native396-Kernel-Witness-n15-01,
source Root7f88be7fa4719ca72ddbac331dcc1de4541606f7,
Bindc8b1c422d2dfb1d76a0ea3f64d6a43add0dc488.
До регистрации проверены transport bytes и точное равенство entry/module
квалифицированным11140/4297B; новый actual formatted wrapper прошёл parser.
Старые8 tests не повторялись. Native/controller396 не перезапускались.

В живом snapshot подтверждены parent14180/FT134412408044443404 и
worker13228/FT134412408066081954. Phase waiting_for_original396_native_identity,
query-only original17860/FT134412325386635700 сохранён; native witness=false.
Owner/result=null при работающем наблюдателе не трактуется как отказ.
Не регистрировать вторую копию по отсутствующему owner, disconnect или timeout
опроса: сначала проверять именно эти kernel identities и terminal metadata.

Launch receipts7/6717B,manifest4177B
SHA771ea347fdfc3a21d1c29e07d1d7aae5564d26ee2dc3249bfbfab13bad2d48e1
в Attempts/native396-witness404-launch-evidence-01. Progress — snapshot
изменяемого файла, не sealed законченный Job. Actual Native/kernel witness,
closed403 reading, Store5 и полные научныеP7/P8 остаются pending.


Принято8.12.2026,21:56UTC: qualifier404 прошёл8/8,0failures/errors/skipped,
natural0/valid/allclosed/noforce33.1495176с,
FT134412405593282490→134412405924277293.
Proof1420B SHAa0c1233bcf30da64b59f201a3445820dda7e9ef5bac8c06e8313a513afe227c9.
Source Root555cda9b29abe4ebef92833d70823596bf955119,
Bin1c4787eeb545ffed0ca6d4c5f64cc117b66377ca.
Проверены реальные self sample860/FT134412405593282490 и foreign original
17860/FT134412325386635700, Python313.exe, query/synchronize access1052672.
Actual Native не наблюдался, kernel witness не создавался, SDK686 неизменен.
Квалифицированные entry11140B
SHA6830df97a062357975f335965cdc5498c8a1b789373d20c99cf13edfe12ee064,
module4297B SHAec2d58af003012ee6e8c149223bb6ee79d9321cdd12eb486e1cd34a51341adac.

Первый ValidateOnly остановился entry_bytes до создания wrapper/task:
registrar сравнивает entry_record непосредственно запускаемого launcher,
а main descriptor описывает observe-native396-404.py. Оба файла заранее
опубликованы и имеют разные SHA. Создан отдельный registration descriptor
с workspace/entry_record объявленного launcher; первоначальный source.json
main не изменялся. Перед реальной регистрацией подтверждены отсутствие
wrapper/task и выполнен успешный actual formatted-wrapper parser. Task
AX404-Qualify-Native396-Kernel-Witness-n15-01 зарегистрирован один раз.
Ни observer production, ни Native этим исправлением не повторялись.

Raw receipts12/14925B,manifest5189B
SHA9ddc82217a279c5543a33efe8d8d8a0ee9df8824f06e5bd9522ed4f48079ab5d;
сохранены также generated registration descriptor и реальный PS-wrapper.
Отдельный admitted protocol публикует настоящие qualification refs, разрешая
только read-only observer с теми же entry/module bytes. Реальный default
observer ещё требуется зарегистрировать один раз; witness остаётся pending.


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
