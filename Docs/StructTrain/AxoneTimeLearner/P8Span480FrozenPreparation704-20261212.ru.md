# P8: принят пакет независимой оценки сохранённой модели480

На .15 завершён metadata-only704: Rootc2d45e5c9ada6b0711b5fbb5f08e7aac04114ea6,
Bin d4541ad4e4a8c0dc434f3c81b630774516ee7613. Worker
creation134415149733748465→exit134415149903512147,
Job95494905-5e9c-4d1a-92f4-c531bfe29ed5: natural0/valid/allclosed/noforce,
17.016751799965277 с. Native/Train/Cal/Test не выполнялись, claims и резервы
не создавались. Подготовка не является допуском научного запуска.

Проверены точные Git-пинованные descriptor/protocol и девять реально
исполнявшихся исходников reader645, его закрытый owner, полный принятый
TrainCal proof, seal619files/89963285B и неизменяемые четыре frozen inputs.
Порог сохраняется0.05032171885131835; никакого выбора по Test нет.

Для формата645 введён явный callback проверки исполнения в prepare;
отсутствующие legacy-поля не дописываются и не подразумеваются. Существующие
вызовы без callback сохраняют прежние строгие проверки. Reader owner645
берётся из точной принятой metadata-копии: оригинальный output не менялся.

Регрессия на настоящих принятых родителях50/100/200 воспроизвела исходные611
пакеты побитово:54714/55603/55784B. Отвергнуты семь искажений: models_executed,
native_cold_import_performed, threshold_selected_by_this_reader,
producer_root, quantity_settled, reader_proof hash, reader_owner hash.

Новый480 packet54097B/SHA
a34f679eca2f7d4c30d19916fb95b130f1aba775ec6e267089717623992387d5
содержит266окон/3фазы/2fresh imports. Точные исходные corpus/panel/evaluation
взяты из Git: прежний корпус480мс/20кГц, без новых паттернов и пересчёта
обучения. Пакет опубликован в Bin/Configs/SpikeSamples/StructTrain/
AxoneTimeLearner/P8/postcal-evaluation-preparation-v1/span480-phase704.jsonl.

Raw metadata сохранены в Root/Bin Attempts/p8-phase704; серверный snapshot
.15E Reviews/p8-phase704-accepted-metadata-01. Следующее: отдельный восьмигигабайтный
output ticket с глобальным учётом диска, публикация exact runtime admission,
проверка контракта исходного архива и фактических ресурсов, затем однократный
Native frozen Evaluation. После старта — exact binding, полный архив и
независимое чтение всех266окон. Рабочие старые процессы/источники не меняются.
ПолнаяP8/P7/цель остаются открытыми.

## Закрыт допуск места705

На .15 metadata-only705 завершился natural0/valid/allclosed/noforce за
11.943764100084081 с. Producer Root2ef7b9d60d932130f7e7cd758a91bcc905842857,
Bin4b6a26007f605e98692e8ce4536f32446c084ba4,
creation134415152422045790→exit134415152541154473,
Job07d9c04f-d38c-453d-ae35-ad9b0337bc89.

Создан ровно один8GiB output ticket в p8-frozen-evaluation705-capacity-v1
для p8-evaluation705-n15-span480-r01-seq-01. Учтены все прежние reserved+
committed861625232561B; требуется938934643889B свободного места с новым
резервом и64GiB headroom. Проверка прошла; прежние allocations/capabilities
не менялись, невыделенные квоты не трактуются как OS reservation.

Physical key b80e8011c93a9c3e8a2e3e0709b31c2d69cb1368eb1eb13540fd23749b9a369f
получен по тому же правилу идентичности post-Cal Evaluation, что и у прежних
оценок: исходные Train/Cal physical key, export fingerprints, точная запись
исходной evaluation и неизменная политика трёх фаз. Claim не потреблён.
Пять frozen input records и c1runtime проверены; Train/Cal/Native не исполнялись.

Admission10120B/SHA7ee91e818e706501cd93c92acf57884c8d486bf224ed4237939b885f6cf68250
публикуется точной копией в Bin/Configs/.../P8/actual-frozen-evaluation-v1/
p8eval_span480_r01_same_o7_uniform_managed_seq-705.json. Raw metadata и
исходный ticket сохранены в Root/Bin Attempts/p8-admission705 и серверном
Reviews/p8-admission705-accepted-metadata-01. После нового Git readback,
полной проверки исходного archive contract и фактических host/Job ресурсов
нужен отдельный однократный runner; scientific_dispatch_admitted=false
остаётся действительным до этой проверки. Новый480Test ещё не запускался.

## Runtime/parent qualification706 принята

На.15 actual706 Root32c831e8a754eeafa4c5face7c54fb46e98c07ec /
Bin98b26e3701210dbb3d9fc9df54d22bc7d6c6710f завершился natural0/valid/
allclosed/noforce14.221307200146839с. Worker2056,
creation134415156236414769→exit134415156378356657,
Jobe9c91410-1106-4af6-97ce-e8684fd78b55. Проверены exact Git admission705,
его исходный ticket, пять frozen inputs, c1runtime/SDK, полный исходный
480archive contract и запечатанный inventory/pointer. На host было
23616102400B доступной RAM и1666658570240B свободного E:.

Десять semantic faults отвергнуты (case/span/node/ID/windows/imports/
Train/Cal/retry/claim); пять resource boundary controls пройдены. Фактический
qualified owner подтверждён kernel PID/FT/Job и лимитами2GiB/16. Native,
claims и новые резервы не создавались. Raw Attempts/p8-qualification706.

Квалифицированное общее ядро p8_span480_evaluation.py включает однократный
исполнитель:8GiB/32/170400s owner,6GiB/16/159600s Native,6GiB primary,
64MiB logs,64GiB disk floor,12GiB start/2GiB run available RAM. Его точные
байты и вспомогательные модули должны совпасть при отдельном707. Все Job/
primary файлы научного случая размещаются на E:; C: хранит source/control.
Сначала проверяются ресурсы и исходный архив, затем создаётся постоянный
claim; после потребления automatic retry запрещён. На момент этой записи
production707 только подготовлен, научный Test ещё не начат.

## Исходный frozen480 Evaluation707 начат

707 зарегистрирован один раз после серверного parser/ValidateOnly и exact
finite source packet. Actual Rootb43baaef28baed536bd40d9fb7aa764a72a7832e /
Bin83b702d31... (полный SHA в source.json). Совпадение всех critical sources
с actual706 проверено самим исполнителем до постоянного claim/Native.

Primary .15E Cohorts/p8-frozen-evaluation705-aqua3060-01/
p8-evaluation705-n15-span480-r01-seq-01; owner14672,
creation134415157859463237/Jobdff96d09-19fd-4de3-bd23-c870b2fe34aa;
Native8272, creation134415158206841301/Jobaa758da9-d858-4ff5-8a82-2f0bffb7489a.
Оба подтверждены живыми по текущему PID/creation и растущему CPU.
Исходный705ticket использован; claimb80e8011... потреблён один раз.
Train/Cal не повторяются, порог0.05032171885131835 заморожен.

Сохранены17compact metadata files+inventory/attributes в Root/Bin
Attempts/p8-evaluation707-startup; серверный snapshot
.15E Reviews/p8-evaluation707-startup-01. Actual source descriptors/protocol,
оба Job request/identity/initial limits, original claim, inputs admission,
runtime и parent archive preflight сохранены без изменения. На момент
startup наблюдения loaded-runtime provenance и полный результат не
заявляются. Fresh kernel Job binding, отдельный closed archive publisher,
seal/quantity и полный независимый266-window reader ещё необходимы.
Наличие исполняющегося Native не считается научной приёмкой Test.

## Фактическая привязка708 принята

Metadata-only708 Root70c35bc1f4423bb88eb32aa2d60ca5bc8849d459 /
Bina4a5d7b6699a2caf2e076004bbf167942067e42a завершился natural0/valid/
allclosed/noforce8.662423299858347с. Worker
creation134415161201006343→exit134415161286767379,
Job6c8813cb-3e23-4cda-b2e8-b35df3dc827b. Научные процессы не запускались
и не останавливались; новых claims/reservations нет.

Оба original707 actors подтверждены живыми по текущим kernel PID/FT,
открытым named Jobs и фактическим лимитам8GiB/32 owner и6GiB/16 Native.
Все11actual source files сверены с Git и обеими retained source copies,
16immutable startup records сверены с независимым Git snapshot. Проверены
единственный original claim, staged/original inputs и исходные references.
Семь claim faults отвергнуты: physical key, producer, node, Train, Cal,
retry и data_inputs. Loaded-runtime provenance и научный результат не
заявляются до закрытия/полного capture и независимого чтения.

Binding25791B/SHA42b0dfc00d71c0db9e49fdd2ff5951f13bfa49aec74fcce6daaa6c36c910e897
опубликован точными bytes в Bin/Configs/.../P8/frozen480-execution-bindings-v1/
actual707.json. Raw Attempts/p8-binding708 сохранены в Root/Bin и
.15E Reviews/p8-binding708-accepted-metadata-01. Следующее: отдельный контракт
закрытого standalone707 архива, publisher с проверкой исходного закрытия,
seal/quantity того же705ticket и full266-window reader по frozen контексту.
Прежние frozen616/619 архивные контракты не переопределяются и не ослабляются.

## Контракт standalone707 и metadata qualification709

Добавлен p8_frozen480_archive.py: exact708 binding, original standalone
owner/claim/source/schema, frozen16startup records, отдельный publisher
context и весь inventory; scientific acceptance не выводится из публикации.
Проверка positive capture переиспользует неизменённую функцию capture
прежнего p8_frozen_evaluation_archive.py. Старые очередные616/619 сохраняют
собственную ownership schema и прежний dispatch. Новая ветвь sealer относится
только к kind axone_P8_frozen480_Evaluation_case, без изменений frozen SDK,
активного707 Own или его execution-context.

Actual709 на.15 Root48fba10fb883c0a3da6cabab3ebed6647ad4f81a /
Bin0f5234d686a95f008c185187a4bfe91b199bdd2f: natural0/valid/allclosed/noforce,
5.159751900006086с, creation134415165835530304→exit134415165886724827,
Jobf65d4660-1427-4942-9152-07f4da0199c2. Повторно проверены actual708
Git binding, все исходные startup/source/claim bytes и текущие named Jobs
14672/8272 с исходнымиFT. Двенадцать actual-metadata mutations отвергнуты;
все5dispatch test methods прошли, включая новый и прежние архивные маршруты.

Контракт9596B/SHA0a9a00052cd56f73af9596401109eab8b1434c1cb8e74817415b1c0f4739c245;
неизменённый capture module17028B/SHAad163f9bbc08613af23f280e7177199bac77662c5976b5bcbc2fb174144942c1.
Raw metadata и настоящий test stderr сохранены в Root/Bin Attempts/p8-archive709,
.15E Reviews/p8-archive709-qualified-metadata-01. Это qualification только
реальных metadata и dispatch: whole_closed_archive_qualified=false;
full terminal capture/publication/seal/quantity path ещё не исполнялся на
будущем закрытом707. Native, модели, claims и билеты не создавались.

Следующее: publisher после точного707 owner closure, полная immutable copy,
retained20runtime/origin-module audit, кандидат terminal и durable publication,
стандартный seal/verify/settlement исходного705ticket. Затем отдельный
frozen full266 reader. Никакая metadata квалификация не заменяет эти шаги.

## Publisher710 запущен и ждёт исходного закрытия

Actual source Root1b21035fa9f2c6049be556152152f9e6165830d8 /
Binb28619eb5... (полныйSHA в source.json);12файлов Own, оба finite packs
проверены, серверные parser/ValidateOnly приняты, регистрация однократная.
Worker4864/creation134415169759560564,
Job8e0f7b73-a139-4dfa-b3a0-e324d7024288,2GiB/16/187200с;
ожидание точного original707 owner closure ограничено172800с.

Preflight принял actual closed709/Git metadata, точные archive/capture bytes,
actual697 generic whole-copy qualification и неизменённый helper8580B/
ae8bd611e03883c65d14a14d56a8d609230ea7d4c5152b1511c48ad5238d6401,
binding708/source/claim и фактический собственный kernel PID/FT/Job/limits.
Открытый handle исходного owner удерживается во время ожидания; исчезновение
наблюдения или timeout не дают права на повтор модели. Процесс4864
подтверждён живым после preflight. full_closed_path_exercised=false.

После закрытия publisher сверит C707 owner с original E owned-job result,
скопирует весь неизменный primary в NativeChecks, сохранит20runtime assets,
проверит origin module bytes и запишет свой отдельный source/Job context.
Перед last-written durable marker проверяется candidate terminal; затем
стандартные seal/verify и settlement того же705ticket. Неполный capture
остаётся отрицательным техническим статусом, без численной приёмки.
Собственные metadata publisher не приравниваются к результату модели.

Восемь компактных startup records+inventory/attributes сохранены в Root/Bin
Attempts/p8-publisher710-startup и .15E Reviews/p8-publisher710-startup-01.
Они закрепляют actual publisher source descriptor/protocol и request/identity
для будущего независимого reader. Следующее: full266 reader с exact frozen
context, original store root строкой и scope.reader_owner_relative645;
он должен отдельно дождаться natural710 closure и publication/seal/quantity.
Test480 ещё выполняется; numerical acceptance и полнаяP8/P7/цель открыты.

## Full reader711 запущен, preflight принят

Actual Root9a12f60d16a9bbb9d06019dd4dccf42cdcdfa818 /
Bine046c7033... (полныйSHA в source.json);16Own sources и оба finite packs
проверены, серверные parser/ValidateOnly приняты, регистрация однократная.
Worker5652/creation134415174546095777,
Jobfcb74758-1e34-4848-856a-87a4f931e1ff,4GiB/16/219600с,
ожидание закрытия publisher ограничено190800с. Процесс5652 подтверждён живым.

Preflight сверил exact frozen646 inventory10009B/
3d55af344f264feb1d2f8d0eb3ec6543f7f443941c36f3b80ea29dc509ef91a6,
actual646 proof/owner и55qualified tests, загрузил25modules без fallback.
Current Evaluation module17547B/
6def36f9432dedd2fc4e7cdaedc2f6c7222df542322768300cbc7cc9e2328375
проверен Own Git declaration; это полная версия с explicit store relocation.
Actual710 source descriptor/protocol, все12исполнявшихся source files,
исходные request/identity/preflight закреплены по отдельному Git snapshot;
publisher4864/FT134415169759560564 подтверждён current kernel/named Job/limits.

После natural exact710closure reader независимо проверит original705
committed quantity/closure pointer, весь seal и terminal archive, исходные
corpus/panel/evaluation480 и packet266окон/2imports. Scope645
reader_owner_relative используется явно, без изменения исходного review.
Замороженные Cal tree/models/thresholds связываются с точным принятым645.
Original Store root передаётся строкой из actual707 primary, а не берётся
как источник доверия из перемещённого report. Полное read_case охватывает
каждое окно, dense scalar, native frame, typed store и cold repeats.

Два независимых исхода различаются: закрытый отрицательный/неполный capture
сохраняется без numeric acceptance; полный capture читается с сохранением
настоящих FP/FN/cold differences. Читатель не выполняет модель, не выбирает
порог, не создаёт claims/tickets и не повторяет Test. После чтения повторно
проверяются весь seal/status и25context source bytes. XML roundtrip не заявлен.

Восемь компактных startup records+inventory/attributes сохранены в Root/Bin
Attempts/p8-reader711-startup и .15E Reviews/p8-reader711-startup-01.
Output будущего чтения .15E Reviews/p8-full-frozen480-reader711-01.
Научный результат711 пока отсутствует: reader ждёт исходного707/710 закрытия.
ПолнаяP8/P7/цель открыты.
