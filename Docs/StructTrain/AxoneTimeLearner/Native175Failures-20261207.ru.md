# Native175: полный отрицательный инженерный итог

Основной процесс первой полной Native175 завершён. SDK —
ce7def2ee29790f77d791f5d43e3da7780ab3fb6. По native.xml выполнены
175 тестов из15 suites:170 passed,5 failed, без пропущенной части списка.
Время gtest —27168207мс. Полная инженерная приёмка не пройдена.
Это не классификационный результат и не основание исключать неудачные тесты.

Windows Job Local\TimeLearner-fe3f4a0d-920b-40a3-a47d-b995b49b2e64:
execution=process_error,validity=valid,returncode=1,reason=nonzero_exit;
all_processes_closed=true,descendants_terminated=false. Creation filetime
134410390868811351, exit134410662615682519; wall27179.263182500028с.
cooperative_capture=completed,runtime_provenance=loaded_files_captured,
observed_module_files=46. Полное наблюдение исполнения не означает
положительного исхода assertions.

| Тест | Фактический отказ |
|---|---|
| AxoneArborTrainingCohortCheck.RejectsDuplicateReceiversAndControllerNamesBeforeInsertion | Исключение axone_probe_fixture_output при записи артефакта |
| AxonePrivatePeerContinuationCheck.ActualNsBankReplacementRefreshesOnlyItsRetainedFeedbackReceiver | EXPECT_TRUE(bank), фактически false, строка75 |
| AxonePrivatePeerContinuationCheck.ActualRsBankReplacementRefreshesOnlyItsRetainedFeedbackReceiver | EXPECT_TRUE(bank), фактически false, строка75 |
| AxonePrivateMutationManagedCheck.ActualNsNormalizationWritesHaveADistinctDomain | EXPECT_TRUE(banks), фактически false, строка25 |
| AxonePrivateMutationManagedCheck.ActualRsNormalizationWritesHaveADistinctDomain | EXPECT_TRUE(banks), фактически false, строка25 |

## Что проверять дальше

1. В cohort-тесте три последовательных CohortReject вызывают CohortRecord
   с одним именем cohort.json внутри одной test-папки. Save требует NewOnly.
   Это конкретная исходная гипотеза ошибки записи; нужно сохранить отдельные
   имена всех трёх отказов и проверить их реальные результаты.
2. Четыре остальных assertions требуют свидетельства реального изменения
   принимающих Ns/Rs. Сам нулевой амплитудный допуск не гарантирует наличия
   амплитудной ошибки и соответствующей правки. Peer BankStep также ограничен
   12 шагами. Нужно разобрать сохранённые стадии, ошибки, бюджеты и receipts;
   установить, достигалась ли стадия нормализации и требовалась ли она.
3. Положительные инженерные условия должны приводить к настоящему изменению
   принимающего банка на реальной модели. Нельзя ослаблять требование bank,
   подменять наблюдение синтетической правкой или менять физиологический
   алгоритм только ради зелёного теста. Предпочтителен объявленный до запуска
   физический контроль, в котором временное совмещение меняет амплитудный
   контекст. Его параметры и все отрицательные исходы нужно сохранить.
4. Исправления выполнять в новой версии, точечно проверяя эти пять случаев
   и затем необходимые регрессии. Исходную целую Native175 не повторять ради
   оформления или удаления её отрицательного статуса. Проверить перенос
   найденных проблем на исходники195/216; их действующие копии не изменять.

Текущая исходная версия283 всё ещё содержит соответствующие ожидания
в прежних fixtures. Новые80 M=4 условий исследуют общий поиск задержек
при фиксированных принимающих банках; они не заменяют эти проверки
обучения/обновления Ns/Rs и не закрывают найденный пробел P8.

Пять точных компактных технических файлов native.xml/stdout/process-result/
gate-result/runtime сохранены в Attempts/shared-m4-reader-283:138990B,
manifest-native175.json2186B/SHA256
45ee5a49facacb1957b9297e823bc811ed31326d8f63e5df601ad1234c6b1198.
Первичные большие данные остаются на .15. Полный цикл внешнего owner,
запечатывания и учёта квоты проверяется отдельно; этот документ фиксирует
уже закрытый главный процесс и его отрицательный gtest/native-gate итог.
