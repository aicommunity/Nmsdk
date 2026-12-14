# Проверка хранения и интеграции аксонного исследования

14 декабря 2026 г. Дополнение к итоговому отчёту 860 и аудиту BoundedFinalAudit-20261214.ru.md. Научные выводы не меняются.

## Где искать данные

На 10.245.1.15 корень E:/Nmsdk-AxoneTimeLearner-Data. В Seals/<имя> находятся pointer.archive.json и manifest.json. Поле attempt_relative указывает на каталог данных относительно корня. В NativeChecks хранятся прогоны, в Experiments результаты анализа и промежуточные материалы, в Builds и Setup материалы сборок и подготовки. В Reviews находятся чтения, сводки и выпуски отчётов. Дополнительные материалы находятся в VisualReviews и PublicationStaging.

На .15 прочитаны 3504 пары указателей и манифестов. Проверены SHA256 манифестов по указателям, соответствие идентификаторов и путей внутри каждой пары, количества и суммарные размеры. У всех 547391 перечисленных файлов проверены наличие и размер, всего 122429917326 байт по записям. Расхождений нет. Повторное хеширование всех первичных файлов не проводилось. Архивная печать подтверждает фиксацию состояния, включая отрицательные исходы и неполные серии.

Опись Reviews/p8-storage861-01/Storage.csv, SHA256 75da02b754d1ad77509b43527658e2ccfca779f9747e5f21d3eb5b10c548e409. Строки без seal перечисляют также каталоги без одноимённого манифеста в NativeChecks, Experiments, Reviews, VisualReviews и PublicationStaging. Для них проверено присутствие каталога. Это не доказательство полноты каждого служебного каталога. В частности, для прерванного запуска на .14 действует отдельный протокол InterruptedRetention594-20261211.ru.md. Опись не заменяет архивные указатели. Временные каталоги и кэши не являются источниками научных выводов.

Научные материалы находятся в E:/OneDrive/Science/AI/AIMI/Doktorat-AxoneTimeLearner. В 2026-12-14-P8-storage861 сохранены это дополнение и копия описи. Серверный выпуск Reviews/p8-final860-01 и локальная копия 2026-12-14-P8-final860 содержат Report.pdf, Report.docx, FiveSpans.csv, Jobs.csv, Sources и Pages. Все 68 файлов проверены по SHA256 на обеих сторонах. Отдельный выпуск 2026-12-14-P8-Test200 описан в Frozen200Closure-20261214.ru.md. Первичные результаты и научные выпуски не добавляются в Git.

## Решение по веткам

До дополнительной интеграции обнаружены 12 независимых вершин в корне, 9 в Bin и по 3 в Rdk и Nmsdk-PulseLib. Список ниже даёт ревизии для восстановления исторических вариантов через git show. Ветки зависимых этапов входят через их потомков. У остальных четырёх сабмодулей на origin не обнаружено веток с axon в имени.

Для исторических линий применяется merge --no-ff с сохранением принятой версии действующих файлов (стратегия ours). Отдельно включаются отсутствовавшие файлы документации и конфигураций из деревьев этих вершин без преобразования байтов. В корне добавляются 105 файлов, в Bin 572. Исторические назначения узлов, бюджеты и декларации запусков служат для воспроизведения и не разрешают запуск. При расхождении старых планов действует итоговый аудит 14 декабря.

Код, тесты и сценарии старых веток доступны в их исходных коммитах. Они не проходили повторную квалификацию с сегодняшней версией. В частности, вариант 98cc4a1b с AxoneTreeAttachment не совмещён в одном исполняемом дереве с AxoneArborAttachment. Сохранены принятые деревья Rdk 669c014d и PulseLib 5c0a9355. Изменения конфигураций по уже существующим путям и ранние версии диспетчеров не заменяют принятые версии. Для воспроизведения старого запуска нужен согласованный набор ревизий данного запуска. Слияние истории не означает приёмку старых реализаций. Сборки и расчёты не запускались.


### nmsdk

- 8765214eaff4c04c3abe72f260e03130db3c1535 Pin explicit reference-only PulseLib candidate for isolated runtime qualification
- 066316439c56bb60bc75bfce47ef55468f22d402 Defer first100ms scientific owner until closed541 without spending its wall budget
- d4eea5cb9270d9ae44a50642058092d66222fd1b Record full input audit and required science-only package capacity
- 3aa9e3c8ebc56b260fca210c4076527e9ba30e98 Publish exact 262 generated P4 binding files for controller08
- bf28ea2a2f1aeccb26cc000a06c4cbd75318c266 docs(axone): record qualified fixed-memory P4 waiter and actual live launch
- d8b081269e69b4f36d4f761dae0019f81808a3a3 docs(axone): record actual server qualification of P4 v5-dependent queue
- b66221ee1488ba1c9be47a719f2f02d845f5fc6f test(axone): record completed P7 SDK link without recompilation
- 07577eadec77aaabbd44e04a3a69f0231f58e59e Create the hidden replay startup instance from the actual CIM class schema
- a767328918b924f7cdad9d6964017ce2138f13dd Pin module CPU diagnostic merge heads
- 1eb7a152838f2d5d7d76c797bcf27b4978a18537 Record complete source publication check for trained-arbor matrix
- dae9958e48e20502278123cddd5fa79059c953aa Record real identity replay and ten rejected attachment-reader mutations
- 398e2f06700b756edd4176a8edffd6c030b2fb6c Pin server generated tree physical inputs and source preparation evidence

### Bin

- e2ddcab8e8632b84e6ab101febcc0f87a68c8ace Declare one deferred100ms scientific task start after exact541 closure
- c386c53bb01e6588a94f1be10024ed2909e52b36 Merge original published P6 configs for g05 and g06 without modifying live dispatch
- 90488b88dd1d9a23ac490416fea2928bc72c3593 docs(axone): declare narrow bootstrap authority recovery without scientific restarts
- 644fb537be88490ad9f391291ffb9af9c5da565e test(axone): declare retained thirty-claim P6 v5 runtime binding
- 8e2e6d63969a339832a449795c961d7e5ac8d43a test(axone): declare bounded P7 link continuation
- cf3a22174ee161c494498cdc54f201f79cec51ce Merge P6 matrix profile into live CPU diagnostic stage
- 244a2eacfc1398e6b9755e50e8a49b6a258239dd Record qualified fifty-case trained-arbor matrix declaration
- bc3556614de13bfee818f8d6cad35f57ca9f2158 Publish non-runnable arbor attachment recipes and source declaration
- 2b6f12bf52581c1e47e43815e9d1a2802b32ec1d Freeze physical tree composition and growth conditions before execution

### Rdk

- 82bfea53f19103aa8b673a2e2e248b76f1f33e2f Merge P6 matrix profile into live CPU diagnostic stage
- 0d3d5c20f257ba06aae9e300677f37fbb3dca363 Merge single trained-arbor dispatcher into matrix execution stage
- fd0227649013472c42047f01cf7f151dbbdab83d Carry pending source and identity dependency into arbor attachment work

### Nmsdk-PulseLib

- b582b5e61982c2f59d2a84489e43ca53ac4ab423 Merge P6 matrix profile into live CPU diagnostic stage
- b415419f5e7533407c7ed9ea22c69e648157377e Merge single trained-arbor dispatcher into matrix execution stage
- 98cc4a1b626acc78e91ee898fef6d54a78553d9c Add guarded arbor extension with full readback rollback and lease exclusion
