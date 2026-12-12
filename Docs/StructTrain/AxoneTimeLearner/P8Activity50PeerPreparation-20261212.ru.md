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
