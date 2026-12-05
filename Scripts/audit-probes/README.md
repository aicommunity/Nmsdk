# Текущие проверки компонентов и исторические audit probes

Исторические TimeLearner generators, review scripts и fixed-threshold launcher удалены из текущего дерева. Исходники и результаты прежних аудитов сохраняются в Git и отчётных документах: [manifest и причины](../../Docs/StructTrain/TimeLearner/AuditProbeRetirement.ru.md). Не восстанавливайте executable wrappers на старых местах.

С05.12.2026 этот standalone CMake собирает только реальные исходники:
`audit_existing_gui` использует тесты GUI link-router/scope-path из Rdk;
`audit_counterexamples` содержит три прямые проверки NNeuronPostTrainTune
и GUI router. Configure-time извлечение методов Analyzer/Delay и зависимость
от Python удалены. Нового PASS до серверной проверки не заявляется.

Исторические генераторы и два сгенерированных Analyzer C++-стенда доступны
по полным commit/path/blob/SHA256 в [реестре](../../Docs/StructTrain/TimeLearner/script_migration.json).
Старые результаты13 GUI,9 CE без A12 и8 Branch относятся к своим аудитам;
они не являются ожидаемым числом текущих тестов. Первичные журналы,
измерения и отчёты сохранены. Старые extracted-body probes не подтверждают
штатный scheduler, lifecycle, Train→Test или сходимость современного learner.

Актуальные TimeLearner tools находятся в Scripts/StructTrain/TimeLearner, реальные fixtures — в Tests/Integration/Libraries. [Текущая карта приёмки и незавершённых требований](../../Docs/StructTrain/TimeLearner/PlanCompletionAudit-2026-11-04.ru.md). Старые extracted-body probes не заменяют эти fixtures и не объявляются эквивалентными им.
