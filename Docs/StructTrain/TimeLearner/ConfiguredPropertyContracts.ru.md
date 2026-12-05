# Семантическая проверка новых свойств configured controller

Актуализация исходников05.12.2026

Шесть собственных configured-полей сверены по PulseLib70198e9:
[текущие declarations, setters и native/legacy Build delta](ConfiguredInheritedPropertyCurrentReconciliation-20261205.json).
Тела шести выбранных setter methods не изменились относительно03.12;
изменение двух ABuild находится после неизменного configured early path
и относится к принятому typed legacy failure/retry. Это source-сверка,
а не новая runtime-матрица или checkpoint конфигурации.

Актуализация H1: по PulseLib216167ea публичные заголовки обоих классов
не изменились относительно описанного aff4a110. Четыре изменённых C++ hunk
относятся к трём функциям формирования и применения native edit policy;
регистрация шести configured-свойств, их defaults и setters не менялись.
Объявленная solo-политика торможения сохраняется при дальнейших проверках,
а inspection recognition-состояния рассматривается отдельно.
[Точная source-сверка](H1PropertySourceReconciliation-20261203.json),
[адресная runtime-приёмка владельца](MixedInhibitionAccepted-20261203.ru.md).
Это не новая проверка всех217 свойств в runtime.

Актуализировано03.12.2026 по неизменяемым исходникам PulseLib
`aff4a110f98ed760cedb5aa772f797137981eb60` двух классов:
`NNeuronTimeLearner` и `NNeuronTimeLearnerBranch`. Исходный обзор выполнен
на `025d809f7b86cc79e18ddd711c6adc40e2396bf8`. Этот обзор
касается трёх свойств каждого класса. Он не закрывает review 211 записей
первоначального inventory и не заменяет их отдельную проверку. Code review
исходных записей теперь зафиксирован отдельно в
[LegacyControlPropertyContracts](LegacyControlPropertyContracts.ru.md) и
[TimingAndTargetPropertyContracts](TimingAndTargetPropertyContracts.ru.md) и
[PropertyReview.json](PropertyReview.json); code catalog теперь покрывает все
211 исходных записей, runtime/property matrix остаётся незавершённой.
Текущие декларации, регистрации, defaults и тела setters этих шести
свойств сохранены в [проверяемом срезе](ConfiguredPropertyReview-20261203.json).
Это проверка исходников и актуальности документации, а не новый runtime PASS.

| Свойство обоих классов | Тип, единицы, Default | Владелец и setter | Build/Calculate/Reset | Сохранение и ограничения |
|---|---|---|---|---|
| ControllerVersion | int, идентификатор версии, 1 | Setter принимает только1/2; при NativeTrainingOwned запрещает отличающееся значение. Принятое присваивание, в том числе равного значения, делает Ready=false | V2 Build подготавливает native declaration; запуск и измерение выполняются штатными before/after-children hooks. V1 без native ownership сохраняет legacy dispatch. Reset версию не переключает | ptPubParameter: XML/Copy и full learned-state package. Отсутствие поля оставляет default1; V1 также допускает явный native C++ API. Версия контроллера не равна версии JSON и не определяет наличие native модели |
| ControllerConfiguration | string, strict cold JSON schemas1–9, пустая строка | Декларация ModelSpec/protocol/search. Setter отвергает любое присваивание при активном Train; при marker=true и process-local declaration отвергает отличающееся значение. Принятое присваивание делает Ready=false | V2 Build проверяет конфигурацию и принятую декларацию. Marker=true без process-local declaration запрещает скрытую cold реконструкцию. BeforeCalculate не заменяет Build. Reset сохраняет декларацию и исходную цель | ptPubParameter: XML/Copy и полный пакет. Cold JSON не является checkpoint и не восстанавливает обученный граф сам по себе. Смена строки после принятия плана не является интерфейсом retarget; отклонённое присваивание не действует как фактор эксперимента |
| ConfiguredModelInitialized | bool, marker, false | Внутренний сохраняемый признак принятого cold/import состояния. Отдельного setter нет; production native пути задают его SetDataDirect | Marker=true при отсутствии process-local declaration блокирует cold реконструкцию и выставляет diagnostic; Build возвращает управление без скрытой перезаписи обученной модели. Reset не возвращает marker в false | ptPubParameter \| ptPubState: параметр необходим, поскольку Rdk Copy(false) вызывает Build до копирования state. XML/Copy без полного импорта намеренно остаются удержанными. Это не флаг сходимости, valid Train или научного PASS |

В обоих классах используются одинаковые validators и native service; различие
топологий задаётся явным branch аргументом. Ошибки V2 Build попадают в
`NativeModelEditFailure`/typed outcome; lifecycle bool не является протоколом ошибок.
Это не означает завершение всей матрицы параметров. Уже принятые lifecycle,
экспорт/import, retarget и алгоритмические проверки зачтены отдельно в
[A1–A8/L1–L8](ReviewedContractCoverage-20261202.ru.md); не назначать их
повторно только из-за старой записи «ещё требует проверки».

## Текущие hooks и декларации

По PulseLib456a5ab native frozen recognition, owned PostTune и live finalization
уже входят в Before/After-children dispatch; это не новый Calculate внутри
контроллера. Explicit Reset останавливает transient управление/фазы, сохраняет
обученную физику и публикует фактический rest-state после сброса детей.
[Актуальная граница live планов](NativeLiveFinalization.ru.md),
[Load/Reset](HotXmlReset.ru.md), [сверка исходного каталога](PropertySourceDrift.ru.md).

Текущий DecodeConfiguredNativeTraining поддерживает следующие схемы.
Они расширяют кодек декларации; наличие декодера само по себе не доказывает
приёмку любого сочетания физики и политик.

| Схема | Назначение и ограничения |
|---|---|
|1|Базовая декларация модели, проб и ограниченного поиска|
|2|Явные повторы Ns-кандидатов; decoder требует Ns-нормализацию и не менее двух повторов|
|3|Запись истории ёмкостей с объявленной maximum_relative_change|
|4|Объявленная capacitance_search вместе с обязательной историей ёмкостей|
|5|Оболочка над1–4 с advance_unassigned_burst; вложенная оболочка этого типа запрещена|
|6|Composite measurement над1–4|
|7|Candidate-window policy над1–4|
|8|Расширение7 с advance_rejected_candidate_window|
|9|Terminal selection над явно указанной базой1–8; рекурсивный terminal selection запрещён|

ControllerVersion1/2, cold schema1–9 и версия ModelSpec — разные оси.
Не определять поддержку по совпадающему номеру. Legacy SyncCapTrim и другие
старые поля не включают автоматически optional C в V2: требуется объявленная
policy с baseline, bounds и проверкой физики. Реальный охват On/Off принят
в A7; blanket-запись прежней редакции «C-trim неподдержан» устарела.

Изменение training target и замена cold конфигурации также различаются.
Typed retarget инвалидирует ссылки, историю и сертификаты в проверенном
охвате L7; это не разрешает менять принятую строку конфигурации на лету.
Если native путь требует нового плана, сохранить соответствующую диагностику.
Transient evaluation stimulus не меняет training target.

Отдельный NativeLiveFinalizationSpec/codec задаётся до Train; запрос PostTune
допускается только при соответствующей декларации. Проверки транзакций,
калибровки и frozen Test описаны в профильных документах; старое поле
AutoCalibrate не подменяет этот протокол. Reset сохраняет обученную физику,
но сбрасывает временное управление. Продолжение с завершённой границы
не означает поддержки checkpoint посреди физической пробы.

## Проверки и доказательность

Принятый configured подэтап: root
`cb9e035b390390746ada5caa2c500917b8884612`, по 14/14 configured tests на обоих
серверах. Источники и первичные артефакты:
[ConfiguredNativeController](ConfiguredNativeController.ru.md).

Адресные test names в `Test_PulseLib_NativeModelEditor.cpp`:

- `ConfiguredNativeTraining.ClassicN0/BranchN0/ClassicN1/BranchN1` — реальный запуск V2 через scheduler.
- `ClassicColdXmlStartsTheController` и `BranchColdXmlStartsTheController` — cold XML Load.
- `StrictCodecRejectsDuplicateUnknownAndCorruptFields` — strict schema.
- `MissingConfigurationAndLoadedMarkerFailWithoutColdReset` — отсутствие декларации/сохранённый marker.
- `ClassicXmlLoadDoesNotColdReset` и `BranchXmlLoadDoesNotColdReset`.
- `ClassicCopyWithoutStateDoesNotColdReset` и `BranchCopyWithoutStateDoesNotColdReset`.
- `ClassicCopyWithStateDoesNotColdReset` и `BranchCopyWithStateDoesNotColdReset`.

A7 root `4cc548656857bd97d927c16fdd070c7608e091f0` добавляет фактический full
learned-state перенос configured source (Classic N1, Branch N0). Это адресная
проверка сохранения декларации и frozen модели, а не полная matrix всех параметров.

Этот исторический14/14 набор не объявляется проверкой всех новых схем.
Поздние доказательства A7/A8/L5/L7 и последующее закрытие L8 учитываются по
[актуальной сверке](FiniteAlgorithmLifecycleRemainder-20261203.ru.md).
Остающиеся свойства, режимы и физические профили завершать по конечной
ведомости, сохраняя различие source review, runtime-приёмки и научного
результата. Marker разрешён для сохранения и совместимости; он не является
самостоятельным научным фактором или свидетельством успешного обучения.
