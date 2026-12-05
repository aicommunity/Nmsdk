# Текущий реестр свойств TimeLearner:05.12.2026

Итоговая [приёмка235 записей и привязок к A/L/H1](PropertyRequirementEvidenceAccepted-20261205.ru.md)
завершена отдельным проходом. Каталоги обоих learner и Rdk заново
построены из точных commits и совпали с исходными записями. Ниже
сохраняется состав и область предметного реестра; его source-only
ограничения не превращены в заявление о235 отдельных численных опытах.

Предметная сверка исходных211 записей завершена. Отдельно актуализированы
шесть configured-свойств и девять общих inherited-контрактов Rdk,
действующих для обоих learner. Итого217 собственных объявлений и18
унаследованных строк применения,235 эффективных записей. Это счётчик
контрактов, а не число новых опытов и не процент завершения всего плана.

Источник: PulseLib70198e9f477c8ca178d2d496da3ba71e240f6556,
Rdk33e9b664306b49ad93d2fd7886c249f1026407fa.
[Машиночитаемый реестр](CurrentPropertyLedger-20261205.json) соединяет
каждое имя с текущей декларацией, типом/flags, source-default mentions,
setter, семейным смыслом/единицами, lifecycle/сохранением, режимом/владельцем
и проверками. Исторический inventory не переписан под новый состав.

| Семейство | Исходных записей | Текущая предметная сверка |
|---|---:|---|
| Управление и reserved/no-op |16|[LegacyControl](LegacyControlPropertyCurrentReconciliation-20261205.json)|
| Диагностика и traces |38|[Diagnostic](DiagnosticPropertyCurrentReconciliation-20261205.json)|
| Нормализация и перемеры |34|[Normalization](NormalizationPropertyCurrentReconciliation-20261205.json)|
| Ёмкости, overrides, торможение |35|[Physics](PhysicsPropertyCurrentReconciliation-20261205.json)|
| Цель, геометрия, время |29|[TimingTarget](TimingTargetPropertyCurrentReconciliation-20261205.json)|
| Порог, PostTune, калибровка |44|[Calibration](CalibrationPropertyCurrentReconciliation-20261205.json)|
| Сбросы и журналирование |15|[ResetLogging](ResetLoggingPropertyCurrentReconciliation-20261205.json)|
| Configured, дополнительно |6|[Configured](ConfiguredInheritedPropertyCurrentReconciliation-20261205.json)|
| Inherited, общих имён |9|[Rdk](ConfiguredInheritedPropertyCurrentReconciliation-20261205.json)|

Регистрация ptPubParameter не доказывает действующий фактор опыта,
разрешение записи в provider или применение к детям. Source ADefault
не заменяет фактические storage/Build defaults. Legacy XML/Copy хранит
только выбранные штатным режимом параметры/состояния; это не полный
рекурсивный checkpoint динамики. Native перенос имеет собственного владельца
и versioned state.

Владелец native-физики — объявленная ModelSpec и storage image closure.
Legacy trim/gamma/gain/resync/experiment switches не становятся её
параметрами по сходству названия. Точный порог — часть физического состояния;
его реальные подтверждающие пробы и frozen evaluation отличаются от
старых target-reference/parallel-peak процедур. Пустые методы Experiment
не объявляются реализованным дополнительным алгоритмом.

Сверка включает shared helpers и header-потребителей, в том числе inline
RminLengthTolFactorValue. Лексический индекс не выдаётся за полный call graph.
Для54 записей предыдущей сверки025652b рассмотрен
[позднейший lifecycle delta](PropertyLatestLifecycleDelta-20261205.json):
изменились восемь выбранных тел ABuild/AReset/ABeforeBuild/AAfterReset,
связанных с уже принятой typed failure/recovery-поправкой. Остальные
выбранные тела побайтово совпадают. В configured-обзоре шесть setter bodies
совпадают с03.12; два ABuild изменились только после native early path.

Новые численные тесты для этого source-сопоставления не запускались.
Зачтены исходные реальные проверки по их assertions и границам:
[A1–A8/L1–L8](ReviewedContractCoverage-20261202.ru.md),
[закрытый конечный перечень и H1](FiniteAlgorithmLifecycleRemainder-20261203.ru.md),
[последний lifecycle gate20](LegacyLifecycleBoolAccepted-20261205.ru.md),
N0 repeat/order, native C и PostTune transactions, pooled bindings и
normal/ASan inherited waveform comparisons. Это не заявление о проверке
всех произвольных connected/XML/Copy присваиваний во всех комбинациях.

Старые слова «ожидается» в исторических family/progress документах не
открывают заново уже принятый контракт. При этом отсутствующее доказательство
не считается найденным: новый конкретный пробел выявляется финальной
requirement-to-evidence сверкой и получает адресную проверку.
Этап1 в целом ещё не закрыт: остаются исторический реестр экспериментов/
волн аудитов и сквозная приёмка. Полный план0–12 остаётся активным.
