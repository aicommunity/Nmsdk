> **План принят06.12.2026:** [итог этапов0–12 и границы](FinalPlanAccepted-20261206.ru.md),
> [машинная квитанция89/89](FinalPlanAccepted-20261206.json).
> Старые открытые статусы ниже относятся к своим датированным срезам.

> **Текущая сверка06.12.2026:** [поэлементная ведомость89 требований](FinalPlanRequirementLedger-20261206.ru.md)
> зачитывает86 по принятым доказательствам. Открыты сквозная актуализация
> канонических документов, согласование текущих указателей и конечная
> интеграция/проверка closure. Это не объявление завершения всего плана.
> [Научная матрица](FinalScientificMatrixCredit-20261205.ru.md),
> [реестр свойств](Stage01Accepted-20261205.ru.md),
> [миграция](Stage09Accepted-20261205.ru.md) и
> [финальные DOCX](AlgorithmReportsV7Accepted-20261205.ru.md) уже имеют
> отдельную приёмку. Новых научных расчётов эта сверка не создаёт.
>
> Ниже — накопительные датированные записи. Старые «ещё не реализовано»,
> «выполняется» и таблицы частичной готовности относятся к своим снимкам;
> они не заменяют текущую ведомость. Исторические результаты сохранены.

Актуализация05.12, следующий срез: [полный первичный архив трёх Rs Train принят](Base12RsThreeOriginalTrainArchiveAccepted-20261205.ru.md).
Все3048 исходных файлов сохранены на4-ТБ M40 и независимо восстановлены
на .4, выполнены три production-аудита и проверены84 привязки runtime.
66,3МБ сжатых данных находятся вне Git. Исходы обучения и прежние Test
не изменились; нового расчёта модели не было. Архивные задания закрыты.
Остаются итоговая requirement-to-evidence приёмка, содержательная/
библиографическая проверка обоих DOCX и заключительная интеграция плана.

Актуализация05.12, текущая приёмка: [scalar-путь neuron mode1 проверен на текущем SDK](NeuronBuildModeCoverageAccepted-20261205.ru.md):
4/4 Native, восемь независимых JSON/CSV-проб, четыре semantic model hash,
все28 runtime-файлов. Исходные A3 29/29 на каждом сервере прочитаны
и зачтены в своих версиях. [Шесть исходных Ns Train также уже независимо проверены](Base12NsOriginalTrainEvidenceAccepted-20261205.ru.md):
6158 файлов, шесть production-аудитов и общий SDK; старое ожидание закрыто.
Научные исходы и критерии не изменены. Все известные задания этого среза
закрыты; новые расчёты модели для архивного зачёта не запускались.
Полный план остаётся открытым; прежние датированные срезы ниже —история.

Актуализация05.12,04:30UTC: [полный этап9 принят](Stage09Accepted-20261205.ru.md):
финальный manifest467 прошёл фактический CLI на .4 и после независимого
восстановления на M40; исправлены55 исторических ссылок и230 retrieval revisions.
Classic/Ns/Fast3 подтвердил порог на восьми полных пробах:1 TP/2 FP/5 TN,
единственный целевой выход через2мс после последнего импульса. Отдельный
frozen Test выполняется. [Подробности](FinalClassicNsFast3InterruptedExport-20261205.ru.md).
[Архив неудачного20кГц опыта Windows .8 сохранён и проверен на M40](Windows8TwentyKRetainedSourceArchive-20261205.ru.md).
Полный план остаётся открытым; сведения ниже относятся к своим датированным срезам.

Актуализация05.12, предыдущий срез: [приняты467 точных записей миграции,
16 прямых component cases и внешние первичные архивы](Final467ScriptRetirementServerAcceptance-20261205.ru.md).
Независимо восстановлены оба новых комплекта; повторная production CLI-проверка
467 прошла на .12. Глобальная source-классификация общих кандидатов завершена
в указанном снимке, но общий этап9 ещё требует проверки актуального CLI/docs.
[Последний Classic/Ns/Fast3 остановлен по Native wall limit; сохранённая модель
успешно импортирована, baseline8 завершён; выполняются confirmation8/Test8](FinalClassicNsFast3InterruptedExport-20261205.ru.md).
Все десять процессов нового холодного блока закрыты; последнему не приписаны
завершённая история, исходный runtime capture или сходимость.
Все1619 доступных файлов последнего исходного Train сохранены во внешнем
архиве и независимо восстановлены на .4. Исходный timeout остаётся отказом.
[Принята визуальная проверка Branch/Rs/LT исходной структуры](FinalBranchRsAdditionalLTInitialVisualAcceptance-20261205.ru.md):
1 TP/6 FP/1 TN, целевой выход на387мс раньше последнего импульса.
[Принятый снимок467 объединён через --no-ff и опубликован; пять Linux Root
Git-баз синхронизированы без смены HEAD/index](ScriptMigration467RootIntegrationAndWorkerRefs-20261205.json).

Актуализация05.12: [новый Branch/Ns/Fast3 даёт1 TP/2 FP/5 TN с единственным
целевым выходом через3мс после последнего импульса](FinalBranchNsFast3ScientificResult-20261205.ru.md).
Независимо восстановлены2653 первичных файла и пересчитаны24 наблюдения;
построены48 наборов временных рисунков, просмотрены пять выбранных PNG.
Train остановлен по бюджету, Exact и independent holdout не подтверждены.
[Пакет миграции463 и принятые научные изменения объединены через --no-ff
в Bin и корне; develop/dendr_timelearner опубликованы, ссылки десяти Linux
Git-баз синхронизированы без смены рабочих деревьев](ScriptMigration463RootIntegrationAndWorkerRefs-20261205.json).
Windows .8/.14 переданы другому исследованию. Полный план остаётся открытым;
итоговый реестр параметров, новые DOCX и остаток научной/архивной приёмки
ещё не закрыты. Более поздняя классификация скриптов приведена выше.

Актуализация03.12: [приняты все16 конечных контрактов алгоритмов и lifecycle](AlgorithmLifecycleAccepted-20261203.ru.md).
L8 закрыт реальным импортом, baseline8, confirmation8, Test8 и независимым
чтением1749 файлов; исходные OOM и неполный capture остаются отрицательными.
Приняты также160 наборов временных рисунков для80 реакций; адресная правка
масштаба LT не меняла модель, порог или классификацию.
[Точные данные и визуальная проверка](Actual80IndependentReadersAndFigures-20261203.json).
Зачтены десять настоящих оценок нового блока торможения. Последний
положительный Branch/Ns/SegEI даёт1 TP/2 FP/5 TN с ранним целевым выходом
253мс; новые Branch/Rs/SegEI и Branch/Ns/PSI/Both остаются NonSeparable.
[Результаты и ограничения](InhibitionSegEIAndPSIProgress-20261203.ru.md).
На .12 отдельно завершён Test сохранённой Classic/Rs/Both-модели:
NonSeparable,0 TP/0 FP/1 FN/7 TN. [Квитанция](Jump12ClassicRsBothRecognition-20261203.json).
Следующий Classic/Rs/NextSeg дал1 TP/2 FP/5 TN с единственным целевым
выходом через9,5мс после последнего импульса. [Результат](ClassicRsNextSegScientificResult-20261203.ru.md).
Полный план0–12 не закрыт. [Поддерживаемая ведомость остатка](FiniteCompletionExecution-20261203.ru.md)
отделяет научную матрицу, реестр, скрипты, DOCX и интеграцию от принятой
проверки механизмов. Ниже сохранены датированные срезы; их прежние слова
«работает», «ожидается» и «L8 открыт» относятся к моменту соответствующей записи.

# Карта реализации TimeLearner

02.12 пользователь принял [конечный порядок приёмки](CompletionBoundaryProposal-20261202.ru.md):
сначала зачёт существующих доказательств, затем точный список пробелов,
адресные исправления/проверки, итоговая научная матрица, отчёты и интеграция.
Все требования исходного плана сохранены. Новые задачи должны иметь
конкретный незакрытый контракт, наблюдаемый дефект или значимое изменение.

Предметная сверка02.12: [15 механизмов зачтены по118 записям assertions
110 различных cases; приняты15 адресных проверок, остаётся установленный
DATA4 fault-пробел](ReviewedContractCoverage-20261202.ru.md).
Длинный Classic/Rs16 имеет опубликованную галерею256 рисунков;
Ns balanced-short16 на .4 допущен после36/36 проверок источника.
Общие этапы и цель этим не объявляются завершёнными.

Текущий terminal .8: [20k Train завершился с bad allocation](ClassicRs20kAllocationFailure-20261202.json),
без конечной модели;156 проб сохранены, классификация не выполнена.
Это прежний SDK без DATA4 physical-first; автоматического повтора нет.
Новый DATA4 Train на .12 и Ns balanced-short16 на .4 продолжаются.

На .8 адресный набор роста/переноса/clipping/retarget завершён15/15,
на .14 закрытая сборка R6 независимо проверена и прошла18/18 Native
и5/5 Python corpus cases. Исходные отказы подготовки сохранены.
Новые первичные комплекты пока ждут внешней архивации.
[Конечная декларация и фактический результат](FiniteRemainingNativeChecks-20261202.ru.md).

Сводка02.12,вечер: [весь план по этапам, принятые результаты и семь
конкретных следующих действий](PlanStatus-20261202-evening.ru.md).
В том срезе продолжались два Train; последующий отказ .8 указан выше.
Ns32-галерея512 рисунков опубликована, длинный Classic/Rs16 независимо
проверен. Первоначальная Windows R6 сборка не была принята из-за
`descendants_remaining`, несмотря на returncode0; последующая отдельная
приёмка приведена выше.
Этап0 принят, полные этапы1–12 остаются частичными.

Последующее подтверждение02.12: DATA4 R6 прошёл18/18 Native cases и5/5
Python-проверок реального корпуса; [область адресной приёмки](PhysicalSnapshotBeforeHistory-20261202.ru.md).
Независимый читатель длинного Rs-блока также подтвердил все128 наблюдений.
Архивы и компактные ссылки опубликованы; [научная сводка](ScientificProgress-20261202-afternoon.ru.md).
Большой Console/Live fault-путь и полная режимная матрица остаются открытыми.
Прежние датированные срезы ниже сохраняются; исходные этапы1–12 ещё частичны.

Актуализация02.12,17:55 МСК: [независимо подтверждены256 наблюдений
Classic/Ns и ранние целевые выходы короткого потока](ClassicNs32IndependentReader-20261202.ru.md).
Закрыт и архивирован длинный16-блок Classic/Rs; его независимый читатель
работает отдельно. В DATA4 Native-проверке16/18 cases прошли, два C0
отказали на неверно подготовленной границе редактирования; исправление
фикстуры ещё проверяется. Этап0 остаётся единственным полностью принятым,
этапы1–12 частичны. [Текущая научная сводка](ScientificProgress-20261202-afternoon.ru.md).

Актуализация02.12,16:15 МСК: новая Classic/Ns-модель после403 проб
и полного аудита дала1 TP/2 FP/0 FN/5 TN при подтверждённом пороге и
в отдельном frozen Test. Исход Train —`budget_exhausted`; Same-Matrix
не является independent holdout. Primary-архив, независимый читатель и
графики этой новой серии ещё ожидаются.
[Научный результат и ограничения](ScientificProgress-20261202-afternoon.ru.md).

В рамках этапа5 реализовано отдельное сохранение физической DATA до
дорогого экспорта истории для обоих learner и Console/Live. На .12
компилятор проверил пять настоящих translation units; полная сборка и
10 Native cases ещё не завершены. Само сохранение DATA не выдаёт
сертификат, checkpoint или завершённый execution.
[Реализация и текущая серверная приёмка](PhysicalSnapshotBeforeHistory-20261202.ru.md).
Полностью принятым остаётся этап0; этапы1–12 частичны.
Дополнения ниже описывают свои датированные снимки, включая прежние
состояния процессов; они не заменяют эту актуализацию.

Уточнение01.12, около20:16 МСК: [все шесть машин снова заняты научными
опытами; семь Console и новые проверенные входы](GoalProgress-20261201-WindowsScientificCohorts.json).
На .14 работает холодный Rs cap32 с прежними физикой/целью/допусками;
реальный начальный граф равен прежнему Linux-графу,4/4 декларационных
проверки и четыре Native-пробы готовы. На .8 два реально импортированных
Branch/Ns-состояния параллельно проходят Same-Matrix baseline, за ним
предусмотрены подтверждение и отдельный Test. Исходные Train не повторялись.
Это ещё выполняемые опыты, не приёмка всех осей и исходных этапов1–12.
Срез Rs-матриц около19:51: Classic7/32, Branch22/32; у Branch в двух
коротких непрерывных случаях обнаружен ранний выход до последнего импульса,
хотя foil FP=0. [Текущие результаты и временное ограничение](CurrentStatus-20261201.ru.md).
Числа ниже относятся к более ранним срезам.

Проверка общего статуса01.12: [готовые части, остатки всех этапов и прогноз](PlanProgressReview-20261201.ru.md).
Последние завершённые условия: Classic/Rs4/32, Branch/Rs10/32,
Classic/Ns1/32; сводки проверяют каждую строку и фактические времена
выходов. На всех шести машинах подтверждены живые Native-процессы.
Формальная приёмка этапов1–12 остаётся частичной; отдельный положительный
Test не закрывает алгоритмическую, режимную и общую интеграционную матрицы.

Срез 01.12, около 12:48 UTC: [новые результаты и действующие расчёты](CurrentStatus-20261201.ru.md).
Новые Classic/Rs и Branch/Rs дали по 1 TP / 0 FP / 0 FN / 7 TN
на исходной матрице и на семи дополнительных отрицательных паттернах
с повторной целью. У Classic все 24 исходные реакции независимо
восстановлены и пересчитаны; у Branch все 24 реакции тоже повторно проверены,
графики готовы.
Его исходный Train остаётся неизвестным после внешнего timeout.
Дополнительные наборы опубликованы; все 16 реакций повторно проанализированы,
набор Branch независимо восстановлен, графики готовы. Полный визуальный
контроль ещё открыт. Для каждой Rs-модели назначены 32 условия порядка,
интервала и сброса; [проверки контроллера и точные источники](GoalProgress-20261201-FrozenCadence32.json).
Старые отрицательные результаты сохраняются. На .8 продолжается
второй Branch/Ns после invalid_observation первого. На Elder выполняются
сбалансированные порядки. Это не приёмка всех этапов1–12.
Завершён отдельный Test Classic/Ns C=0,25 нФ: 1 TP, 2 FP, 0 FN и 5 TN;
целевая реакция через 2,5 мс после последнего входа, ранних выходов нет.
Все 48 наблюдений двух Ns-профилей опубликованы; независимый читатель
и полная галерея ещё нужны. [Первичные ссылки и серверная проверка
генератора LT-графиков 5/5](GoalProgress-20261201-ClassicNs-And-LT.json).
Сохранённые ниже дополнения описывают свои моменты проверки.

Дополнение01.12,01:41UTC: для двух сохранённых Classic/Rs-состояний
[закрыт прямой просмотр Soma/LT всех16 Test-проб](ElderClassicRsSavedPairRecognition-20261130.ru.md).
Проверены эффективные дочерние параметры и фактическое правило
предложения порога; подготовлен общий для будущих описаний
[математический исходник](AlgorithmDescriptions/ScientificResultsUpdate-20261201.ru.md).
Исправлена только ещё не начавшаяся подготовка сбалансированного опыта:
полный68,46МБ fixture вынесен в отдельный резерв disk2tb; Native runtime
и текущие опыты не менялись. [Подробности](GoalProgress-20261201-VisualReview-BalancedPreparation.json).
Этап0 принят; этапы1–12 остаются частичными, gate нового протокола ожидается.

Дополнение01.12, около00:52UTC: [Classic/Rs:32 новых наблюдения и явное разделение позиции/предшественника](ClassicRsPositionsAndBalancedPredecessors-20261201.ru.md).
Первый новый reset-контроль завершён; остальные выполняются. Объявлены
полный архив88 наблюдений и фактические диагностические Test после аудитов
двух Classic-пар. Новый балансирующий модуль пока ожидает серверной проверки.
Это не завершение матрицы и не новый выпуск DOCX.

Дополнение01.12: [две ёмкости Branch/Rs и полная проверка архивов](BranchRsCapacityPairAndMetadataRecovery-20261201.ru.md)
и [причина остановки Classic/Rs, сопоставимые сбросы](ClassicRsStopAndMatchedResetFollowup-20261201.ru.md).
Сохранены диагностические отрицательные результаты, запущен расширенный
поиск Branch/Rs; прежние расчёты продолжаются. Полностью принят этап0,
этапы1–12 остаются частичными. Следующий абзац описывает срез30.11.

Актуальная сводка: [30 ноября 2026](CurrentStatus-20261130.ru.md).
Последний дополнительный блок: [Classic/Rs: четвёртый импульс](ClassicRsFourthResetResults-20261130.ru.md)
проверен у двух моделей в обоих порядках; [новые холодные сравнения](RsSearchBudgetAndColdFollowup-20261130.ru.md)
обходов и C-On/C-Off выполняются на .14, .8 и .12. Это отдельные условия,
они не изменяют число случаев исторического снимка ближайшего блока ниже.
В указанном блоке из 12 условий завершены 12 обучений, 12 полных аудитов
и подтверждения порога с отдельным Test всех 12 фактически перенесённых
моделей. Это диагностические результаты остановленных состояний;
выполнение всех допусков обучения ими не доказано. Новые сравнения
обхода и C-On/C-Off учитываются отдельно от этих 12 условий.
[Ведомость условий](MatchedNormalizationMatrix-20261130.ru.md) сохраняет
отрицательные исходы и ещё не выполненные случаи. Classic Ns/Gen дал
1 TP / 3 FP / 4 TN, но целевой выход досрочен на 226,5 мс.
Принят дополнительный блок PostTune: 4/4 нативных проверки и независимый
анализ 48 транзакций на другом компьютере; [граница приёмки](PostTuneNativeModeAcceptance-20261130.ru.md).
Полностью принят этап 0; этапы 1–12 остаются частичными.

Историческая сводка [26 ноября 2026](CurrentStatus-20261126.ru.md):
Новая сетка Classic cap24 принята с TP1/FP1/TN25 и54 просмотренными PNG.
При цели последней длинная пара со сбросом и без него дала TP1/FP1/TN6;
все8 полных откликов совпали в пределах10⁻¹². Исправленный циклический
контроллер прошёл237 адресных нативных проверок; его новый холодный Train
на M40 ещё идёт. [Принятые данные, живые задачи и полный остаток](CurrentStatus-20261126.ru.md).
Ниже сохранены записи предшествующих снимков.
Новый направленный контроль фиксированной Branch-модели завершён:
TP1 FP0 FN0 TN7, все16 временных PNG просмотрены; [результат и ограничения](BranchThirdPulseSensitivityResults-20261125.ru.md).
Следующие датированные записи сохраняют состояния своих снимков.
Сопоставимый измеренный поиск числа синапсов Branch уменьшил лучшие
амплитудные ошибки примерно в5–11раз, но остановился по бюджету вне
исходных допусков. Новая модель дала TP1/FP2/FN0/TN5 на исходной восьмёрке
и TP1/FP1/FN0/TN25 на новой сетке. Улучшение амплитудного поиска не означает
улучшения классификации. [Распознавание и полный перенос](MeasuredCountBranchRecognitionResults-20261123.ru.md),
[новые отвлекающие паттерны](MeasuredCountBranchNewFoilsResults-20261123.ru.md).
На той же модели завершены14 условий разных предшественников: после №5
и №7 без сброса появляется дополнительный выход до последнего импульса
цели. Все13 сравнений одинаковых условий дали нулевую разность сигналов.
[Результат,28 наблюдений и56 просмотренных PNG](BranchCountPredecessorResults-20261123.ru.md).
Для Classic завершены128 наблюдений: обе политики, все8 положений цели,
везде TP1/FP1/FN0/TN6. Во всех семи непервых положениях без сброса есть
дополнительный выход до последнего входа; оконный критерий этого не выявляет.
[Фактические события и границы](ClassicCountContinuousCadenceResults-20261123.ru.md).
Исходная пара16 полностью архивирована; все155 файлов восстановлены,
все32 PNG просмотрены. Архив и галерея остальных112 ещё требуются.
[Пороговый LT-сигнал проверен отдельно](ClassicLTDecisionPotentialReadback-20261123.ru.md).
[Серия разных предшественников Classic](ClassicPredecessorExperimentDesign-20261123.ru.md)
уже выполняется:14 проверок пройдены, первые3/14 условий закрыты. За ней
ждёт контроль первого окна2с. Новый Classic Train на Elder и холодный
Branch Train с двумя проходами на Windows продолжаются.
Галерея всех 64 frozen-order проб опубликована; [квитанция](FrozenOrderTemporalGalleryPublication-20261117.json).
Пятая редакция [описаний Classic и Branch в DOCX](AlgorithmDescriptions/README.ru.md) опубликована25.11:
81/74 страницы, проверены содержание и применимые требования ГОСТ;
все155 изображений страниц проверены,288 файлов независимо восстановлены.
Четвёртая редакция от20.11 сохранена; тяжёлые файлы во внешнем архиве M40.
[Правила](ScientificReportRules.ru.md) включают ГОСТ для будущих выпусков;
готовую четвёртую редакцию ради этого требования переделывать не нужно.
Полностью принят этап 0; этапы 1–12 остаются частичными.
Далее сохранены датированные записи развития реализации. Их состояния
«выполняется» и «ожидается» относятся к указанному времени; текущий статус
определяется связанной выше сводкой и фактическими квитанциями заданий.

>16.11: [исправлена предварительная проверка C-режима fixed-physics опытов](FixedPhysicsModePreflight-20261116.ru.md), M40 6/6 и независимая проверка всех архивных members на Elder. Общий C-search declaration API и C0-history сохранены. Elder A1 отказал до тестов из-за занятого единственного слота; второй запуск отложен. Это исправление script preflight, без новой научной классификации и без закрытия исходных этапов1–12.

> 16.11,18:56UTC: [полный native Test по порядкам принят](FastN1FrozenOrderScientificReport-20261116.ru.md):64/64 observations, target во всех8 положениях, каждый порядок TP1/FP1/FN0/TN6; всегда отвечает phasea-row-4. Baseline waveform max difference0.0 к M40. Все native/controller/collector закрыты, primary41.66MB и provenance опубликованы. Это одна stopped-модель в reset-per-trial, не независимые Train или continuous robustness. Галерея64 ещё не принята. На M40 отдельно выполняется проверка batch model audit; новое обучение после OOM не запускалось.

> 16.11,18:42UTC: [новый cold groupwall600 завершился технической ошибкой](FastN1GroupWall600OOM-20261116.ru.md): native SIGKILL/oom-kill при4 GiB, итоговая модель и scalar summary не записаны. Все759 raw JSON/CSV пар сохранены;758 packet flags complete/valid,1 incomplete/invalid. Полный аварийный primary и provenance опубликованы во внешнем архиве; успех коллектора не означает успех обучения. Новый Train/Test не запущен. На Elder все64 native наблюдения записаны, оба native процесса закрыты; parent controller ещё проверяет данные. Принятый прежний Same-Matrix TP1/FP1/FN0/TN6 сохраняется. Полный план остаётся частичным.

> Актуальная приёмка16.11: [единая сводка](CurrentStatus-20261116.ru.md). [Новый terminal21600 actual Test](FastN1FullTrainingRecognitionScientificReport-20261116.ru.md) принят1/1: **TP1/FP1/FN0/TN6** при единственном заранее объявленном threshold0.054353792695896797; target через3мс после последнего входа. Все16 baseline/candidate окон полны/valid/frozen, процессы закрыты. [Primary58.74MB/1423members и report1287PNG опубликованы](FastN1FullTrainingThresholdScientificAcceptance-20261116.json);18 выбранных оригиналов всех8 паттернов просмотрены. Train остаётся budget_exhausted без общего сертификата, протокол Same-Matrix, order/ITI не проверены. Новый cold groupwall600 выполняется; [Elder current SDK принят154/154](ElderCurrentFastN1SdkAcceptance-20261116.json), все35 native groups закрыты; [Независимый новый threshold replay принят1/1](FastN1FullTrainingThresholdIndependentReplayAcceptance-20261116.json); [Elder actual baseline8 завершён](FastN1FullTrainingElderNativeRepeat-20261116.ru.md): TP1/FP1/FN0/TN6, все 4001 отсчётов каждого из8 откликов точно равны M40 (max difference0.0), native phase закрыта. Study56 ещё выполняется, полная приёмка64/публикация нового native primary не завершены. A1 ошибся orchestration kind и отказал до native проб; PID guard не ослаблялся. Только этап0 полностью закрыт,1–12 частичны; ниже исторические записи сохраняют своё время.

> 16.11: moderate recovery принят адресно и объединён в develop (root e8f7a53c6bca3a1d095ab2955f2a65c8f4a81e20, Pulse23d039e44f927eb8040473845d3c391270d9d15e). [Cold Train и48-видовая галерея](N1ModerateRecoveryScientificReport-20261116.ru.md) завершены; ambiguous input1 сохраняется, сертификата нет. [Frozen diagnostic8](N1ModerateFrozenDiagnosticAcceptance-20261116.json) принят: threshold100, TP0/FP0/FN1/TN7, модель неизменна. Один Same-Matrix порог проверяется отдельно. [PSI factor preflight принят](PresynapticStoragePreflightAcceptance-20261116.json), запущена matched cold Stock/PSI пара с прежними допусками и бюджетами; её научного итога пока нет. Все тяжёлые primary вне Git, полный план остаётся частичным.

> 16.11, обновление после завершения Stock: [актуальная сводка полного плана](CurrentStatus-20261116.ru.md). Новый same-condition cold Branch N1 на исправленной реализации завершён и принят CLI/DATA/physical;22 scalar measurements совпали с baseline,1 locally jointly-ready input2, сертификата нет. После изменения recovery модель остановилась по времени контрольной группы; terminal measurement неполная. Primary47.48MB сохранён во внешнем архиве M40, [Сравнительный временной отчёт32 PNG с SVG/PDF завершён](N1RecoveryScientificReport-20261116.ru.md),8 overview просмотрены. SDK147/147 и Elder109/109 до/после подтверждают адресную реализацию, а не сходимость.

> 15.11: [новая пара cold Branch N1 на исходном и C/4+fast storage-профилях завершена](FastProfilePhysicsScientificReport-20261115.ru.md). Оба production CLI/DATA/physical1/1 приняты, процессы закрыты. Исходный:22 scalar candidates,1 locally jointly-ready input2, затем ambiguous input1. Быстрый:16 candidates, timing-ready L121, амплитуда вне допуска, BudgetExhausted. Сертификатов нет; классификация этой пары не проверялась. [Отчёт28 временных видов готов](FastProfilePhysicsAcceptance-20261115.json),7 overview просмотрены, primary и галерея только в external M40 CAS. Исправлены профильная привязка окон и renderer reference_time; [следующий адресный алгоритмический вопрос — N1 rejected-search coverage](N1RejectedSearchCoverage-20261115.ru.md). Это частичная приёмка этапов4/7/11, не завершение исходного плана.

> Текущий подэтап15.11: [сравнительный cold Branch N0 Train завершён](N0RecoveryCoverageScientificReport-20261115.ru.md). Порядок после rejected-window действительно изменился28..32→28,100,64,46,82 при тех же настройках; все5 input1 observations ambiguous, certificate=null. Первые13 scalar measurements совпали. Production CLI/DATA/physical1/1, read-only report1/1 и SDK142/142 приняты с закрытием процессов. [16 временных видов](N0RecoveryCoverageTemporalReport-20261115.json),4 overview просмотрены. Primary и галерея сохранены во внешнем архиве M40, в Git только проверяемые ссылки. Новый8-pattern Test не выполнялся; полный план остаётся частичным.

> 15.11.2026: [Branch N0 measured-length search](N0BranchLengthScientificReport-20261115.ru.md) принят адресно (kernel6/6 на M40/Elder, native SDK105/105). Первый timing-ready кандидат25→7, но лучший amplitude residual прежний4.53× tolerance; Train не сошёлся. Все32 frozen native probes двух остановленных моделей выполнены: при100 молчание, при0.0117 TP1/FP7/FN0/TN0 и ранние target spikes у обеих; исправлена ошибка вложенного source_solo в Python-оболочке, read-only перепроверка завершена1/1, построен [полный отчёт32 проб](N0BranchLengthFrozenReport-20261115.json) с1995 оригинальными PNG и native zoom. [Читаемые positive/LT масштабы](N0BranchLengthPositiveReport-20261115.json) для всех16 низкопороговых проб также завершены1/1; просмотрены8 выбранных дополнительных изображений. Исходные ошибочные wrapper receipts сохранены. [Exploratory local-budget12](N0LocalBudget12ScientificReport-20261115.ru.md) завершён1/1/DATA/physical: после свежего inexact best действительно запрошен input1, но L28..32 ambiguous; certificate=null. Его12 графиков построены,3 overview просмотрены. Все primary и полные галереи вне Git на M40; [проверяемые refs](N0BranchLengthFrozenPrimary-20261115.json). Это уточнение этапов7/11, а не полная приёмка этапов1–12.

> 15.11.2026: origin очищен атомарно: 1 204 затронутые ветки и согласованный тег; 46 остальных публичных ссылок сохранены. Полная проекция проверена: 14 106 commits / 31 448 refs. Локальные копии и обе Windows-машины прошли переключение и очистку; M40 и Elder также приняты: все 1 362 явно учтённых root stores и 1 621 индекс проверены. Последний ненужный временный каталог удалён пользователем, отсутствие подтверждено; техническая миграция завершена; [область и квитанции](RootHistoryCleanup-2026-11-15.ru.md). Это техническая миграция без нового Train/Test и без изменения научных verdict.

> Действующая политика с 14.11.2026: тяжёлые результаты и полные галереи хранятся в [архиве M40](ExternalExperimentArchive.ru.md), в Git — код, настройки, компактные метаданные и проверяемые `*.archive.json`. Указания ниже о сохранении primary/изображений непосредственно в Git описывают прежний снимок и больше не применяются к новым публикациям. Исходные научные наблюдения и контрольные суммы пакетов сохраняются.

# Состояние реализации TimeLearner — 16.11.2026

[Весь новый Classic cold4 primary независимо восстановлен и проанализирован на Elder](ValidationPlans/ElderClassicCold4PrimaryReplayA2-20261114/RESULT.ru.md):1/1 PASS,910 logical members, corrupted-extracted-CSV refusal.14 measured candidates/0 jointly-ready и invalid_observation сохранены; нового нейронного исполнения нет.

[Отдельный N0-контроль](StockNormalizationControl.ru.md):11/11 declaration regressions приняты на M40 и Elder; оба native cold preflight Classic/Branch приняты1/1 на прежнем SDK. [Classic N0 завершён, полный DATA/physical1/1 принят](ValidationPlans/M40StockN0ClassicTrainA1-20261114/RESULT.ru.md):13 measured candidates/0 timing-ready, invalid_observation/ambiguous; Ns>1 не применён, certificate=null. [Branch N0 завершён, полный аудит1/1 принят](ValidationPlans/M40StockN0BranchTrainA1-20261114/RESULT.ru.md):budget_exhausted,42 candidates/9 timing-ready/0 jointly-ready, Ns1..5 измерены. Оба полных primary собраны (28.456/38.090MB), собственные графики ожидаются. [Classic fixed100 frozen8 завершён](ValidationPlans/M40StockN0ClassicFrozenA1-20261114/RESULT.ru.md): TP0/FP0/FN1/TN7, все8 complete/valid, модель неизменна; [собственный32-pair report готов](ClassicN0FrozenScientificReport-20261114.ru.md),11 выбранных оригинальных PNG просмотрены. Полный compact frozen primary сохранён во внешнем архиве M40; [Branch frozen8 завершён](ValidationPlans/M40StockN0BranchFrozenA1-20261114/RESULT.ru.md): TP0/FP0/FN1/TN7, модель/source graph неизменны; [собственный отчёт готов](BranchN0FrozenScientificReport-20261114.ru.md), все8 overview просмотрены; [ограничение N0 search gate подтверждено](N0GeometryNormalizationReview-20261114.ru.md), кандидат C++ исправления реализован (Pulse58c6e6d51c749a13a79498a681e14ea2fe353ed7), [Elder same-corpus kernel A4 принят](ValidationPlans/ElderN0GeometryABA4-20261114/RESULT.ru.md): baseline5 ожидаемых failures/candidate6/6 PASS, [независимый M40 kernel принят](ValidationPlans/M40N0GeometryABA1-20261114/RESULT.ru.md) с тем же исходом; [native SDK99/99 принят](ValidationPlans/M40N0GeometrySdkA1-20261114/RESULT.ru.md); [Matched-current-OS physical A/B A2 завершён](N0GeometryPhysicalScientificReport-20261114.ru.md): оба production1/1 приняты, оба native Train budget_exhausted,0 jointly-ready. Первые31 измеренных кандидата совпали; after исследует новые Ns и уменьшает лучший timing-ready amplitude residual примерно6.80×, но он всё ещё4.53× выше допуска. [Реальный Classic N0 fixed-threshold опыт завершён](ClassicN0ThresholdScientificReport-20261114.ru.md):TP1/FP4/FN0/TN3, target0.503с после последнего входа0.49с; stopped-model Same-Matrix, не завершённое обучение. [Его отчёт с графиками всех8 паттернов готов](ClassicN0ThresholdScientificReport-20261114.ru.md):27 исходных PNG,11 Soma positive-Y details и8 исправленных LT companions A2 просмотрены; [A2 принят1/1](ValidationPlans/M40StockN0ClassicThresholdPositiveReportA2-20261114/RESULT.ru.md). [Собственные A/B Train waveforms также готовы](ValidationPlans/M40N0GeometryTrainingReportA1-20261114/RESULT.ru.md). Вся матрица не принята.

Полностью принят исходный этап0. Этапы1–12 частичны: адресные проверки и реальные эксперименты существуют, но полная обязательная матрица и завершение миграции не приняты. Научный результат8/8 не является условием завершения; количество инженерных PASS не доказывает работу классификатора. Источники требований: [утверждённый план](RefactoringPlan.ru.md), [исходный аудит](PlanCompletionAudit-2026-10-25.ru.md).

## Последний завершённый Train и текущее задание

[Холодный Classic N4/N1 recovery4 завершён](ValidationPlans/M40N1CoupledClassicCold4A1-20261114/RESULT.ru.md): production1/1/DATA/physical audit приняты, native/outer закрыты.14 measured candidates,0 jointly-ready, затем5 ambiguous input0 на L54/52/50/48/45; certificate=null, классификация не оценивалась. Это не same-budget сравнение с прежним Classic recovery16. [Весь compact primary29.285MB сохранён во внешнем архиве M40](ValidationPlans/M40N1CoupledClassicPrimaryA1-20261114/RESULT.ru.md), [научный отчёт готов:12 просмотренных overview всех4 soma выбранных групп](ClassicCoupledCold4ScientificReport-20261114.ru.md); нового Train/Test/threshold tuning нет.

[Cold Branch N4/N1 coupled-search](ValidationPlans/M40N1CoupledBranchTrainA1-20261113/RESULT.ru.md) завершён: production1/1 PASS, native/outer closed. Один реально измеренный кандидат input2 одновременно удовлетворяет timing/amplitude допускам; следующий input1 дал5 ambiguous rejections. Итог invalid_observation, certificate=null, all-input verification отсутствует. Это локальный прогресс относительно прежних0 jointly-ready, не работа всей модели/классификатора.

Source SDK root74e5d206d4b619fcf81f77f11b54ebec7b8f0f6e/Pulse7c6c94785af0c83104d348bb3b733ed1f149c8a8, runtime105ccc46bf2d23aa093ee6ec5fb088d9f33faa8e572f8191869f8cc279377a8a. Actual job/initial bytes равны baseline; scientific limits не изменены. SDK A4[93/93](ValidationPlans/M40N1CoupledSdkA4-20261113/RESULT.ru.md) принята адресно; A1/A2/A3 failures сохранены. Этапы1–12 остаются частичными.

[Научный отчёт](N1CoupledScientificReport-20261113.ru.md) готов: read-only report1/1 PASS, все4 original PNG с actual input overlays просмотрены. Full primary24.11MB сохранён во внешнем архиве M40. Frozen diagnostic8pattern evaluation фактического terminal state принят1/1: полные8observations, модель неизменна, TP0/FP0/FN1/TN7 при100. [Реальный fixed Same-Matrix threshold опыт завершён](BranchCoupledThresholdScientificReport-20261114.ru.md): TP1/FP5/FN0/TN2, target0.262s раньше последнего входа0.49s. Все16 observations complete/valid, models frozen;32 selected temporal originals просмотрены. Это плохая разделимость остановленного состояния, не завершённое обучение. Полный primary69.875324MB сохранён; независимый restore нового архива открыт.

## Последние научные результаты

| Результат | Что подтверждено | Ограничение |
|---|---|---|
|[Same-budget Branch N1 local turn](N1LocalTurnScientificReport-20261113.ru.md)|Train completed/valid, unit1/1;52 consumed candidates/55 domains/105 search probes. На[26,26,25,1] Rs86M и2.880071555M дают противоположные amplitude residuals при обоих timing-valid. Job/initial bytes совпадают с baseline; первые600 CSV равны. Четыре temporal originals с omission controls просмотрены.|BudgetExhausted, certificate=null;5 timing-ready,0 jointly-ready, поиск только input2. Классификация не измерялась. Последний unconsumed graph не становится лучшим кандидатом.|
|[Actual Classic fixed threshold](ActualThresholdScientificReport-20261113.ru.md)|Два completed/valid native runs,16 полных observations, модель неизменна. При фиксированном0.013048873000159292:TP1/FP2/FN0/TN5. Все8 LT overview, target zoom, target Soma1 и два выбранных details просмотрены.|Target0.2645s раньше последнего входа0.49s;3 из4 событий относятся к foils. Это Same-Matrix partial6/8 остановленной модели, не completed-pattern detection/завершённое обучение. Общий acquisition test FAILED при cleanup; исправление не делает исходный тест PASS.|
|[Branch shared-bank Rs](BranchSharedBankScientificReport-20261113.ru.md)|Matched replay86M и coherent bank21.5M при[27,27,27,1], общий Soma1 max0.005456576369859967→0.02235560254260882. Все3 выбранных waveform originals просмотрены.|Глобальный максимум не assigned-input certificate. Нет доказательства обучения либо классификации.|
|[L14→L15 и потеря assignment](L14L15AssignmentTransitionScientificReport-20261113.ru.md)|Реальные full/omission controls показывают4→3 вершины; [L22 Rs study](L22BurstResistanceScientificReport-20261113.ru.md) усиливает сигнал, но не восстанавливает отдельную вершину на четырёх Rs.|Не менять смысл закреплённого импульса ради положительного verdict.|
|[Исторический август](HistoricalAugustColdStart.ru.md), [order/ITI](HistoricalFrozenProtocolMatrixScientificReport-2026-11-07.ru.md)|Сохранены рабочие4/8–6/8 исходного протокола, cold/replay и отдельная frozen protocol matrix.|Современные отрицательные результаты не отменяют исходные визуальные наблюдения. Проверки одной frozen модели не доказывают универсальную устойчивость обучения.|

## Первичные данные и воспроизводимость

- [Branch local-turn whole primary44.21MB](ValidationPlans/M40N1LocalTurnPrimaryA1-20261113/RESULT.ru.md):2175 regular files+2 aliases, включая модели/summary/652 CSV и terminal partial material. Независимый restore этого нового пакета ещё не принят.
- [Прежний Branch full-domain44.06MB](ValidationPlans/M40BranchFullDomainPrimaryA1-20261113/RESULT.ru.md):[независимый Elder restore/audit1/1](ValidationPlans/ElderBranchFullDomainPrimaryReplayA2-20261113/RESULT.ru.md), corrupt extracted CSV отвергнут.
- [Branch Rs whole primary27.42MB](ValidationPlans/M40BranchSharedBankPrimaryA2-20261113/RESULT.ru.md):[restore2087regular files и3 DATA audits1/1](ValidationPlans/M40BranchSharedBankPrimaryReplayA1-20261113/RESULT.ru.md).
- [Threshold whole primary56.37MB](ValidationPlans/M40ThresholdPrimaryRecompressionA2-20261113/RESULT.ru.md):точное сохранение uncompressed tar,881-file production restore1/1,1931.572s; первичные size failures сохранены.

Размещение данных пересмотрено пользователем 14.11: primary/binary models и полные отчёты сохраняются во внешнем [архиве M40](ExternalExperimentArchive.ru.md), доступном по Samba. Git содержит код, настройки, небольшие метрики/manifests и references. Коррекция затронутой истории корня завершена; [проверки и границы](RootHistoryCleanup-2026-11-15.ru.md). Истории сабмодулей не переписывались. Raw receipts сохраняются побайтово; ns timestamps не проходят через binary64 JSON rewrite. Научные статусы и границы приёмки ниже не меняются от переноса данных.

## Проверенное состояние

| Область | Фактический результат и граница вывода |
|---|---|
| Предшествующий SDK полного Classic Train | Root92ad93cdf453967ac29108a9bbef5fd3905da59d / Pulsedfb9a98244f91b4f4029d8470465fd40116436ca. Свежие сборки и publication7: [M407/7](ValidationPlans/M40PublicationReceiptSdkA1-20261113/RESULT.ru.md), [Elder7/7](ValidationPlans/ElderPublicationReceiptSdkA1-20261113/RESULT.ru.md), процессы закрыты, reservations освобождены. Устранена повторная полная обработка пакета при публикации; [Большой native N4 export завершён в прежнем лимите](ValidationPlans/M40PublicationReceiptBudget16TrainA1-20261113/NATIVE_COMPLETED.ru.md); [Полный внешний DATA audit1/1 принят](ValidationPlans/M40PublicationReceiptBudget16TrainA1-20261113/RESULT.ru.md), whole group closed/lease released. |
| Finalization/DATA перед этим изменением | На Root929/Pulsedfb проверены52 исходных IDs: M40 explicit composition с сохранённым исходным отрицательным контролем; Elder52/52. Это scoped N2 lifecycle/export/frozen-path, не научная N4 сходимость. [M40](ValidationPlans/M40FinalizationRemaining23A1-20261112/RESULT.ru.md), [Elder](ValidationPlans/ElderFinalizationData52A1-20261112/RESULT.ru.md). |
| Stock N4 baseline | [8 actual cold probes](ValidationPlans/M40DataSdkCold8A1-20261112/RESULT.ru.md) complete/valid, физика и граф проверены, LTMembrane отсутствует. Это начальная характеристика, не результат обучения. |
| Предыдущий Classic N4 Train | [Native timeout2100.32s](ValidationPlans/M40DataSdkBudget16TrainA1-20261113/RESULT.ru.md), исходные state/summary сохранены; training=budget_exhausted,62 поисковые пробы/31 изменение, certificate=null. Полный compact primary51.30MB опубликован. Отсутствующий execution не достраивается по сохранённому состоянию. |
| Диагностика этого состояния | [8 полных frozen observations](ValidationPlans/M40Budget16FrozenDiagnostic8A1-20261113/RESULT.ru.md), completed/valid, unchanged model, TP0/FP0/FN1/TN7 при исходном threshold100. Target пропущен. Accuracy7/8 здесь означает только7 правильных молчаний foil. Калибровка не проводилась; работающая классификация не подтверждена. |
| Новый читаемый отчёт | [Восемь паттернов последнего сохранённого budget16 состояния](Budget16DiagnosticScientificReport-20261113.ru.md):32 pair, report2/2,14 просмотренных PNG; полная галерея1803 PNG/SVG/PDF остаётся M40 cache. |
| Более ранний читаемый N4 отчёт | [Classic и Branch:16 диагностических проб,19 просмотренных PNG](RecordedN4DiagnosticScientificReport-20261112.ru.md). Обе остановленные модели при threshold100 молчат. Compact primary28.1MB независимо повторно проанализирован на Elder; это другой снимок моделей. |
| Историческая научная опора | [Августовский cold Train→Test4/8–6/8](HistoricalAugustColdStart.ru.md), [saved-state order/ITI matrix](HistoricalFrozenProtocolMatrixScientificReport-2026-11-07.ru.md). Исходные визуальные наблюдения сохраняют силу для своего протокола; современные отрицательные результаты их не отменяют. |
| Компактное хранение | [Schema2:34/34 проверок M40](ValidationPlans/M40ContentReferencePrimaryA1-20261113/RESULT.ru.md),76.25→38.16MB для двух копий actual qz, byte-exact независимое восстановление. [Explicit384MiB original-model export/restore/rescore10/10 принят](ValidationPlans/M40DeclaredDiagnosticPrimaryA1-20261113/RESULT.ru.md):28 members/320.08MB в19.58MB XZ. [Независимый Elder replay1/1 принят](ValidationPlans/ElderBudget16CompactReplayA1-20261113/RESULT.ru.md), original M40 directories отсутствовали. |


## Приёмка по исходным этапам

| Этап | Подтверждено в ограниченной области | Что ещё требуется для полного этапа |
|---|---|---|
|0. Начальное объединение|Исходные merge commits/develop/gitlinks согласованы.|Новые этапы объединяются children-first через --no-ff после своей полной приёмки; текущая feature не объявлена завершённым develop-релизом.|
|1. Доказательства и параметры|Исторические anchors, реестры дефектов и режимов. [Текущий source-каталог](PropertySourceRefresh-20261201.ru.md):217 собственных деклараций и9 общих Rdk properties; из85 зарегистрированных setters83 прежние, два Delay уже рассмотрены.132 декларации не регистрируют setter.|Полная семантическая таблица всех свойств, aliases и owners; оставшиеся helpers/consumers и runtime/effective-factor matrix. Совпадение source slices не является runtime-приёмкой.|
|2. Сборки/runtime|Изолированные source/build/runtime, manifests, owned processes, сохранение и восстановление primary.|Полная build/resource/fault matrix и доступная Git closure всех принятых результатов. [Полный Elder publication7 corpus сохранён](ValidationPlans/ElderPublicationReceipt7PrimaryA1-20261113/RESULT.ru.md):498 members/1.83MB XZ. [Независимый M40 semantic replay принят1/1](ValidationPlans/M40Publication7SemanticReplayA3-20261114/RESULT.ru.md): все498 archived members, четыре package exports/оба wire bases/pre-source scopes, foreign-ledger и corrupted external CSV refusal; нового Console execution нет.|
|3. Наблюдения/scorer|Strict ID/completeness/finite checks, arbitrary dimensions, реальные frozen observations и versioned metrics.|Все применимые исторические adapters/режимы/профили, единый verdict по полной области; распространить единый verdict на оставшиеся режимы; large-model primary прошёл independent Elder replay1/1.|
|4. Lifecycle/storage|Реальные native fixtures, readback графа/порядка/динамики и boundary checks.|Полная fresh/reuse/Copy/Load/Build/growth/heterogeneous physics и compatibility matrix. Не считать Alloc/Copy checkpoint динамики.|
|5. Export/import|Completed/stopped state, storage/graph archive, boundary continuation, fresh destination controls.|Остальные варианты физики/связей, сохранность индивидуальных Rs/C и independent corpus replay. Mid-probe resume не обещается.|
|6. Общий контроллер|Общий native service, configured controller, Classic/Branch adapters.|Оставшийся общий срез, legacy/V2 A/B, дублирующиеся hooks и отдельная multirate verification.|
|7. Алгоритмы|Measured bounded L/Ns/Rs search, N0 repeats, final verification, explicit invalid/budget outcomes. [Причины остановки Rs](ClassicRsSearchLimits-20261201.ru.md) и [Ns](ClassicNsSearchLimits-20261201.ru.md) сопоставлены с реальными остатками и ревизиями.|Полная bounds/quantization/nonmonotonicity/invalid-probe/physics/reset matrix, приёмка bounded C-search, оставшийся разбор stock measurement/search. Расширенный Rs-поиск ещё не выполнен. C-trim по умолчанию Off.|
|8. Recognition/PostTune/calibration|Versioned solo/recognition, transactions, measured threshold confirmation и scoped frozen controls.|Все реализованные PostTune/inhibition/reset modes, commit/rollback/interruption, independent frozen evaluation. Старый Exact не переносится после преобразования.|
|9. Скрипты|Корневой пакет и CLI; текущий manifest362=358 retired+4 moved, complete=false. [Production357 и restored-last-path negative приняты на M40 и Elder](Migration357CliVerification.ru.md); прежние приёмки сохранены. [Последняя LTZ-копия удалена и локально проверена](LtzSpanCheckerRetirement-20261201.ru.md).|Серверная приёмка362; оставшиеся Bin analysis/matrix/shared tools и callers; общий scope review и фактическая полнота миграции. Не оставлять wrappers/копии на старых местах.|
|10. Запуск/provenance/publish|Owned groups, leases/budgets, fail-closed publisher, coordinator/ConditionSpec controls.|Полная effective-factor attestation и scheduler/cancel/recovery/publication fault matrix; declared binding не равен effective execution.|
|11. Научные проверки|Исторические replay/cold results; [12 условий нормализации/физики](MatchedNormalizationMatrix-20261130.ru.md); новые Rs-модели с1TP/0FP/0FN/7TN на исходной и дополнительной отрицательной восьмёрках. [Текущая проверка](CurrentStatus-20261201.ru.md) порядка/интервала/сброса ещё выполняется.|Завершить текущие серии и их primary/temporal приёмку; legacy/V2 A/B, оставшиеся сочетания режимов и физики, independent frozen matrix и полная карта отрицательных результатов.8/8 не обязательно.|
|12. Документация|Текущие сводки отделены от истории, исходные наблюдения сохраняются. Выпущена v5; воспроизведён датированный черновик v6. [V7](AlgorithmDescriptions/revision7/edition-inputs.json) находится в подготовке и DOCX ещё не собран.|Актуальная пара Classic/Branch с новыми результатами и полным просмотром страниц; сквозная сверка root/PulseLib/Bin/config/ClDesc/defaults, ссылок и интеграция принятых этапов.|


## Следующий научный шаг и ограничения

Same-budget cold Branch N4/N1 завершён: один measured jointly-ready input2, затем ambiguous input1; общая сходимость не принята. Frozen8 baseline подтвердил импорт полного terminal state и неизменность модели. Один заранее определённый Same-Matrix порог0.03578062022182049 проверен: TP1/FP5/FN0/TN2,32 выбранных графика просмотрены и опубликованы. Холодный Classic recovery4 на том же SDK завершён:14 measured candidates/0 jointly-ready, invalid_observation;12 обзорных графиков просмотрены. Повышения budget/tolerances нет. Exact требует свежей проверки всех входов. Sign bracket, local timing readiness, Done и завершённый процесс не заменяют это требование. BudgetExhausted/SearchUnresolved не доказывают PhysicalInfeasible.

Дальше остаются legacy/V2 A/B и полная физическая/режимная матрица, frozen order/ITI/reset и согласованные stage merges children-first через--no-ff. Полные открытые требования перечислены выше; этот научный шаг не подменяет их.

При Train используется максимум закреплённого импульса: настоящая слившаяся вершина неоднозначна; раздельная ранняя вершина с хвостовым влиянием допустима. При Test рассматривается полный отклик, причём ранний event до последнего входа выделяется отдельно. Порог подтверждается реальным прогоном.

Build/Calculate/Reset возвращают true; ошибки имеют специализированное состояние. Общая физика задаётся storage-образами и native lifecycle. C-trim Off по умолчанию. SeriesD не возобновляется автоматически. [Готовность и читаемые научные отчёты](ExperimentReadiness.ru.md).

Предыдущая сводка сохранена в Git commit87283983db82aa4df63306af5212a347076cc4f1 по тому же пути. Более ранние записи: [история до publication Train](ImplementationStatus-History-through-20261113-before-publication-train.ru.md). Старые слова «сейчас» относятся к своим снимкам, измерения и исходные outcomes не переписаны.


Дополнение30.11: [создание, перенос и рост дополнительных профилей](AdditionalStorageNativeAcceptance-20261130.ru.md)
проверены тремя экспортами, тремя импортами в свежие процессы и восемью
построениями Classic/Branch; независимое восстановление529 файлов прошло.
Это адресная приёмка хранения образов, без заявления полной сборки нового
SDK, исторической эквивалентности реакций или обучения новых профилей.
Обе Branch/Rs C-On/C-Off завершены по бюджету; для C-On объявлены перенос
и настоящий Same-Matrix Test после полного аудита. Этапы1–12 частичны.
