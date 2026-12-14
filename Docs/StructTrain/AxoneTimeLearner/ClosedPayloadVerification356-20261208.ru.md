# Независимая проверка сохранённого payload350

356 не повторяет копирование SDK или упаковку. Он читает сохранённые
contents.json/readiness21.zip326-03, полные byte maps348/353 и неизменный
SDK686. Отрицательный owner350 с namespace assertion остаётся отрицательным.
Полнота central directory353 сама по себе не считается целостностью ZIP.

В bounded Job сначала исполняются14 проверок реального ZIP API:
полный Deflate/empty member, пропуски/дубли/лишние имена, подмена содержимого
того же размера, неверный размер/SHA, Windows aliases/path escape,
лимит распаковки, усечённый ZIP и различение writer/payload provenance.
Эти тесты не запускают модель или компилятор; локально они не выполняются.

Далее SHA каждого распакованного члена сравнивается с полным contents map,
а ZIP хешируется до/после. Все sdk-члены должны точно совпасть с полным
retained map348; auxiliary-члены — с настоящим package350. Runtime686
повторно допускается прежним принятым metadata-only контрактом324, без
compiler/list_tests/Native. Сохраняются факты проверки восьми Git stores350:
их полные байты равны map348 и уже повторно прочитаны353.

Текущий SDK686 затем хешируется целиком по functional files и сравнивается
с source map348; проверяется source closure до/после. Это необходимая
заключительная проверка, которую350 не успел выполнить. R31 не записывается
и в нём не вызываются Git-команды. Его current signature snapshot353
сравнивается с действительным scan до/после; JSON-массивы преобразуются
в Python tuples без потери целых nanosecond timestamps. Исходный snapshot350
не выдумывается. Новые before/after snapshots и точные пути расхождений
сохраняются во внешнем Reviews даже при отказе.

После всех проверок index.json создаётся последним и эксклюзивно.
Новый index имеет schema2: producer_root — реальная версия356,
payload_producer_root — исходныйab92, создавший неизменные contents/ZIP350.
В recovery явно указаны прежний отрицательный owner, false его успешности
и сохранённый namespace отказ. Нельзя выдавать новую проверку за успешное
завершение350. Новый положительный owner допустим только после естественного
закрытия всего Job356. До этого и сам index не является допуском Native21.

Прежний подготовленный stage349 рассчитан на index schema1/одного producer.
Он не должен использоваться для schema2. Для узла .14 будет подготовлен
новый явный provenance-adapter с сохранением прежних проверенных
index-cache/inventory алгоритмов, source qualification и фактического
staging до первого Native21. Прежние source349/351 snapshots сохраняются.

Предел356:3ГиБ/16process/7200с,128МиБ новых выходов; перед I/O требуется
6ГиБ доступной памяти/64ГиБ диска. Worker BelowNormal. Большие карты и ZIP
остаются на .15 E; код/протокол и компактные receipts — в Git.
Конфиг — Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/
P8-closed-readiness21-verification-v1.json. Потенциалы не пересчитываются
в SI и остаются у.е. модели. Сам Native21 и научная P8 ещё не выполнены.

## Фактическое завершение

Source43cad54766f8b73a145c70b4623736d01dd714cb и
Bin3f648da2e2456629d87220690f5dd153e6693e2c опубликованы до запуска.
AX356-Closed-Readiness-Payload-n15-01 завершён natural0/allclosed
за780,7443314000266с без force. Job4116e6b8-5d5b-4ec8-8604-ff6ff80812d7:
creation134411617218282579/exit134411625017613887.
Пройдены14/14 тестов без ошибок/пропусков и SHA/CRC всех113762 членов ZIP.
ZIP703972974байта/SHA256781376a95dc4ea5ec7f5d855bdf4acaeb3f53c7c034f11ea752d18757a7696cf;
распакованный объём1471023110байт. Все113542 functional files SDK686
совпали с исходной картой; retained signatures353, runtime metadata
admission и свидетельства восьми Git stores сохранены.

Index schema2 опубликован последним в Exchange/Readiness21/326-03/index.json:
1503байта/SHA256d53e919de12b2df69d23c0ae45cf2c534d6ede6e6e827435209ec7b46c3452f2.
Owner1482байта/SHA2568c94011d048053eca5963ce1df0ea8562ad9f171d6409323578720b5de2e7fe8;
proof1668байт/SHA256e504b66a0427be48efd3e85c05249112dfde98e621af96a0bb7ccbe01faf963a.
Writer43cad и payload producerab92 различены. Отрицательный350 и неизвестная
причина его namespace assertion сохранены. Native21/P8 ещё не приняты.
Компактные подлинные документы — Attempts/control-progress357; карты/ZIP — .15E.
