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
## Материализатор принят по сохранённым7 и новым2 проверкам

AX447-Qualify-Two-Windows-Git-Fixtures-n15-02 зарегистрирован один раз.
SourceRoot50a3870c5083426c5d93c75a21ee7804a5b81a4b,
Bin6400ea780f72cf4864a9760df2b14a49064168fa; descriptor3411B/
SHA1bc1f45e286ef8aa10ae229ecb68f754c11144da08e5c775ea4a4276e7aab9cb.
3 source scopes приняты isolated Git receivers;4Python AST на.15.
Worker6996/creation134413091691807242/exit134413091761398565,
natural0/valid/allclosed/noforce6.9713953с;actual2/2,0failures/errors/skipped.

Семь прежнихpassed методов и общиеsetUp/run_git/materialize совпали AST;
их исходные7ok подтверждены логом01. Ониневызываютизменённый own_blob.
Production moduleпобайтнотождествен01. Итоговаяприёмка9cases состоитиз
retained7+actual2,неодного testsRun9. Original01 process_error остаётся
отрицательным. Тринадцать compact raw/source receipts02 сохранены в
Attempts/closed-p7-materializer447-evidence-02.
Proof1310B/SHA795c76b720d8f5a1fc5cddaf2fd6021edf6d98d8c7e6b63f73862f0d77edf021.
SDK686 неизменен; compiler/models/старые7tests/fullscientificsource не исполнялись.

Материализаторещёнужноподключитьвновыйcanonicalfirstbuildcontroller.
РеальныйexecutionSDKсsixlinks686,первыйbuild/list16751,artifact/runtime,
control1+10/16740,independent444/scientificP8/интеграция/отчёт остаются.