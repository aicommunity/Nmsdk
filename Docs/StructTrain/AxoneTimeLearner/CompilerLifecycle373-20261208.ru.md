# Закрытие compiler auxiliaries на отрицательной ветви

372-02 показал конкретный дефект: после успешной компиляции исключение
проверки fixture возникло раньше ожидания дочерних процессов. Вследствие
этого worker выходил и OwnedWorker принудительно закрывал остаток Job.
Исходный forced17676/image unknown сохраняется. Такой отказ нельзя
приписать научному алгоритму или задним числом назвать успешной приёмкой.

В owned_compiler_auxiliaries введён общий compiler_auxiliary_scope. Он
ожидает свои auxiliaries в finally, также после отказа compile/link/list,
и сохраняет исходную ошибку операции и независимую ошибку наблюдения.
Conhost остаётся ответственностью внешнего Job; scope сам ничего не
останавливает и не подменяет требование natural0/allclosed всей группы.
Общий native_test_extension использует scope вокруг всех нативных шагов.

Сохранённый путь compiler-environment361 разрешено использовать только
после проверки точных байтов, версии14.40.33807/x64, whitelist переменных
и тождества cl.exe. Неявные CL/_CL_/LINK удаляются. Новый shell/vcvars/
vcpkg/Ninja не запускается. Прежняя ветвь получения окружения сохраняется
для старых протоколов; новая сборка использует явный сохранённый профиль.

Протокол P7-compiler-lifecycle-qualification-v1.json задаёт8 исходных
проверок и настоящий короткий дочерний Python-процесс в ограниченном Job
на .15. Внутри compiler-region намеренно возникает объявленная ошибка;
после неё должны сохраняться исходное исключение, реальная identity
потомка и его естественное завершение. Это fault-fixture без компилятора
и без модели. Проверяется также повторное использование настоящего
профиля361 без shell. SDK686 должен оставаться неизменным.

Подготовка не является серверной приёмкой. После положительной проверки
предстоит первая компиляция всего изменённого production TU372, в том
числе AxoneRobustnessWindow.inc, против прежних закрытых библиотек686.
EXE361 и metadata probe372-02 ради упаковки не пересобираются. Наличие
compile/link и списка cold10 не означает повторного cold10, законченного
каталога310 или полного научного P7. Живые P6/P8 не меняются.

## Сохранённый отказ реального наблюдения01

373-01 выполнил8/8 без failures/errors/skips, но реальный fault-child
выявил PermissionError/WinError5 в QueryFullProcessImageNameW. Исходная
ошибка и ошибка observer обе сохранены. Job25,5703997с завершился
process_error1/allclosed естественно, без force. Компилятора/модели не было;
whole qualification не принята. Байты — Attempts/compiler-lifecycle373-refused-01.

Observer переработан на удерживаемые kernel handles: установленная identity
повторно не запрашивается, handle остаётся до natural exit, ошибки query
фиксируются с PID и повторяются в рамках исходного deadline. Недоступное имя
не объявляется conhost или успешно закрытым процессом. Persistent unknown
приводит к отрицательному timeout с наблюдениями. Смена/повтор PID не
подменяет identity удерживаемого процесса. Три новые fixtures проверяют
одноразовый query, transient error и запрет повышения persistent unknown.

Протоколv2 требует11 tests и тот же настоящий fault-child в отдельных
source/output/owner/Job/private Git02. Старый отказ01 сохраняется; никакие
научные расчёты и прежние компиляции не повторяются. Приёмка02 ещё не заявлена.

## Фактическая квалификация373-02

На .15 Rootc3e8c6cd1520ad5de60e82efb1cc91e4f9dd4b93/Binbfe98c601fdd032c5ffe738b51b3312c64d21680
прошли11/11 без failures/errors/skips. Настоящий fault-child13324 с
creation134411948630524790 и image Python313 был опознан через удерживаемый
handle и завершился естественно. Исходная объявленная ошибка операции
сохранилась после observer. Весь Job43,5792286с — natural0/allclosed без
force; conhost4900 закрылся естественно при выходе worker. SDK686 неизменен,
compiler/linker/модель не запускались. Неизвестные старые PID не переименованы.

Байты в Attempts/compiler-lifecycle373-accepted-02. Proof859байт/SHA256
3f8c02a03ad3e47457ed218ee675301ac5daeb9e38f8350e51994942339236dc,
owner1258байт/SHA256
1f4d289c8df9b38ddea960fcfaa97f683f2600f93ff6a7504605baff3fa17a71.

Протокол P7-native-test-extension-build-v3.json допускает первую полную
компиляцию production TU с изменениями372, только после проверки этой
qualification и точных hashes обоих общих модулей. Используются исходные
cache/objects/libraries SDK686 и собственные новые source/object/link/runtime
каталоги. Сохранённое окружение361 берётся без shell bootstrap. Полученный
EXE перечисляет cold10 ID; тела cold10, Train, Cal и научный Test не исполняются.

Это ещё не готовый runtime для16740 P7: настоящий каталог310 и связанные
условия пока не опубликованы. До научного исполнения нужны окончательная
привязка runtime к этим декларациям и проверка численной сопоставимости.
Старая сборка361 и probe372-02 не повторяются. Новая сборка пока не принята.

## Наблюдение настоящей полной сборки373

Первая полная компиляция Root4bd84ca765e4967d3cc3cab9c016a2702af1ff8e/
Bin3bfa7aeb3730caff3182da8e6e8e0367a54fbad9 начата на .15 в отдельном
native-extension373-build-01. Compile и link вернули0; закрытый журнал
перечисляет10 cold ID. Тела тестов не запускались. На09:22:46,8232882UTC
worker12552/creation134411951429770359 ещё жив и ждёт auxiliaries.

Действительный потомок cl13576/creation134411952060931303 — VCTIP.EXE4196/
creation134411952552257583; kernel image указывает на MSVC14.40.33807.
Это identity текущего запуска. Старым неизвестным1900/7484/17676 имя
VCTIP задним числом не присваивается. Conhost18200 относится к worker.

[Исходники Microsoft BuildXL](https://github.com/microsoft/BuildXL/blob/main/Public/Sdk/Experimental/Msvc/VisualCpp/visualCpp.dsc#L46-L52)
отдельно описывают VCTIP как телеметрический помощник, способный оставаться
после cl.exe, и включают его в список breakaway-процессов MSVC. Это
поддерживает различение результата компиляции и жизненного цикла такого
помощника. Это не разрешает менять текущий frozen Job или ослаблять
научный Native. VSCMD_SKIP_SENDTELEMETRY=1 уже установлен в нашем процессе;
его наличия оказалось недостаточно, чтобы исключить текущий VCTIP.

До завершения исходного ожидания и проверок файлов whole373 остаётся
непринятым. Если ограничение aux будет исчерпано, готовый EXE необходимо
проверять по сохранённым compile/link/source/dependency records без новой
компиляции; исходный статус Job и судьба4196 должны сохраняться отдельно.

Закрытые результаты отдельных команд уже сохранены побайтно в
Attempts/native-extension373-command-results-01: compile143байта/SHA256
585dca87d91af203a82ebb3eca944970120098673ef179b3c486fbe6c9faeda2,
link42байта/SHA256
4e46ea9c16d93edbb50986cce71ca5c84028deb75d058089981dcc2af2258bd7,
список10 ID1547байт и reused compiler profile5546байт. Это подтверждает
compile0/link0/list10, но не закрытие всей группы. В09:26:26,1358017UTC
VCTIP4196 с прежней creation134411952552257583 ещё жив. Файлы EXE/PDB,
полный build/source/runtime и тяжёлые зависимости остаются на .15E.

## Полная приёмка сборки373-01

Исходный Job373 завершился natural0/allclosed без force за1125,0174063с.
Worker12552 creation134411951429770359/exit134411962678237478; VCTIP4196
и conhost18200 закрылись естественно. Удерживаемые handles сохранили
настоящие identities, identity_query_errors=[]; исходники SDK686,
объекты/библиотеки, materialized Tests/Integration и входные конфиги
после компиляции не изменились. Compile0/link0 и список10 ID подтверждены.
Bootstrap окружения, повтор361, повтор probe372 и тела моделей отсутствовали.

Новый EXE34082816байт/SHA256
08907bba8fd3ea7ef802cdf7fdcb8dd21b278a44e2de82cb908f05c85b122de0
находится в .15E/Reviews/native-extension373-build-01/runtime. Его не
пересобирать ради метаданных или упаковки. Root4bd84ca765e4967d3cc3cab9c016a2702af1ff8e/
Bin3bfa7aeb3730caff3182da8e6e8e0367a54fbad9 — точные источники компиляции.

Настоящие owner/proof/lifecycle/source bridge/build inputs/source records
сохранены в Attempts/native-extension373-accepted-01. Proof2466байт/SHA256
0e0eac048b1fc5ec97510a4d608abcf11206cfe3f6e8baf65d06dd5b77f3630b,
owner1274байт/SHA256
d1fae078e3cdabf11be45fc450bf08afc1314e3e6be44ec02e082e054aaafd12.

Приняты полный изменённый production TU и composite build; полнота
научной P7, фактическое исполнение моделей и численная меж-runtime
эквивалентность этим не подтверждаются. Законченный310/bound runtime,
научные16740 партий и независимое чтение остаются обязательными.
