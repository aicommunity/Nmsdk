# Реализация конечного контрастаD4 и диагностическая сборка755

## Исходник диагностического теста

Реализован отдельный TU Test_PulseLib_AxoneP8LeafReplay.cpp, ID
AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf. Он загружает точные
данные753, проверяет каждый binary64вход и все файлы по размерам/SHA.
Заново строит исходный ещё не вычислявшийся граф и сверяет fingerprints
с сохранённымD1. Только затем копирует Leaf1 существующим API
CloneDetachedAxoneSection и проверяет полный профиль до/после отделения.

Все исходные объекты нового тестового владельца удаляются из вычисляемой
сети; остаётся только отделённая копия ветви. Действующие модели/процессы
не затрагиваются. Это диагностическое воспроизведение полной записанной
границы; обычный генератор остаётся источником исходных данных/основного
исследования. Новые синапсы или маршрутизация импульсов не добавляются.

A:30001значение входа после общего участка. Полностью записываются все15
скаляров строки: tick/time иinput/output/потенциалы3сегментов и2задержек.
Сравниваются все450015скаляров сD1, побитово, без допуска и сдвига.
При несовпадении весьAсохраняется, Bне запускается, научная интерпретация
пары=false. Полное исполнение протокола с таким исходом не считается
успешной эквивалентностью. При совпадении — явный Reset иBна полном
записанном потоке генератора, при прежних параметрах и20кГц.

Тест включён в CMake source list и исключён из обычного CTest, поскольку
ему необходимы отдельные входы/допуск. Исходный D1 TU и библиотеки не
изменялись. Тело нового теста до scientific admission не запускается.

## Обоснование и предел сборки

Сборка755 добавляет один TU к тем же96аудированным объектам663, сохраняя
все прежниеDLL и ABI. Повторно используется точная процедура734 с
явными in-memory bindings нового output/source/test ID. Исходные734файлы
не редактируются, а их тождество проверяется. Используется актуальный
owned_compiler_completion с уже разрешённым единственным conduction TU.
Все guards исходных648sources/потреблённыхheaders/96OBJ/assets остаются.

Это ручное расширение проверенного артефакта, а не утверждение о новой
полной CMake-сборке. Изменение CMake обеспечивает включение TU в будущем
чистом checkout, но новая полная configure/build ещё не проверена.
ВосстановлениеSDK749 и изменение ABI747 для этого контраста не нужны.

Исполнитель.15: перед подготовкой свободно23059922944B RAM,
C246579728384B/E1664324943872B. Собственный Job6GiB/16processes/7200s,
выход до4GiB; компилятор/флаги/DLL прежние. Регистрация единственная,
без test bodies/модельных claims. До исполненияD4 дополнительно нужны
закрытый build/artifact/source audit, decoder/runtime admission и новый
конечный научный допуск, затем полный reader/архив/учёт результатов.

Статус этой записи: исходник/протокол подготовлены; компиляция и новый
runtime ещё не приняты. Исходные17опытов и queuedTest200 не меняются.

## Закрытая сборка755

Actual755 sourceRootd9fef1707e19f8fab3fb82259882d7b508fdad51,
Bind43593ef6d07e0f8b6eeec854b92078ef912e002. Stage/AST/ValidateOnly и
единственная регистрация AX755-CompileDetachedLeaf пройдены. Worker12460,
creation134415404082704961 → exit134415405371145177,
JobLocal\AxoneWorker-29374b59-af97-45d4-858a-1f46b1dd6e58,
code0/valid/allclosed за128.913463с; enclosing worker не завершал потомков.

Компиляция одного conduction.obj и линковка успешны; перечислен только
новый ожидаемый ID, без тела теста. OBJ6812194B SHA256
9361db6d5dcd2d104fac1a04a71ba8f673a5b88c6b292eb7ba62da0459d55c97;
EXE34641408B SHA256
e308a13a8b88c3c116149dbefc59a53b81ca68d8a677a8fbbb4502c8562d666f.
Сохранены648sources, полныеcompiler headers,96старыхOBJ и runtime assets;
исходники/SDK/DLL не изменены. Это ещё не научный результатD4.

После завершённой компиляции/линковки собственный idle vctip13780,
creation134415404797317772, был закрыт квалифицированным helper с кодом9002:
тот же retained process handle, childless, в том же Job, после повторной
проверки артефактов. Compiler/scientific process и основной worker не
завершались; чужие процессы не затрагивались. Этот факт учтён отдельно;
естественное завершение всех auxiliary не заявляется. Console закрылся
сам. Полные lifecycle/identity/exit-times сохранены.

29technical files+inventory+attributes — .15E Reviews/p8-closed755-metadata-01
и Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed755 обоихGit.

Подготовлен независимый756audit: exact actual755/source/compile/link
records черезGit, реконструкция аргументов компилятора, все648sources,
все97OBJ, полный независимыйheader origin audit, неизменность DLL,
закрытие Job и отдельно учтённый idle auxiliary. Runtime manifest имеет
scientific_runtime_admitted=false; ни научноеD4, ни pure decoder этим
аудитом не запускаются. Actual756 ещё требует исполнения.

## Независимый756 принят

SourceRoot3bb1fda9964071dd58452a33a6e39b26c04b267a,
Binab6aa1c2c6ef9350ae93044bb5e36bfb8cf2e5c2. Worker creation
134415409118057411 → exit134415409705997772, Job
Local\AxoneWorker-48b9aabe-e63a-4b6b-ae26-bf1d93921945,
natural0/valid/allclosed/noforce58.862903с. Все648sources/1410headers/97OBJ
и аргументы компилятора/линковки проверены независимо, отдельный idle
vctip exit учтён по exact retained handle/Job/identity. Научные процессы
и основные compiler/worker не завершались. Новых моделей/компиляции нет.

Runtime f987c21d15b2e6f3060cabcf5779b6fb5acd4f753b13ca0d7c7e3e89ec59afed,
manifest17883B SHA03021079ea6ef775f4a75d8d30a73b640a662129f806e5ccf18e93ed4558ec89;
protected-inputs661446B/d8590bce4047bc19ee96c7f880a8fa1a778046b094f3be3d1186fde37e623932.
15raw files+inventory+attributes — Attempts/p8-admission756 обоихGit,
первичное чтение .15E Reviews/p8-detached-leaf756-runtime-admission-01.

Следующий757: копия тех же20assets в отдельный runtime с квалифицированным
исполняющимSDKfd и compiled fixture686, без rebuild/DLL/INI изменений.
Единственный pure-decoder ID не вычисляет модель, smoke guard180s при
декларированном Native3600s. Scientific dispatch=false. После фактического
закрытия — независимый758runtime readback, затем отдельныйD4admission.
Это ещё не вычислениеA/B и не доказательство их численной эквивалентности.

## Runtime757 и закрытый pure decoder

Actual757 sourceRootfa649ba9541ca4e2dd74821c7b3c71372853a873,
Bince0839c6af84d9c5318ad6841f26127382a5f294. Worker2564,
creation134415413162690020 → exit134415414333217586,
JobLocal\AxoneWorker-b58ffe8b-f47d-4c5c-9807-47b1a97e58b8,
natural0/valid/allclosed/noforce117.159688с. Те же20assets скопированы
побитово; executingSDKfd и compiledFixture686 сохраняются отдельными
фактическими SDK, INI/DLL не заменялись и не пересобирались.

Pure decoder16224, creation134415413766103335 → exit134415413782480148,
JobLocal\TimeLearner-db7b620f-d7a7-4873-8eee-7a51eea379a6,
natural0/allclosed/noforce30.135967с, assertion passed1/1, capture completed,
45observed modules, guard stop=null. Это только decoder, модели/claims0.

Новый runtime f8c4f4fe6e8282d3f559d265365db768829338afce4506e9a3362ccba7fde1ca;
manifest21098B SHA256
b60ba7f34d9e808de8402f335af98d8972eecb3169b73d4a1c42ca230f1d3d62.
23raw files+inventory+attributes — Attempts/p8-closed757 обоихGit,
полный результат .15E Reviews/p8-detached-leaf757-runtime-candidate-01.

Подготовленный758 проверяет actual757 closure/Job/kernel limits/JUnit,
все20assets,45actual mapped modules, executingSDK/compiledFixture и все
protected source/header/object inputs756. До его приёмки и отдельного
case/resource admission научноеD4 не допущено. НикакихA/Bещё не считалось.

## Runtime758 независимо принят; подготовлен конечный допуск759

SourceRooteefc7add35cbc7edd3f0b40509a488f24dee2278,
Bindf990c9cfd106be51d543fa1793585597636b91a2. Actual758 natural0/valid/
allclosed/noforce38.274206с, creation134415419030772738 →
exit134415419413067653, JobLocal\AxoneWorker-9bebfca3-3c72-4c3d-89c9-695cbe87f52e.
Приняты actual757/JUnit/kernel budgets,20assets,45loaded module files,
2798protected inputs, обаSDK и честное разделение compiled/executing roots.
Моделей/Native/compiler/claims0. Fingerprint иmanifestb60ba7... прежние.
12technical files+inventory+attributes — Attempts/p8-admission758 обоихGit.

759подготавливает ровно один новый диагностический протокол: максимум2окна,
минимум1при отрицательнойAэквивалентности. Проверяет принятый758 и все
753inputs черезGit, фиксирует8ролей входных файлов, полныйphysical definition
и егоSHA; только после всех проверок резервирует1GiB в прежнем центральном
реестре. Service IDs сразу lowercase. Claims не потребляются; после этого
конфиги требуется опубликовать вBin/Configs и проверить перед отдельным760.
НаучныйD4ещё не запускался, initial/baseline equivalence не заявлена.

## Конечный допуск759 создан

Actual759 sourceRoot83ca1f925adb16eeeb50975d5b1944bd0e7bfd80,
Binf68e41f6418e2aa577baf9a653284fe07046a568, creation134415427919166010 →
exit134415428113542090, JobLocal\AxoneWorker-b45ccab7-91db-472d-9f74-bc213a0e47fb,
natural0/valid/allclosed/noforce19.488005с. Проверены758runtime и все
753inputs; созданы8input roles и один1GiB ticket. Claim пока отсутствует.

Physical SHA6da9765da02ae81b2507424e951c953fbaa549d0830825074c260586c532406f;
config7595B/4d5953a94b586e24d2c02609751e1c141304b96f55710f184c36fa151bb6a2d9;
control791B/0acf9cabe2471b0ba07afa31f77c169bad141b31e07be8a6afff7b9d8430c0b3.
Ticket781B/c77cb6e2fa5968fc4144bcc76f52cca04e791038e1450413758e06d92d0f1bbb.
Exact config/control публикуются вBin/Configs/P8/conduction-diagnostics-v1.
15technical files+inventory+attributes — Attempts/p8-admission759 обоихGit.

760 — отдельный однократный runner: полныйGit readback/физическая identity/
тот же ticket/ресурсный preflight перед первымclaim. Новый claimnamespace
P8DetachedLeafDiagnostics; исходные600/601/741не используются повторно.
RuntimeC1без изменения DLL/INI, Native2GiB16/3600s, outer4GiB32/5400s,
primary<=512MiB. Подтверждение gate не заменяет независимое чтениеA450015
скаляров, явный статусB и полный архив/quantity. 760ещё не зарегистрирован.

## Единственный760 закрыт; подготовлено независимое чтение761

SourceRoot2fb878010afa896637ef57e4e36e27550563aebb,
Bin6bee4637a57835610e08f5caa771c2af3accbbb2. Owner9428,
creation134415434732202873 → exit134415438438156696,
JobLocal\AxoneWorker-dd8af5ce-8d02-4479-b587-b63396f32a8c,
natural0/valid/allclosed/noforce370.656629с. Native17580,
creation134415435247272173 → exit134415437989075597,
JobLocal\TimeLearner-5372bf3d-7eec-43bc-84e0-dad7efb4da7c,
natural0/valid/allclosed/noforce303.713467с. Полный runtime capture45modules,
JUnit1/1passed, guardstop=null; исходные17опытов не менялись.

Study сообщает A_equivalent=true и B_executed=true. Сохранены оба полных
окна по30001отсчёту, без обучения/Cal/Test. Распакованный текст A1550109B
SHA c10e9d858f01cad804485260ae103e9bca9a6e4fec3c55b7ba438024733b40e0
совпадает с ожидаемым753; это ещё не независимая научная приёмка пары.
Claim D4 потреблён; повтор запрещён. Учёт1GiB остаётся по исходному759ticket.

761 — только чтение в собственном Job2GiB/16/1800s: закрытие обоих Job,
Git/source/runtime/input/loaded-module bytes, оба полных потока60002значения,
все450015скаляров A против753 и полный B. Встроенный reader control меняет
один scalar на1ULP только в памяти и требует ровно одно обнаруженное
отличие. Все события пяти точек ветви сохраняются без удаления/сопоставления
по порядковому номеру. Отличие A/B относится к полным формам входа сразу,
а не к одному отдельно изменённому параметру. Получатель не вычисляется.
До закрытого761 вывод о локальном механизме дополнительного спайка не дан.

761 закрылся с кодом1 до научного чтения, creation134415440300854840 →
exit134415440340652668, allclosed/noforce4.035357с: finite Git pack включал
reader, но не два дополнительных файла исходного760, которые он проверяет.
Файлы опыта и claims не менялись, модель/Native не запускались.
762 использует тот же неизменённый761reader с новыми ctx/P/OUT и полным
Git scope: предыдущий entry, его helper, original760policy иD4configuration.
Научный алгоритм, входы, runtime и объявленные ограничения не меняются.

## Независимое чтение762 принято

SourceRootcdf2390a90c4a842f5b784c883e5991f535e3ef5,
Bin24943aee549db856ad24ea3e920e4dab0ff44738. Creation134415441932531812 →
exit134415442210159006, JobLocal\AxoneWorker-eebdd8d2-a487-4de6-8152-98252df6bc6a,
natural0/valid/allclosed/noforce27.830343с. Новой модели/Native/claim/ticket0.

Независимо проверены оба исходных Job,45loaded module files, исходники,
входы, runtime, actual kernel limits и полный study namespace.60002входных
binary64значения и900030скаляров двух окон прочитаны;450015скаляров A
совпали с753/D1 без допуска. Контроль1ULP обнаружил единственное изменение
в памяти; первичные файлы и19модулей qualified607reader не изменились.

В A первый регенерирующий сегмент4→5; дальнейшие точки сохраняют5.
В B первый сегмент4→4, но второй4→5; последующие точки сохраняют5.
Обе задержки во всех предъявлениях сохраняют число полученных событий.
Следовательно, подача исходного потока генератора вместо потока после
общего участка не устраняет дополнительное событие на всей цепи, хотя
оно появляется на следующем регенерирующем сегменте. Нейрон-получатель
не вычислялся; это не наблюдение нескольких ответов получателя.
Входы A/B различаются полной формой/моментами импульсов, поэтому из пары
не устанавливается отдельный эффект ширины, восстановления либо иного
одного параметра. Для механизма нужны адресный разбор динамики/параметров
по сохранённым данным и лишь затем обоснование следующего контраста.

Чтение21113B SHA b07842ba05359527bde3b877a124800e1fb30ec4b8a8fde266b74838eccbc050.
58technical raw members146175B +inventory+attributes сохранены в
Attempts/p8-leaf760762-closed обоихGit; источник .15E Reviews/
p8-leaf760762-metadata-01. СырыеQCF/CSV/бинарники вGit не добавлялись.
Остаются отдельный закрытый D4archive с учётом того же759ticket и научный
выпуск вOneDrive. Quantity пока не settled; полныйP8/P7 не принят.

## Закрытый архив763: объявленный протокол

763 сохраняет точную копию всего760primary, действительных controller
receipts,20runtime assets, исходного760source context и полного чтения762.
Выделенный D4contract не использует правила отрицательногоD1 и не выдаёт
сохранение файлов за Train/Cal/Test. Проверяется исходный closed Job,
физическая identity/config/claim, восемь полных входов, actualcapture/JUnit,
450015-скалярная Aэквивалентность и фактB по закрытому762.
Шесть подмен только в памяти проверяют отклонение неверных origin/node/
producer/Train/claim/B. Затем стандартный sealer проверяет все архивные
байты и только исходный759ticket переводится в committed фактического
объёма; ledger читается обратно read-only. Нового runtime, модели,
резерва, claim и повторов нет. Job2GiB/16/1800s, максимум1GiB архива.

## Архив763 закрыт и учтён

Actual763 Rootabc03662818ace4a9c9b1c12966c592dff18a847,
Bine2d0d4d0d94df0404f6c4cb03c0399b9ea910643.
Creation134415447536272288 → exit134415447670410529,
JobLocal\AxoneWorker-a7acb8b1-bc77-4436-b0fd-ae51df3be2c2,
natural0/valid/allclosed/noforce13.470805с. Шесть реальных fault controls
отклонены; полный архив52972507B запечатан, тот же759ticket committed,
ledger прочитан обратно. Native/models/claims/newreservations0.
Pointer1253B SHA1ca187b932464d13ebc404b3c3e81455ea261e8e79e3c7917478748689c753f0.

764 независимо проверяет весь архив и тот же ledger вread-only режиме,
без повторного quantitycommit; затем формирует научный выпуск с полными
таблицами событий и растровой диаграммой A/B из принятого762. Новых моделей
и scientific claims нет. Публикация только в выделенную подпапкуOneDrive.

## Независимый архивный аудит764 и научный выпуск приняты

Actual764 Roote1405a07eacf83dd22f03fa0969f9b49f387218c,
Bine209fa74f8fe973dc07bcd8111f7d2fa8145b497;
creation134415449885440289 → exit134415450034138486,
JobLocal\AxoneWorker-5f7baf1f-88df-4429-8e64-dde7c03853c1,
natural0/valid/allclosed/noforce14.946976с. Повторно проверены все архивные
байты52972507B, actual763source и original759ledger черезSQLmode=ro;
новогоquantitycommit/резерва/models/Native нет.

Научный выпуск сформирован на.15, 17members328739B. Manifest2717B SHA
9490ccfe28b8f9852f823ac6058b0aae7d2a683cdf496f5e9af0edf9571005a6.
Публикация с полным byte/SHA readback — E:\OneDrive\Science\AI\AIMI\
Doktorat-AxoneTimeLearner\2026-12-12-P8-detached-leaf-D4\Report.ru.md.
PNG просмотрен: обе панели, подписи всех точек, числа и различие4→5
читаемы; таблицы/векторныеSVG/PDF включены. Локально только транспорт/
хэширование/просмотр, scientific processing выполнен на.15.

56technical raw members78362B+inventory+attributes для763/764 и отдельно
закрытых727/728 — Attempts/p8-closed763764-activity728 обоихGit. Исходные
трассы, архив и бинарники остаются на.15 внеGit. КонечныйD4 принят как
ограниченный диагностический результат, не как доказательство механизма
или научная приёмка всех аксонных методов. Непроверенные747/748варианты
и неудавшаяся749подготовка SDK не являются частью этого runtime.
