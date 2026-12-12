# P8: подготовка исходной activity50-пары для MINIPC

## Научный scope не меняется

Два прежних случая691: p8s_span50_r01_same_o7_uniform_activity_plastic_seq
и p8s_span50_r01_same_o7_uniform_activity_frozen_seq, попытки
p8-activity691-n8-span50-r01-uniform-activity-{plastic,frozen}-01.
50мс/20кГц/M4/R01/matrix7/uniform/complete_sessions,120learning из128maximum,
activity feedback без учителя, обычный генератор и вся пачка каждому пути.
Сохраняются исходные конфиги, tickets, receiver, physical keys, Cal и Test.

Plastic physical47f6ac7eaaf7b31c8642b667b08440fd967c343df22319b64e99d97694a7ff58;
frozen52ae99d1571a13703ffea10db4e22e3296ef4a954dfcae81554fa4a925a37137.
Оба claim отсутствуют. Научные50activity пока НЕ начинались. Два уже
работающих25activity на.15 не повторяются и не переносятся.

## Central readback712 на .15 принят

Actual Root6d15f8bae3c07ddec06a823537ffb058c5c8b402 /
Binecbb9aa5f383043c5491c1d2d9b7bde484be7753, natural0/valid/allclosed/noforce
18.21589930006303с; creation134415178987541963→exit134415179169122082,
Job3c2577cb-823b-41b7-875a-51287d2aef95. Два исходных8GiB allocations691
прочитаны из настоящего central registry как reserved; ticket/ticket_record
совпали с исходными, claims не созданы. Canonical scientific pair images
совпали, receiver reference неизменён, шесть metadata faults отвергнуты.
Новых резервов, моделей или Native нет. Snapshot .15E Reviews/
p8-activity50-central712-closed-01, raw Root/Bin Attempts/p8-activity50-central712.

## Inspect713 в фактическом User-сеансе .8 принят

Actual Root3865d3285e53eb7351814c16d903d302ec5ae97b /
Bin84e7a7bc8b736ffc09da5651b3dd9b631c48a6a4, natural0/valid/allclosed/noforce
9.487815200001933с; creation134415181676317653→exit134415181770898976,
Job6acfe079-0eeb-440b-b235-4a30a94b0568. Источники доставлены отдельным Own
через SSH jump .15, parser/ValidateOnly и finite Git packets приняты.

Y:\Nmsdk-AxoneTimeLearner-Data доступен из нужного User-сеанса: marker417B
совпал, отдельный195B metadata write/read probe прошёл. Проверены exact
Git/central712 receipts, оба mapped original tickets, receiver1074213B/
577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726,
оба неиспользованных physical claims и неизменённые runtime configurations.
Центральный SQLite не открывался по фиктивному локальному C:-пути на .8.

Частный runtime580/independent581 и compiled fixture alias579 проверены
повторно без компиляции и Native; fingerprintc1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c
совпал. Доступно26557419520B RAM; свободно483596431360B на D: при
консервативном требовании133143986176B (64GiB floor+48GiB old8lanes+12GiB pair).
Старый589 owner/Native штатно закрыты; прочие семь scientific Native ранее
подтверждены живыми и не изменяются. Намеченный отдельный primary root:
D:\Nmsdk-AxoneTimeLearner-Activity691, пока не создан.

Восемь компактных metadata files+inventory/attributes сохранены в Root/Bin
Attempts/p8-activity50-inspection713; исходный .8 snapshot C/control/
p8-activity50-inspection713-closed-01. Точная копия консолидирована на .15E
Reviews/p8-activity50-inspection713-closed-01, все восемь файлов сверены
по размеру/SHA-256. Тяжёлые данные не переносились через локальную машину.

## Что ещё необходимо перед Native

Существующий activity executor689/698/699 привязан к server15 paths и
прямому central DiskCapacity. Его нельзя запустить на .8 как есть или
подменить там центральный реестр локальным. Нужен отдельный явный peer I/O
адаптер: неизменяемые научные bytes и validate_case сохраняются, central
references отображаются через Y:, runtime/receiver copies и primary локальны,
единственный permanent claim создаётся на central share после реальных
preclaim/resource/owner checks. Нужны bounded producer, отдельная проверка
этого адаптера до claim/Native, полный peer archive publisher и independent
reading с сохранением origin paths. Замена ticket, повтор обучения и
переименование physical case недопустимы. scientific_dispatch_admitted=false
остаётся действительным; это подготовка, а не завершённое обучение.

Полная activity20 сейчас2running/18notstarted. ПолнаяP8/P7/цель открыты.

## Fresh central capacity714 и peer adapter

Прямой локальный DiskCapacity на .8 не подменяет central registry .15.
Добавлен bounded file RPC: каждая qualification/dispatch-заявка получает
новый nonce и точный SHA request; ответ связывает service Root, original
case/ticket/configuration и фактическую reserved allocation. Timeout не
вызывает resend, replacement ticket или повтор модели. Шлюз только читает
два original691 allocations и проверяет отсутствие permanent claim.

Actual714 Rootb7c6afcb902ddd3a8e878ca30bb2ffebe42fd4bb работает на.15:
worker10348/creation134415187402969097,
Job03a3660c-5b46-4b6a-b51f-40909e2d56d5,1GiB/16/90000с,
максимум86400с ожидания/32requests. Preflight прошёл два настоящих central
positive checks и шесть искажений; ready2399B/SHA
bd0a4eed5599d953ce31fac6c1e37829f002883d0aa539832fedece24a003314.
Live PID/FT проверен отдельно. Source/role/Job/startup snapshot сохранён в
Attempts/p8-capacity714-startup и .15E Reviews/p8-capacity714-startup-01.

Новый p8_activity_peer_execution.py не меняет прежний server15 executor.
Научный validate_case переиспользуется без изменения. Полный original691
admission, включая receiver и ticket, повторно сверяется с Git; canonical
central references отображаются в Y:, scientific configuration bytes не
переписываются. Native использует местные receiver/config/runtime copies.
Fresh capacity RPC, actual owner/Job, SDK/runtime, input hashes и ресурсный
guard проверяются до единственного central permanent claim.

## Исходный startup отказ715 сохранён

715 (Root9c97246a5d188eb95453903ab4deca63275077de) завершился task return1
до PeerControl/bootstrap/OwnedWorker: guard импортировался до добавления SDK
в sys.path, ModuleNotFoundError: Scripts. C output и D scratch отсутствовали;
models/Native/claims/reserves не создавались. Owner receipt не фабрикуется:
его нет, поскольку OwnedWorker ещё не был создан. Сохранены настоящий
stderr429B, task-terminal, launcher/entry/source metadata в Root/Bin
Attempts/p8-peer715-import-failure и .15E Reviews/p8-peer715-import-failure-01.
Старый scope не редактировался и не перерегистрировался.

## Реальная preclaim qualification716 на .8 принята

Guard import перенесён после SDK namespace initialization в отдельный716.
Actual Root46d3de45bc3762d6be193f209f05b4b04ea69baf /
Bin1b3038ba36f55fb908cfb06d61b67670fe21747c, natural0/valid/allclosed/noforce
42.73467289999826с; creation134415194722269929→exit134415195149381983,
Jobc48f9b0c-5457-4c1d-b6cb-7d08878921cc. Оба реальных50activity случая
дошли до границы permanent claim с actual User owner/Job, неизменными
runtime/receiver/config bytes и supported gate. Оба получили свежие
reserved replies714; две настоящие bad-ticket RPC отклонены сервером.
После каждого случая original claim отсутствовал; Native не исполнялся.

Exact peer executor9976B/SHAdc5ebaf598e30b2cc9a77c180cb66904ddb6ff48c21e8d8426c3c46366528a15,
RPC3464B/SHA40b6dcc0c421226ce6704c2f96601e46c3be2785ea46ba72f7aa5b6e4a52d7a3,
неизменённый original executor11102B/SHA21d07ff10c55585b0e40ee10ba9472803d35d36e2b19bdfcf93af3ef6a8c19ab.
Qualification owner1GiB/16/600с не заменяет будущий production8GiB/32/118800с;
actual Native gate execution ещё не квалифицирован этим metadata опытом.

18compact metadata files716+inventory/attributes сохранены в Root/Bin
Attempts/p8-peer716-qualified; исходный .8 C/control/p8-peer716-qualified-metadata-01
скопирован на .15E Reviews/p8-peer716-qualified-metadata-01 с проверкой всех
18hashes. Две положительные и две отрицательные wire request/response пары
сохранены отдельно: Attempts/p8-capacity714-q716-transcripts, .15E Reviews/
p8-capacity714-q716-transcripts-01. Scientific receiver copies остаются на .8D,
тяжёлые данные в Git не добавлены.

Следующее: отдельный явно MINIPC peer archive profile (нынешний activity
archive contract поддерживает только AQUA3060), его metadata/dispatch
qualification и bounded production wrapper для этой пары. До этого
scientific_dispatch_admitted=false; новые50Native не запускаются.
Полная activity20 остаётся2running/18notstarted; полнаяP8/P7/цель открыты.

## Обновление717: MINIPC activity archive metadata qualification принята

Actual717 Root f4c4d7facfc1ff4469e4568990a029f34b943464 / Bin ef6e5c943d99afa96fdbef1cb5795a0902f6e978 завершён code0/all_processes_closed/no descendants terminated. Два реальных RPC exchange716 прочитаны;10wire faults и6profile faults отвергнуты,8sealer dispatch tests пройдены. Статус существующего закрытого AQUA diagnostic archive695 побитово по JSON-значениям сохранён; numeric eligibility остаётся false. Native/models/claims/new reservations не создавались. Raw13 файлов плюс inventory/attributes сохранены в Attempts/p8-peer717-qualified Root/Bin, первичный snapshot — .15E Reviews/p8-peer717-qualified-01. Это НЕ квалификация полного закрытого научного MINIPC archive: terminal capture/publication/quantity/full reader остаются обязательными. Следующее: production wrappers original activity50 pair, fresh dispatch-role RPC before first claim; сохранить три RPC-документа в конечном архиве. Activity20 по-прежнему2running/18notstarted; fullP8/P7/цель открыты.

Обновление718/720–721: production718 зарегистрирован один раз, actual worker9992/FT134415209612207830/Job747f20f2-91e5-40d5-959b-7df0940fbc82 завершился до claim/Native из-за отсутствующих qualification Git blobs в finite Bin packet. Отказ сохранён целиком как technical metadata в Attempts/p8-peer718-preclaim-failure Root/Bin и .15E Reviews/p8-peer718-preclaim-failure-01.719 не зарегистрирован. Подготовлены новые720/721 source/policies с отдельными production directories и теми же original691 case/attempt/tickets/physics. Новый явный export recipe включает8 read dependencies на случай (два закрытых proof/owner, queue, admission, source, actual config); одних policy blobs недостаточно. Пакеты ещё требуют transport/AST/ValidateOnly; новых научных результатов нет. FullP8/P7/цель открыты.
Обновление720/722–723:720 actual worker9860/FT134415211632664723/Job40cd40ef-4858-4521-835b-2b05feea4052 завершился до claim/Native: отсутствовал dynamic runtime helper prepare-minipc-runtime580.py. Whole owner/result retained в Attempts/p8-peer720-preclaim-failure Root/Bin и .15E Reviews/p8-peer720-preclaim-failure-01.721 не зарегистрирован. Выполнена сверка полного source manifest успешного716; новый exporter722723 наследует все10 non-base helper paths716 и добавляет producer+2archive modules, всего17sources сentry/base. Новые722/723 policies/entries сохраняют original691 attempts/tickets/physics, отдельные fresh directories. До проверки новых конечных пакетов Native не допущен; обе50claims остаются неиспользованными по выполненным обёрткам. Научные процессы прежних серий не изменялись. FullP8/P7/цель открыты.
Обновление722/723: original50uniform activity plastic/frozen реально запущены на MINIPC после полного17-source/9-Bin-file export, server AST и ValidateOnly. SourceRoot735510fe42ca194b74aed4d6b44a0700dd375cb2 / Bin9e6f52fece1dd09a38c1921f237cf306fb458d49. Plastic owner12180/FT134415213632838371/Job2ecf2749-819c-40a8-a07c-949095f94e34, Native2200/FT134415213903613128/Jobfdde52a4-a2ee-49ad-abb3-3ff36fbbcef6; frozen owner13648/FT134415214110059901/Job101e6512-c8f2-49d6-b736-0289a4f4dc57, Native11068/FT134415214394098525/Jobf00841b8-ece1-4509-89f7-6b79ddee477b. Обе исходные691claims употреблены ровно один раз после fresh714 dispatch-role RPC; билеты/configs/physics не заменены. Primary .8 D:\Nmsdk-AxoneTimeLearner-Activity691\production722|production723\<original-attempt>. Owner8GiB32/118800s, Native6GiB16/108000s, primary6GiB/log64MiB/minfree64GiB/startRAM12GiB/runRAM2GiB. Actual startup snapshot77files/429783B сохранён Root/Bin Attempts/p8-activity722723-startup, полная metadata-copy .15E Reviews/p8-activity722723-startup-01 проверена SHA. PS5 Measure-Object/hashtable ошибка только финализации inventory устранена без повторного capture/Native; исходные copied files сохранены. Снимок доказывает startup identities/source/config/limits, но не закрытие, loaded-runtime capture или научный результат. Activity20 теперь4running/16notstarted. Следующее: actual kernel binding, peer closed publication/retained-runtime/seal/тот же691quantity/full independent reader.

В исходниках будущего consumer после717 найдены и исправлены (ПОКА НЕ КВАЛИФИЦИРОВАНЫ) два interface mismatch: base.immutable_scope возвращает пару(first,spec), а MINIPC wrapper722/723 сохраняет Native_executed/first_claim_consumed вместо избыточного AQUA actual_dispatch_performed. Новый explicit peer_wrapper path проверяет действительные Native/claim outcomes после actual closed Jobs, defaultAQUA contract остаётся прежним. LiveOwn722/723 и их eventual receipts не меняются;717 не объявлять квалификацией изменённых consumer sources. До использования обязательна новая actual-data qualification и регрессия старогоAQUA archive. FullP8/P7/цель открыты.
Обновление724/725: actual724 MINIPC natural0/valid/allclosed/noforce6.3506s, FT134415218561113935→134415218624331760/Job548f2e07-0d31-47a8-99f9-ac2990f376dc. Все4actual actors kernel-live, все17executed sources каждого case прочитаны из исходных735finiteGitpacks; configs совпали сGit. Public peer.immutable_scope на точных metadata/input копиях прошёл и вернул actual(first,spec);4actual-scope faults rejected. Binding36637B SHA51d85def85b3f26fccf1b4f5e05bfbd1b7e7312dd3e73434e7be89d038008d4b опубликована raw в Bin/Configs/P8/activity-execution-bindings-v1/actual722723.json.18metadata files retained .15E Reviews/p8-peer724-qualified-metadata-01 и Attempts/p8-peer724-qualified.

Actual725 AQUA natural0/valid/allclosed/noforce6.7239s FT134415219478122206→134415219544520650/Jobe76240b2-70fc-4996-aeb7-fc2b6cb49650: changed consumer sources base13782B/ee7130f7..., peer4753B/590d9fe6... прошли2actual716wire exchanges/10wire faults/6profile faults/8dispatch tests и actual695closed-AQUA status regression без изменения.13metadata files retained .15E Reviews/p8-peer725-qualified-01 и Attempts/p8-peer725-qualified. Полный closed-MINIPC terminal/capture/publication/quantity/numeric reading ещё НЕ квалифицирован на фактическом завершённом научном архиве; все эти шаги остаются впереди после закрытия722/723. Новых моделей/claims/reserves724/725 не создавали. Далее peer whole transfer/central seal+original691settlement/fullreader. Activity20=4running/16notstarted; fullP8/P7/цель открыты.
Обновление726: peer closed transfer запущен наMINIPC, actual worker11512/FT134415222553871778/Job9f64e863-972e-4df0-bc46-6b8f8ec60484. SourceRoot788d8b6c19b294cbf8e345790a2961b9a96ed486/Bin48bcab3d042703288c1dcd891b98b6e72a195e1f;9sources/AST/finiteGit/ValidateOnly passed. Preflight подтвердил exact closed724/725+sameconsumer sources, pinned36637B binding, исходныеownerJobs, marker/headroom и неизменённый qualified8580B whole-copy helper. Worker2GiB16/133200s, wait129600s удерживает originalowner handle; новых Native/models/claims/reserves не создаёт. Послеactualclosure — wholecopy в .8D ClosedPublication726,20retained assets, originalsource неизменён, terminal review, wholecopy→.15E NativeChecks/<originalattempt>, controller+closedpublisher receipts в .15E Controls/p8-activity50-peer726-01. Central seal/original691quantity/fullreader остаются отдельными обязательными шагами.9startupmetadatafiles retained Attempts/p8-transfer726-startup Root/Bin и .15E Reviews/p8-transfer726-startup-01. Закрытого переноса и научного результата пока нет. Исходные722/723 живы с теми жеFT/CPU growth; Activity20=4running/16notstarted. FullP8/P7/цель открыты.
Обновление727: central publisher реально работает наAQUA3060, PID6008/FT134415225723611201/Jobf40bf372-a6f2-4307-8f6f-f4b5a4d43021. SourceRoot463f84b9905b16faa027a7718a3d63adc1fd84d7/Bin1b8f1e0a868fb26f1e14ad60d388895b0876ec0d;10sources/AST/finiteGit/ValidateOnly passed. Preflight принял closed724/725+exactconsumer, binding, все9original726sources из pinned finite originalRootpack, обе исходные reserved691allocations.2GiB16/144000s, wait136800s. Ждёт actual peer publisher closure/controller; далее closed_actor+originalstartup+wholeinventory+allsource+centralfirstclaim+independentterminal/capture, seal/verify и SAME691 quantity.9startupmetadatafiles retained Attempts/p8-publisher727-startup Root/Bin, .15E Reviews/p8-publisher727-startup-01. Remote live state самим727preflight не аттестуется; scientific/archive completion пока нет. Отдельный728fullreader написан на exact64625module context, с проверкой actual727source/identity и originalDstore relocation; пока ещё не прошёл server stage/run. FullP8/P7/цель открыты.
Обновление728: actual full peer TrainCal reader работает наAQUA3060, PID532/FT134415228301266755/Job0ffcf0a7-fd43-46b6-a873-5845a8b0f7e0. SourceRootbd190ddb06c366aecf766d5e376a5706d91ad175/Bin0b7606116fc81ddd928353822bec2265bd2b3cd0;14sources/AST/finiteGit/ValidateOnly passed. Preflight загрузил25exact646modules/actualclosed64655test qualification, проверил все10original727sources по original463finiteGitpack, exactpublisher startup/policy/source и currentkernelJob.4GiB16/172800s, wait147600s. После2actual727publications выполняет independent seal/pointer/status и fullactual Train/Cal/nativeframes/dense/physics/store reading для обоихoriginal50cases; original .8D CalStore path передаётся строкой relocation helper, inputs не меняются. Output .15E Reviews/p8-activity728-full-reading-01.9startupmetadatafiles retained Attempts/p8-reader728-startup Root/Bin и .15E Reviews/p8-reader728-startup-01. Численный результат ещё отсутствует. Цепочка722/723→726→727→728 теперь работает и ждёт исходные научные closure; wholepeerclosed/archive/quantity/fullnumeric путь всё ещё не завершён на actualданных. Native/claims/reserves читатель не создаёт; P8/P7/цель открыты.
Обновление729 и closed teacher50: readonly729 natural0/valid/allclosed/noforce14.3809s, owner11500/FT134415236227553399→134415236370628819/Job25a50e6a-0a59-4f3e-8471-87561d70463e. SourceRoot983a1d73498ca37bf68199b98446ba6c58149f40/Bin0e868de3b9f525fc55b23df9f9eb67d78183b5b6. Все20original691configs/admissions/tickets/receivers и10science pairs подтверждены; ровно4claims употреблены,16original reserved/unconsumed сохраняются:6AQUA/10MINIPC.3scientific fault controls rejected. Manifest100274B SHAa010962eb7ac158366d9fe90608c6b6a84d88b96c2479e4951b3a3862daa29c0 опубликован raw в Bin/Configs/P8/activity-remaining-roster-v1/remaining729.json;12metadata files retained .15E Reviews/p8-remaining729-closed-01 и Attempts/p8-remaining729-closed. Новых моделей/билетов/claims нет, dispatch authority остаётсяfalse.

Из десяти учительских600/601 два50мс hetero plastic/frozen уже закрыты natural0/valid/allclosed/noforce с46actual loaded modules.605 перенёс обаархива,630 independently sealed/settled SAME596tickets и прочитал каждый Train/Cal:1Train/450015scalars, InvalidObservation/0valid observations/0learning presentations/0delay edits;51Cal/22950765scalars, Confirmed, threshold0.0410327157830747у.е. у обоих. Это НЕ успешное обучение синхронизации. Whole reader630 ещё live5496/FT134414859104468661, ожидает8other cases; wholecohort completion не утверждается.48compact metadata files/284350B retained .15E Reviews/p8-teacher50-closed630-metadata-01 и Attempts/p8-teacher50-closed630. Подробности P8Teacher50Closed630-20261212.ru.md. ПричинаInvalidObservation ещё требует разбора существующих Native observations/journals; Train/Cal не повторять. Test/cold imports остаются.17scientificNative текущие:10.15/7.8, все сохранили свои наблюдаемыеидентичности; .14 новых работ не получает. ПолнаяP8/P7/цель открыты.
Обновление730/731:730 завершился до чтения научных артефактов из-за ModuleNotFoundError durable_arbor_store_reading в immutable simulatorSDK; originalfailure naturalcode1/allclosed/noforce retained Attempts/p8-diagnosis730-import-failure и .15E Reviews/p8-diagnosis730-import-failure-01.731 явно загрузил qualified60719module closure (actual closed proof/owner и все19hashes проверены до/после), sourceRoot7f4d64daf1c9ca5537d9acd3d7c3ff57cf3f3dd7/Binbc99d4bc8ed5b4dae0d2f5a23d6642b96f583df0. Actualowner13348/FT134415243367407881→134415243515968661/Job5cd080ea-bf37-4782-a7f6-f1afdbe35f73 natural0/valid/allclosed/noforce14.8867s.

По обоимexistingsealedteacher50cases independently read firstTrain450015scalars, повторены seal/pointer/status, archives unchanged. Отказ CapturingReferences/input0: capture_complete=true/packet_preserved=false, probe reason axone_probe_terminal_packet_loss_extra_or_censored, local reason axone_local_complete_physical_packet_required. Источник ровно4events [21,855,938,1021]ticks; каждыйиз4terminalchannels имеет5uncensored events. Source/terminalevents уplastic/frozen совпадают. Native serializedprefix1 channel объясняется остановкой проверки на первомfailedterminal; все4канала доступны вdense. Обучение ещё не началось, механизмдобавочногоимпульса пока НЕ локализован. Никаких моделей/TrainCal/replays/claims/tickets731не создавал.15metadatafiles retained Attempts/p8-observation731-closed и .15E Reviews/p8-observation731-closed-metadata-01; diagnoses14037B/055b0f52... и14034B/caf39d25... — .15E Reviews/p8-teacher50-observation731-01. Подробности P8Teacher50Closed630-20261212.ru.md. Следующее: научный выпуск/рисунок вOneDrive и анализ сохранения пачки регенеративными участками, без изменения живыхSDK/первичныхданных и безавтоматического повторногоTrain. Остальныерасчёты продолжаются; P8/P7/цель открыты.
Обновление732/733: научная записка732 создана на.15 изaccepted731/630 без новых вычислений модели. Actualowner9272/FT134415252485062913→134415252592967605/Jobd19bb243-3384-4c7d-9c8e-8afc0202d4fc natural0/valid/allclosed/noforce10.8746s. SourceRoot753dbdfed8e72c7f7bc7df51115ee6004f33e246/Binf5e372f694c42436cb00279f749a330a7fd95be0. РисунокPNG/SVG/PDF содержит все source/terminalevents окна, видимый диапазон0–80мс охватывает ихцеликом; двеCSVтаблицы и Sources сохранены. После вычитания толькоdeclared initial private delays все4terminal event trains совпадают; локализациядобавочногоимпульса этим не установлена. Originaldiagnoses unchanged. Manifest2817B SHAcce5fbcabab26ea3a9f06054aa96c1b5a6b4b79919185331e81b8d50ab11b2b6;16members/326490B плюсmanifest перенесены в E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-span50-teacher-observation, всеbytes/SHA/полнаяnamespace проверены, PNG визуально принят без обрезанныхподписей. Технические16metadatafiles retained Attempts/p8-report732-closed и .15E Reviews/p8-report732-closed-metadata-01; научныеартефакты не внесенывGit.

Подготовлен P8ConductionRetentionFollowup-20261212.ru.md и Bin/Configs/P8/conduction-diagnostics-v1/protocol733-preparation.json: D0existingdata; D1passiveinstrumented firstreferencewindow сbit-equal450015baseline доинтерпретации; D2нулеваяteacher amplitude; D3freshsource+same tree безreceiver/helpers сявнымgraphdelta; D4firstcount-changing sectionalone/inchain. Никаких ordinalgates/отбрасыванияevents. Требуются отдельные exact runtime/config/source/resources/diagnosticclaim/lineage; preparation неразрешаетNative. Нужен выводпараметровисходногообраза, выборNAxoneChain/ChainAndDelay и проверкаall5commonspans после локализации. ДействующиеSDK/опыты неизменны; fullP8/P7/цель открыты.