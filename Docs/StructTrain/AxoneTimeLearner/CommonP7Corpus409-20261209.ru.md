# Общий compile-time corpus для трёх Windows-узлов

Подготовка9.12.2026UTC; новая квалификация ещё не выполнена. Действующие
407/319/375/396/404 и принятые373/388/394 не меняются и не пересобираются.

Первый настоящий full bound P7 EXE должен сразу иметь одинаковый
NMSDK_AXONE_CORPUS_ROOT на .15/.14/.8. Прежний extension helper помещал
scope в E: каталога своей сборки; такой .15-only путь не следует принимать
за готовую portable P7. Вводится явный common_corpus контракт с коротким
C:\Projects\axp7-<12hexBin>-<attempt>, где attempt01–99. Новый Bin commit
и новая попытка не могут незаметно использовать прежний corpus. Во всех
peer копиях должны совпасть все source/config bytes и относительные пути.

Только opt-in full bound режим frozen373+full listing получает это расширение.
Для него общий namespace обязателен; legacy путь остаётся output/source,
без импорта нового модуля при отсутствии opt-in. Занятый/алиасный namespace,
иной Bin, неполный набор peer-узлов, неверные P6/P7 scopes и retained preparation
отклоняются до resource/output/codegen. C: используется только для исходников
и конфигов; compiler/link/runtime/raw results остаются в собственном .15E output.

Явные бюджеты:<=512MiB source/config и>=1536MiB свободного C: до подготовки.
Scope inventory проверяется перед compiler и после listing: каждый source byte,
полный состав, отсутствие дополнений, пропусков и reparse members. External C:
bytes дополнительно включаются в прежний общий maximum_output_bytes; перенос
из output не позволяет обойти лимит. Источник, путь, inventory и contract
сохраняются в common-corpus-binding и результате сборки. Старый режим
по-прежнему учитывает файлы output без двойного подсчёта.

Это не модельный приёмочный тест и не peer admission. Доступность каталога
на .15 проверяется read-only; реальный общий каталог пока не создаётся.
Новый код не запускает compiler/EXE/NModel. Реальные closed375/closed407,
производный metadata408 и опубликованный полный Bin всё ещё обязательны
перед первым actual full bound build. Позднее нужны runtime/backend admission,
actual1+10, peer copy/readback и численное совпадение нового P7, затем16740
первичных партий. Прежний контроль P6 этого не удостоверяет.

12 новых проверок охватывают контракт/namespace/data/peer binding, строгие
типы, legacy separation, collision/space, каждый source byte, внешний бюджет,
реальное раннее подключение builder и неизменность compiler execution.
На .15 отдельно сравниваются AST девяти compiler/link helpers и полный
compile/link prefix до listing с физическим принятым helper373 (28418B,
SHA2e12eca8...). Сравнение не объявляет эквивалентность всего нового builder:
location/materialization/listing intentionally различаются. Старые compiler
или source suites не повторяются, первичные модели не исполняются.

Квалификация .15:512MiB/16process/600с. До её принятия code остаётся source-only,
а P7-common-corpus-qualification-v1.json запрещает actual build и mkdir общего
namespace. Для настоящего full bound запуска нужен отдельный полный controller
с реальными доказательствами; этот исходный пакет не сокращает программу.
