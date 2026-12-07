# Допуск нового runtime для21 проверок готовности источника

Продолжение [исправления321/полной сборки322](InterleavedPacketReadiness-20261207.ru.md).
Отдельный metadata helper packet_readiness_runtime_contract.py привязан к
скомпилированному root686dbaf1267f2844f9eab939038617f0e9f7ae5c,
Bin e079fc8d44b29ae2434548ba9eafe65a06f2b8a9,
Pulse a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4 и Rdk d59225a760d62de3ebb5843a0355e8130d6d0dc0.
Старый d23/17 не выбирается и не повторяется.

Native gate теперь явно направляет новый kind
axone_interleaved_packet_readiness_runtime_contract в этот artifact helper.
Одного включения kind/count21 в таблицу недостаточно для исполнения:
требуются точные source records, опубликованные metadata tools, закрытая
source-приёмка, именно новый полный build и отдельный закрытый artifact owner.
Проверяются фактические PID/creation-time/Job/limits сборки, обе object
preflight стадии, compile/link/deploy и исходный результат gtest_list_tests.
Required inventory344 состоит из прежних306,34 observer и4 новых guards.
Наличие inventory не объявляется исполнением этих тестов.

Source/runtime/cache и их fingerprints проверяются повторно; изменение
бюджета24ч/8GiB RAM/8GiB primary, case selector, другой partition, подмена
runtime или неполный artifact result отклоняются. Общая научная P8,
строгое чередование каждого окна и независимые Cal/Test этим не принимаются.

## Исходные попытки metadata324

Попытка01,root49b9087e03c43fa2b8e43e272a1e784778a5ab5b,
завершена отрицательно:0tests/1setUpClass error. Физический текст конфига
канонизировался в LF, а Git blob сравнивался без такого преобразования.
Это ошибка текстового сопоставления; исходный конфиг или научные параметры
не менялись. Job закрыт с1,без принудительного завершения потомков.

Вариант02,root369d3f050e7306d44978cad6b1580a18998f9674,
сравнивает обе стороны в каноническом LF только для известных текстовых
источников. Отдельная регрессия проверяет одинаковую каноническую recipe
для LF и CRLF. Raw evidence сохраняется побайтно и этой нормализации
не подвергается. Реально выполнены18 tests:17passed/1error/0skipped.
Ошибка была в AST-регрессии: dispatch выражен словарём с последующим
индексированием, а literal_eval был ошибочно вызван для всего Subscript.
Вторая отрицательная попытка и её Job также сохранены.

Вариант03,root1c49902c92d57020b1a42ce65eefe015f4b17f09,
проверяет сам словарь dispatch и охватывающий whitelist. На .15 фактически
прошли18/18 tests,0failures/errors/skipped,3.849с. На момент первого
наблюдения worker312,creation_filetime134411224651679823,ещё выполнял
заключительную source-closure проверку восьми SDK. До положительного
закрытия внешнего owner это не полная source-приёмка. Пределы каждой
попытки1GiB/8 процессов/900с; native/compiler в них не запускаются.

## Новые закрытые результаты прежней последовательности

Адресный Native13 SDK4429 завершён:13completed,7passed/6failed,0skipped.
PID704,creation_filetime134411209236500040; исходный загруженный runtime
захвачен, процесс и внешний Job закрыты без принудительного завершения.
Данные запечатаны исходным sequence300,quantity учтена. Короткий независимый
reader прочитал весь7168B JUnit, сверил13 ID, исходный XML hash и все6
отказавших ID с объявленной recipe и прежним gate. Новых моделей не было.

Все6 отказов — требования реальных приёмных bank writes в Ns/Rs:
две private mutation,две private peer continuation идве interleaved.
Их нельзя считать подтверждёнными прежней /Zs-проверкой или объявить
успехом по наблюдению feedback. Нужен разбор сохранённых training journals
и физических измерений, затем отдельная версия исправлений/контролей.
Не ослаблять обязательность фактической записи банка в этих tests.
Первичные данные Native13 не повторяются.

Sequence300 после закрытия216/13 перешёл к исходному frozen-control301:
реальный controller6380 и10 slot workers наблюдаются в фазе execution.
Это ранее объявленные1+10 физических контролей M=4/99окон,а не основная
P6 или новые дендритные эксперименты. Их результат пока не принят.

Полный SDK322 уже скомпилирован/слинкован и нашёл344 обязательных ID,
но worker5904 ещё ожидает естественного выхода собственного VCTIP16308
и console helper. До закрытия build owner новый runtime не допускается.
Первые21 native, отдельный observer34, общая научная P8 и основная P6
90/260 сохраняются в оставшихся работах.

## Закрытая source-приёмка03

Заключительная сверка завершена: все восемь source closures совпали.
Owner03 положительный; Job5cd4e8b4-f7fc-4cc5-bc77-fc1905b6d34d,
creation_filetime134411224651679823,exit_filetime134411226182731198,
153.216269с,returncode0,valid/completed/allclosed,без forced descendants.
Proof3035B,SHA256baf9f276f4f311b290bc91f341b377a9b1af9e31683b999b07cbf7cbc5ae04b1.
Source18/18 принят; ни build artifact admission, ни Native21 этим
не исполнялись и не принимались. Compiled SDK322 остаётся отдельным.

В Attempts/packet-readiness-324 включены25 точных технических файлов34968B
иmanifest: все три source-попытки,полные небольшие source-test logs,
их requests/owners/identities и отдельный закрытый Native13. Архив13
содержит215 файлов106899888B; manifest49523B,
SHA2561ab614883c7e8a3d876e22d55dafa839c896b4a035e300667ce666b6e4e4f6fa.
Raw научные/модельные файлы в Git не переносились. Сохранены оба source-
отказа; положительная03 не меняет их статусы.
