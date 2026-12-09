# Ограниченное извлечение полных исходников P7

Новый p7_bounded_materialization читает только явный source scope, сначала
проверяет полный список и бюджеты, затем извлекает каждый blob через один
cat-file процесс. Git archive и обход посторонних Docs не используются.
Лимиты:60000 файлов/scope,512MiB/scope,1MiB/file. Первый build должен
передать точные измеренные446 counts/bytes и прежний общий combined budget.
По каждому файлу проверяются размер,GitOID,точная запись и SHA256.

Назначение — полные35642P7+1031P6+218Tests373 из измерения446. Поддержка
этого объёма не сокращает16740 научных условий. Новая функция совместима
с форматом inventory штатного builder,но требует явного подключения в новом
actual controller. Старый builder/accepted394/SDK686 не переписываются.

Девять новых проверок: точный roundtrip настоящего отдельного Git repo,
успех при отсутствующем постороннем Docs blob,предел числа файлов/байтов
до первой записи,несовпадение измеренного roster,запрет перезаписи,
повреждение последнего настоящего Git blob,опасные пути/duplicate/symlink/
слишком большой member и полная metadata граница35642 с отказом на последнем
member при уменьшенном лимите. Metadata fixture не является научным corpus.

Квалификация выполняется только на.15 в OwnedWorker2GiB/16process/1800с.
Временные Git fixtures создаются в собственном.15E output; hooks/signing
отключены только в командах фикстур. Compiler/models/старые suites и создание
реального полного corpus запрещены. Source447 ещё не принят до actual чтения
результата. Далее необходимы отдельный execution SDK,явное подключение
материализатора,первый full build/list16751,artifact/runtime/control1+10/16740.

## Исходный447 отрицателен; исправление двух fault fixtures

Actual01:worker17188/creation134413088867308290/exit134413088954369473,
closed process_error1/valid/allclosed/noforce8.7194194с.
Из9 tests семьpassed,дваerrors0failures/0skipped: Windows read-only атрибут
вновь созданных временных Git objects не позволил собственным fault fixtures
сделать unlink/write. Материализатор прошёл roundtrip,квоты,roster,xb,
parser и35642metadata boundary. Это не положительная приёмка всего447.
Все отрицательные raw/source receipts сохранены в
Attempts/negative-p7-materializer447-evidence-01; старый output не изменяется.

В исходнике фикстур own_blob теперь проверяет resolved принадлежность
временному repo/.git/objects и снимает read-only только с этого собственного
файла. Production module p7_bounded_materialization побайтно не изменён.
Новый02 запускает только две отказавшие проверки. По сохранённому логу
01 и AST подтверждаются семь прежнихpassed методов и неизменные общие
setUp/run_git/materialize; они не вызывают изменённый own_blob.
Успех02 должен сообщать actual2 и retained7 отдельно,не testsRun9.
Новаяnamespace/source/protocolv2; compiler/модели/SDK creation по-прежнему
запрещены. Actual02 ещё не выполнен.