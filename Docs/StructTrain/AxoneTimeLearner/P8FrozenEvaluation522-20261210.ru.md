# Отдельная Evaluation первого сохранённого Train/Cal

После independently accepted Train499 выполняется только Cal510; reader511
проверяет все Cal primary, восстановление физики и actual export/freeze.
Следующий этап522 использует отдельный процесс с готовым бинарным кодом
ScientificEvaluation489 из accepted508/520. Компиляции и Train/Cal нет.

Подготовка522 ждёт closed owner reader511 до28800с. Затем требует его
точный опубликованный source, PID5628/creation134413861479002811/Job,
natural0/valid/allclosed/noforce, полный proof/Cal-reading и повторно
сверяет sealed provenance510, original Train499 и negative495/505.
Неполный Cal, один prefix513, неуспешный reader или один живой/исчезнувший
PID не дают разрешения на Evaluation. Отрицательный терминальный исход
Cal сам по себе допускается: его нельзя скрывать или выбирать Test для
перестройки порога.

После этой границы строится полный NDJSON packet из точно тех же исходных
evaluation/panel/corpus binary64 и внешнего freeze. Последовательность:
257окон IndependentTest (цель +256test foils),8 HistoricalReadout,
1 ColdTargetReplay после нового импорта. Всего266окон/2холодных импорта.
Генератор обычный; каждый паттерн целиком проходит каждый аксонный путь.
Пороги, дерево, bindings, источник и модели получателей заморожены.
Native проверяет полный настоящий archive/Cal report и fingerprints при
импортах и после каждой фазы. Постобработка/независимое полное чтение
Evaluation обязательны отдельно; один прошедший GTest классификацию не
подтверждает.

Новое физическое условие Evaluation идентифицируется исходными ключами
Train/Cal, frozen fingerprints, исходной Evaluation записью и протоколом
всех трёх фаз. Runtime/ветка/путь результата не создают новую попытку.
Permanent first claim создаётся один раз после actual resource admission;
автоматический повтор Native запрещён. При неуспехе сохраняются первичные
данные, seal и quantity settlement; исправление reader не повторяет модель.

Исполнение: .15, qualified runtimec1a0ad77…/clean SDKfd6950fa,
Native6GiB/16processes/159600с, outer8GiB/32processes/170400с.
Это600с×266 с запасом, а не прогноз фактического времени. Reserve/archive
8GiB; primary6GiB, logs64MiB, свободно не менее64GiB плюс reservation.
Общий существующий host slot и Native lock сохраняются. Модель не начнёт
работать параллельно с незаконченным Cal510. Подготовка2GiB/16/36000с;
входы и packet остаются на .15E, в Git — source/protocol и компактный audit.

Source522 прошёл .15 AST3, два finite Git packets и registrar parser0.
TaskAX522-P8-Frozen-Evaluation-n15-01 зарегистрирован один раз. На18:35:35UTC
живой preparation worker9676/FT134414012037515749 подтверждён actual
process; JobLocal\AxoneWorker-2243ede5-0632-4b22-b491-7dab55f418a1.
Case worker и scientific attempt ещё отсутствовали, reader511 ещё не был
закрыт. Это snapshot хода подготовки, а не научный допуск/closed proof.
Actual Native522 и полное независимое чтение Evaluation ещё впереди.
Полный протокол остаётся неизменным по sourceRoot3e94b4e6/Bin3838f3f9.

FullP8 включает ещё
остальные длительности, методы и многополучательные сценарии; этот один
Test их не заменяет. P7 остаётся отложенным и не является зависимостью.
