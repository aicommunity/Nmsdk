# Статусы контрактов параметров

Актуализация05.12.2026: прежняя таблица06.11 ниже является историческим
срезом, а не текущим списком незакрытых алгоритмических/lifecycle-проверок.
A1–A8/L1–L8 приняты16/16 в определённом охвате, дополнительный A8-H1
также принят. Новые статусы не подставляются в старые raw receipts/JSON.

| Контракт | Текущее основание | Оставшееся ограничение |
|---|---|---|
| LIFECYCLE-BOOL-001 | L2 проверяет штатный scheduler, hooks, отдельный Reset и публичный true-контракт в заявленных реальных компонентах. Pending SDK из таблицы06.11 больше не является текущим основанием ожидания | Это не тест всех произвольных компонентов Rdk или всех217 свойств; внутренние hooks и typed outcomes не подменяются публичным bool |
| PARAM-FINITE-001 и measured search | Исходные проверки сохраняются; A2–A6 дополнительно покрывают ограниченный поиск, свежесть, исходные допуски и честный итог | Не назначать повторный общий аудит из-за старой пометки pending; новый конкретный дефект проверяется адресно |
| Optional C / native factors | A7 подтверждает отдельную typed policy C-search; legacy SyncCapTrim не является её владельцем. A8/H1 и профильные preflights подтверждают объявленные факторы в своём охвате | Полный автоматический допуск любого legacy public поля как фактора не принят; reserved/no-op и параметры другого класса отвергать до Train |
| Текущий каталог |217 деклараций и9 общих inherited-свойств сверены по Pulse0d/Rdk33; code review исходных211 записей существует отдельно | Сверка деклараций не доказывает неизменность всех транзитивных consumers или runtime каждого поля |

Основания: [конечная ведомость](ReviewedContractCoverage-20261202.ru.md),
[принятый L8/H1](FiniteAlgorithmLifecycleRemainder-20261203.ru.md),
[configured contracts](ConfiguredPropertyContracts.ru.md),
[текущий source review](PropertyCurrentSourceReview-20261204.json).
Объединённый Pulse025652b1 имеет дерево проверенного0d5b55f9;
[Git-интеграция](AcceptedChildIntegration-20261205.json) не подменяет
фактические версии runtime старых экспериментов. Полный план остаётся открыт.

## Историческая сверка06.11.2026


Дополнение09.11: [bounded control/peak reconciliation](ControlPeakPropertyReconciliation-20261109.ru.md)
по Pulsef7/Rdkd6 уточняет семь свойств каждого learner и их владельцев.
Все исходные runtime evidence statuses ниже сохранены. Это source review,
не новый прогон; rising finding остаётся source-only/open.

При повторной проверке найден устаревший раздел
[ParameterSearchContracts](ParameterSearchContracts.ru.md): он всё ещё считал
открытым дефект конечности timing setters и отсутствие measured length proposal.
Раздел исправлен по фактическому принятому коду; исторический
`parameter_search_contracts.json` с исходными commit/blob остаётся неизменным.

[Машиночитаемая сверка](ParameterContractStatusReconciliation.json) фиксирует:

| Пункт | Что подтверждено | Что не следует из проверки |
|---|---|---|
| PARAM-FINITE-001 | Все десять timing setters текущего принятого Pulse0ec9193 идентичны tested ecf35a6. Заново сверены normal71/ASan112 archive members, 120 отклонённых NaN/±Inf назначений на worker, actual gtest4+21 без failures/errors/skips. | Connected suppliers, SetDataDirect и XML parser не проверены этими property cases; полный runtime inventory не закрыт. |
| V2 measured length proposal | Оба файла MeasuredLengthSearch текущего принятого Pulse0ec9193 побайтно совпадают с tested a728d971; проверена Git ancestry исправления. Ранее принятые helper/controller/native A/B и их ограничения описаны в MeasuredLengthProposal. | Legacy EstDelayPerSeg не становится владельцем V2 policy. Новый прогноз не подтверждает отсутствующий пик, сходимость или научную классификацию. |
| LIFECYCLE-BOOL-001 | Статус не повышен: общий public bool-контракт Rdk и внутренние hooks различаются. | Pending shared-lifecycle SDK не объявляется принятой по совпадению двух helpers или десяти setters. |
| PARAM-NATIVE-FACTOR-001 | Остаётся открытым: effective factor зависит от версии контроллера и владельца параметра. | Наличие UProperty/setter или одинаковые исходы N0/N1 не подтверждают и не опровергают применение фактора. |

Это проверка неизменяемых Git blobs и существующих первичных артефактов,
не новый серверный численный прогон. Прежний ASan timeout сохранён в источнике;
последующая завершённая regression21 проверяется отдельно. Область полного
плана не сужается: этапы1–12 остаются частичными.

Дополнение 08.11: отдельно сверены 44 calibration/PostTune записи текущего
каталога, где ещё оставалась историческая фраза об отсутствии native реализации.
[Новая reconciliation](CalibrationPostTunePropertyReconciliation.ru.md) сохраняет
исходные evidence statuses и различает public legacy knobs, существующие typed
native phases и неполный support snapshot PulseLib fcc3fed0dc63fc0d8ae8dcfdb0f85bd5d004baf8.
Это metadata/source review без новых numerical runs и без повышения всей
property/mode/lifecycle matrix до accepted.
