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
