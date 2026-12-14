# Store5: сохранённая цепочка417/418/423 и формат typed property

9.12.2026UTC исходные417,418,423 естественно завершены с кодом0,
valid/allclosed/noforce. Native417 выполнил ровно первые5 Store5 случаев:
все C++ assertions passed,47 загруженных module files захвачены,
фактический Native wall49.2198766с. Общий worker417, включая ожидание,
занял22612.9412759с. Observer418 завершён за22020.8598021с, сохранил
настоящий query-only kernel witness. Исходный reader423 завершён за
18353.747559с, без модели/компилятора/повтора Native.

Однако это не полная инженерная приёмка: original423
engineering_gate_accepted=false. Все доступные случаи учтены, но один
ReopensRealJointCalDataAndRejectsCorruptColdCopies имеет reading_error
ValueError: durable_arbor_store_typed_soma_count. Частичное окно другого
случая сохраняет6 отсчётов и не допускается как завершённая Cal.
Исходный статус423 не переписывается ни новым читателем, ни успешным C++.

42 raw receipts72596B иmanifest16020B
SHA7053cdd4fc0ab2bca1c84c75b31208aa41047c4c628870076276bfe770a2b4c8
сохранены в Attempts/closed-store5-original430-evidence-01. В Bin/Configs
публикуется точный actual input-recipe2602B
SHAdfee9e457d8ef6aa5c9d9f2b9d0642447790c68ce23055597d4ea7552b07ef36,
а не пустой шаблон. Сами scientific/raw архивы остаются на .15E.

## Выявленное несоответствие и следующий адресный разбор

ModelIdentity.cpp всегда добавляет property mask рядом с binding и data.
Старый durable_arbor_store_reading.identity сравнивал весь объект
NumSomaMembraneParts с dict(binding=False,data=...), не содержащим mask.
Поэтому корректное native описание могло быть отвергнуто до чтения
фактического roster Soma. В синтетических419/420 fixtures mask отсутствовал,
так что прежние component tests не обнаруживали эту ошибку формата.

430 меняет только функцию identity: требует прежний unbound параметр,
signed_integer и точное число каналов; проверка полного Soma roster и
digest всего model со всеми metadata сохраняется. Остальные функции
модуля должны быть AST-идентичны original423. Другие production readers
переиспользуются в точных ранее квалифицированных байтах.

Новые6 адресных тестов проверяют native-shaped property envelope,
неизменность metadata, неверное число/тип, bound параметр, неполный
physical roster и изменение mask без нового digest. Старые test suites
не повторяются. Затем новый bounded read-only worker на .15 проверяет
реальное сохранённое описание параметра и заново читает original archive
со всеми runtime/Job/witness/source/inventory проверками. Нет запуска
Native, Train, Cal, Test или компилятора. Лимит2ГиБ/16процессов/1800с.

Это подготовленный адресный reader430, ещё не фактическая приёмка.
Даже положительная инженерная Store5 не заменяет scientific M4/P8,
полные terminal waveforms или независимую классификацию.

## P6: завершена группа24

Original finalizer18176/FT134412772567932363 естественно закрыт:
exitFT134412820140224343,natural0/valid/allclosed/noforce4759.0019234с.
Все10 Native иtransport audits учтены, все10 независимых reader Jobs
natural0/valid/allclosed/noforce. Все10 имеют
classifier_accepted_before_test=true иdiagnostic_evaluation=false:
span50/25пФ ns_hetero_s03..s09 иrs_canonical_b128/b512/b2048,
по317 окон/9510317 отсчётов. Это не заявление об отсутствии Test FP/FN.

Finalizer31307B SHA8bcfe811c04c86c2dd8c1a22d6e1a580f4c1d7bccb1cc771919bb4aa8542282d.
8 raw receipts33685B,manifest3461B
SHA9c486e53d49634cf33c745f62889bb37d147ea0382823d1dafb784de1cf599b0
в Attempts/closed-p6-g24-finalizer429-evidence-01.
Authority319 в09:43UTC сохраняет240main+50local=290 полных/310,
10partial g06 и10pending g25. Последняя группа уже reading; исходные
319/375/407/410 подтверждены живыми по PID+FILETIME. Ничего не перезапускалось.
Полный terminal каталог310→375→407→410, real corpus quota, actual411/412,
P7 control1+10/16740, scientificP8 и интеграция остаются обязательными.

## Фактическое чтение430 и закрытие последней группы P6

430 зарегистрирован один раз: AX430-Read-Store5-Property-n15-01.
Producer a19dc16c083d69adb5d39677d64333c32ef476a3,
Bin d09346d3593671067a6583c5bbc43cf0a4c72285.
Worker11168/FT134412835104652095→134412835288487981 завершён
natural0/valid/allclosed/noforce18.4057365с. Все6 новых tests прошли.
В настоящем immutable archive у r1/r2 по2 native soma channels,
NumSomaMembraneParts имеет signed_integer/value2,binding=false,mask257.
Ошибка действительно касалась property envelope, а не потери каналов.

Новый independent reader engineering_gate_accepted=true: все5 исходных
случаев прочитаны,6 joint Cal windows/7212 native frames,2 настоящие
threshold edits и6 вариантов cold copy проверены. Оба получателя имеют
состояние Confirmed только в этой M2/2кГц инженерной Cal. Частичный случай
по-прежнему nonloadable. Полная scientificP8, Test и terminal waveforms
этими данными не доказаны. Original423 gate=false сохранён неизменным.
Не повторялись Native/модель/компиляция/старые suites.

Proof1097B SHAee499300d7d37c7ceee8151a39a930777c2b517a061fa5c28ba342f570a46192.
Новый полный readback63089B
SHAffdd612538a40ed9ee5a600b3022fd6c4ae323adfcdfaae884d0c0003bdff912.
12 raw receipts80535B,manifest4897B
SHAd001139f91d38f37c6722b7c3acebcc0578577ca840ed21eb38c47a7ed9d5161
в Attempts/closed-store5-property430-evidence-01.
Первый staging прошёл AST, но registrar был отклонён ExecutionPolicy
до регистрации Job. После проверки тех же staged bytes регистрация
выполнена один раз в process-scoped Bypass; worker/test не повторялись.

Original g25 finalizer/FT134412814239189558→134412834951610942 завершён
natural0/valid/allclosed/noforce2071.3174376с. Все10 Native/transport/readers
полны. Span50/25пФ rs_hetero_s00..s09:classifier_accepted_before_test=true,
diagnostic_evaluation=false,по317 окон/9510317 отсчётов. Test FP/FN этим
статусом не предсказываются. Finalizer31215B
SHA5c020f21295eeed28b442ed427322d0ad74d8de96b643c6040983b5493c760df.
8 raw receipts33592B,manifest3461B
SHAf6126d1f4edddf6ae95b9e0c993645e4c1129d6ab9a150f7c62b34db75c35670
в Attempts/closed-p6-g25-finalizer429-evidence-01.

Authority319 теперь terminal/execution_complete=true, но complete=false
и scientific_matrix_complete=false сохраняются:300 полных численных
родителей и10 partial g06. Original319 returns1 по объявленному контракту
неполной численной матрицы; это не новый отказ модели.

## Отказ original375 после закрытия319

Original375 естественно завершён process_error1/valid/allclosed/noforce
84804.4224902с,workerFT134411986942315849→134412835002344172.
Сбор310 остановился при импорте отсутствующего плоского файла
accounted-publication375-source-01/Analyze-Server15RobustnessBatch.py.
Запись complete catalogue/publication не создавалась. Это неполный пакет
метаданных сборщика; P6/Native/Train не повторяются. Ожидающие407/410
сохраняют свои original kernel handles и сами закроются по прежним guards.

14 raw receipts445837B,manifest5365B
SHA84cd0d4fee6f4c6708b45c9a01e948f861b97ae7de8fa2f67ed6e119afc3e4a2
в Attempts/closed-parent375-refused430-evidence-01, включая terminal319
queue/owner иточные descriptor/policy375. Следующее действие — отдельная
successor publication с полным импортным пакетом и неизменными проверками
реальных310 родителей. Original375 и его пути не ремонтируются на месте;
последующий handoff должен явно учитывать нового publisher.
