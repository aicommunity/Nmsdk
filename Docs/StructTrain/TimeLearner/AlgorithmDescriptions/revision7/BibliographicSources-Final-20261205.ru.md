# Каталог источников научных описаний TimeLearner: итоговая сверка

Снимок источников —5 декабря2026г. Идентификаторы1–9 служат стабильными
ключами происхождения данных. В каждом отчёте номер ссылки назначается
отдельно по первому появлению; он может отличаться от ключа каталога.
Каталог не является новым экспериментом и не меняет исходные результаты.
Полные контрольные суммы и Git blobs —в [машинном указателе](BibliographicSources-20261205.json).
Первичные архивы доступны в локальной сети проекта через
`Nmsdk-StructTrainExpArchive`; конкретные адреса и ограничения сохраняются
в исходных указателях. Названия ниже описывают группы материалов.

<a id="source-1"></a>

## Источник 1. Исходный код структурно-параметрического обучения Nmsdk-PulseLib

- [Core/NNeuronTimeLearner.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/NNeuronTimeLearner.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/NNeuronTimeLearnerBranch.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/NNeuronTimeLearnerBranch.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/TimeLearner](https://github.com/aicommunity/Nmsdk-PulseLib/tree/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/TimeLearner), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.

Границы исходного описания: PulseLib. Исходный код структурно-параметрического обучения: Core/TimeLearner, NNeuronTimeLearner, NNeuronTimeLearnerBranch. Согласованный commit 025652b1fbe94094edd2a44328c46ed02aeac9b9; его Core совпадает с проверенным исходным commit 0d5b55f94c74cc952d93a796c633671ae7a39fc5. Версии кода отдельных исторических опытов сохранены в их исходных каталогах.

- [Core/TimeLearner/MeasuredLengthSearch.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/TimeLearner/MeasuredLengthSearch.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/TimeLearner/MeasuredSynapseCountSearch.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/TimeLearner/MeasuredSynapseCountSearch.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/TimeLearner/MeasuredResistanceSearch.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/TimeLearner/MeasuredResistanceSearch.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/TimeLearner/BoundedTraining.cpp](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/TimeLearner/BoundedTraining.cpp), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.
- [Core/NNeuronTimeLearnerResistanceBounds.h](https://github.com/aicommunity/Nmsdk-PulseLib/blob/70198e9f477c8ca178d2d496da3ba71e240f6556/Core/NNeuronTimeLearnerResistanceBounds.h), PulseLib, commit `70198e9f477c8ca178d2d496da3ba71e240f6556`.

Дополнительно закреплены исходные функции измеренного поиска длины, числа синапсов, сопротивлений, ранжирования и численных границ; их определения используются при итоговой сверке формул.

<a id="source-2"></a>

## Источник 2. Вычислительный цикл компонентов и хранилище образов Rdk

- [Core/Engine/UContainer.cpp](https://github.com/aicommunity/Rdk/blob/33e9b664306b49ad93d2fd7886c249f1026407fa/Core/Engine/UContainer.cpp), Rdk, commit `33e9b664306b49ad93d2fd7886c249f1026407fa`.
- [Core/Engine/UModule.cpp](https://github.com/aicommunity/Rdk/blob/33e9b664306b49ad93d2fd7886c249f1026407fa/Core/Engine/UModule.cpp), Rdk, commit `33e9b664306b49ad93d2fd7886c249f1026407fa`.

Границы исходного описания: Rdk. UContainer, UModule, хранилище образов и порядок Build, Init, Reset, Calculate. Commit 33e9b664306b49ad93d2fd7886c249f1026407fa.

<a id="source-3"></a>

## Источник 3. Данные распознавания Classic при настройке сопротивлений и ёмкости 0,25 нФ

- [Docs/StructTrain/TimeLearner/ClassicRsShort16ReaderGallery-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicRsShort16ReaderGallery-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/ClassicRsLong16IndependentReader-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicRsLong16IndependentReader-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/ClassicRsQuarterCadence32Complete-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicRsQuarterCadence32Complete-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/ClassicRsCpairFull8227IndependentAccepted-20261205.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicRsCpairFull8227IndependentAccepted-20261205.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/AlgorithmDescriptions/ScientificResultsUpdate-20261201.ru.md](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/AlgorithmDescriptions/ScientificResultsUpdate-20261201.ru.md), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: Classic/Rs, профиль Tau Cquarter. Первичные каталоги M40-ClassicRs-TauCquarter-24-primary-and-gallery-20261201 и M40-ClassicRs-TauCquarter-predeclared-M4-480ms-panel-20261201-primary. Короткие сбалансированные условия: ClassicRsShort16ReaderGallery-20261203.json; все 128 наблюдений независимо проверены, графики построены, выбранные реакции просмотрены. Длинные парные условия: ClassicRsLong16IndependentReader-20261202.json, все 128 наблюдений независимо проверены. Циклическая 32-серия ClassicRsQuarterCadence32Complete-20261202.json остаётся отдельной предварительной сводкой без полной независимой проверки трасс.

<a id="source-4"></a>

## Источник 4. Данные распознавания Branch при настройке сопротивлений и ёмкости 0,25 нФ

- [Docs/StructTrain/TimeLearner/BranchRsCadence32IndependentReader-20261201.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchRsCadence32IndependentReader-20261201.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchRsBalancedShort16IndependentReader-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchRsBalancedShort16IndependentReader-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchRsBalancedLong16IndependentReader-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchRsBalancedLong16IndependentReader-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchRsBalancedCadenceComparison-20261202.ru.md](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchRsBalancedCadenceComparison-20261202.ru.md), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchRsProfilePairSelectedVisualQA-20261204.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchRsProfilePairSelectedVisualQA-20261204.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: Branch/Rs, профиль Cquarter. Первичный каталог Jump12-BranchRs-actual-DATA-predeclared-M4-480ms-panel-20261201-primary; BranchRsCadence32IndependentReader-20261201.json, BranchRsBalancedShort16IndependentReader-20261202.json, BranchRsBalancedLong16IndependentReader-20261202.json и сопоставление BranchRsBalancedCadenceComparison-20261202.ru.md. Данные и воспроизводимые графики размещены во внешнем архиве и кэше отчётов.

<a id="source-5"></a>

## Источник 5. Данные распознавания Classic при настройке числа синапсов

- [Docs/StructTrain/TimeLearner/ClassicNsEffectiveParameters-20261201.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicNsEffectiveParameters-20261201.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/ClassicNs48IndependentReader-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicNs48IndependentReader-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/ClassicNsProfilePairSelectedVisualQA-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/ClassicNsProfilePairSelectedVisualQA-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: Classic/Ns. ClassicNsEffectiveParameters-20261201.json; первичный каталог Worker4-ClassicNs-Cpair-48-complete-primary-20261201.json; ClassicNs48IndependentReader-20261202.json и ClassicNsProfilePairSelectedVisualQA-20261203.json. Все 48 наблюдений независимо проверены; графики двух физических вариантов доступны во внешнем кэше, выбранные целевые, ложноположительные и истинноотрицательные реакции просмотрены.

<a id="source-6"></a>

## Источник 6. Данные распознавания Branch при настройке числа синапсов

- [Docs/StructTrain/TimeLearner/BranchNsCapacityPairRecognition-20261201.ru.md](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNsCapacityPairRecognition-20261201.ru.md), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchNsQuarterCadence32Complete-20261202.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNsQuarterCadence32Complete-20261202.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchNs32FullPrimaryPublication-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNs32FullPrimaryPublication-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchNs32IndependentReaderAccepted-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNs32IndependentReaderAccepted-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchNs32ScientificGallery-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNs32ScientificGallery-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/BranchNsProfilePairSelectedVisualQA-20261203.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/BranchNsProfilePairSelectedVisualQA-20261203.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: Branch/Ns. BranchNsCapacityPairRecognition-20261201.json, BranchNsQuarterCadence32Complete-20261202.json, BranchNs32IndependentReaderAccepted-20261203.json и BranchNs32ScientificGallery-20261203.json. Все 256 наблюдений 32-серии независимо проверены; полный набор графиков построен. Визуальная проверка выбранных реакций двух профилей: BranchNsProfilePairSelectedVisualQA-20261203.json; просмотр всех изображений 32-серии не заявляется.

<a id="source-7"></a>

## Источник 7. Контрольные опыты структурно-параметрического обучения с двумя и четырьмя импульсами

- [Docs/StructTrain/TimeLearner/AlgorithmDescriptionEvidenceReview-20261122.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/AlgorithmDescriptionEvidenceReview-20261122.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/AlgorithmDescriptions/evidence-register.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/AlgorithmDescriptions/evidence-register.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: AlgorithmDescriptionEvidenceReview-20261122.json и материалы шестой редакции описаний алгоритмов. Двухимпульсные контроли и исторические примеры с собственными условиями и версией измерителя.

<a id="source-8"></a>

## Источник 8. Исторические результаты Phase A и их условия воспроизведения

- [Docs/StructTrain/TimeLearner/HistoricalCampaignProtocolRegistry-20261205.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/HistoricalCampaignProtocolRegistry-20261205.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/Historical32DefectReconciliation-20261205.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/Historical32DefectReconciliation-20261205.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Configs/SpikeSamples/StructTrain/SelectivityPhaseA/REPORT.md](https://github.com/aicommunity/Nmsdk-Bin/blob/74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93/Configs/SpikeSamples/StructTrain/SelectivityPhaseA/REPORT.md), Bin, commit `74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93`.

Границы исходного описания: Phase A. Августовские визуальные наблюдения 4/8–6/8 и сохранённое воспроизведение 6/8 в исходных условиях. SelectivityPhaseA/REPORT.md и реестр истории TimeLearner. Перестановки предъявлений и увеличение интервала в исходном наблюдении не проверялись.

- [Docs/StructTrain/TimeLearner/HistoricalPhaseAAlgorithmIdentity-20261205.json](https://github.com/aicommunity/Nmsdk/blob/a803fea469b576667fb2138c50c9c8281f942800/Docs/StructTrain/TimeLearner/HistoricalPhaseAAlgorithmIdentity-20261205.json), root, commit `a803fea469b576667fb2138c50c9c8281f942800`.
- [Docs/StructTrain/TimeLearner/HistoricalAugustColdStart.ru.md](https://github.com/aicommunity/Nmsdk/blob/a803fea469b576667fb2138c50c9c8281f942800/Docs/StructTrain/TimeLearner/HistoricalAugustColdStart.ru.md), root, commit `a803fea469b576667fb2138c50c9c8281f942800`.

Уточнение исходного алгоритма: конфигурация Phase A использует настройку сопротивлений обычной топологии. Холодное обучение на исходном коде и последующие реальные Test при трёх порогах документированы отдельно; это не три независимых Train. Современные гарантии V2 историческому состоянию не приписываются.

<a id="source-9"></a>

## Источник 9. Дополнительные физические профили Classic и Branch, 4–5 декабря 2026 года

- [Docs/StructTrain/TimeLearner/FinalScientificAdditionalProfiles-20261205.json](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/FinalScientificAdditionalProfiles-20261205.json), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.
- [Docs/StructTrain/TimeLearner/FinalClassicNsFast3InterruptedExport-20261205.ru.md](https://github.com/aicommunity/Nmsdk/blob/ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2/Docs/StructTrain/TimeLearner/FinalClassicNsFast3InterruptedExport-20261205.ru.md), root, commit `ee2d8d9585c9fc176c6d3b4a2bd188e1dbcccfe2`.

Границы исходного описания: Дополнительные физические профили, 04–05.12.2026. FinalScientificAdditionalProfiles-20261205.json; исходные каталоги данных, квитанции независимого пересчёта и кэши графиков указаны отдельно для каждой модели. Все десять настоящих фиксированных Test завершены, 24 наблюдения каждого состояния независимо проверены; графики всех паттернов построены, выбранные реакции просмотрены. Девять полных историй Train приняты. Прерванный Classic/Ns/Fast3 оценивается по диагностическому снимку; его полная история не объявляется восстановленной.
