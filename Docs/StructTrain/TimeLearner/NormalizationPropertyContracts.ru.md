# Семантика исходных свойств: нормализация и повторные измерения

Текущая предметная сверка34 записей выполнена по PulseLib
`70198e9f477c8ca178d2d496da3ba71e240f6556`:
[исходники, defaults, setters, потребители и владельцы политики](NormalizationPropertyCurrentReconciliation-20261205.json).
Отдельно проверены inline getter `RminLengthTolFactorValue` и общие
`NativeModelOwner`, lifecycle, bounds и поисковые helpers. Прямой поиск
имени свойства в `.cpp` не охватывает эти зависимости. Исходный обзор ниже
сохраняет исторический source; текущие уточнения имеют приоритет.

Наличие поля в XML не означает действующий фактор нового контроллера.
Native-модель использует объявленную `ModelSpec/editPolicy`, actual graph
и измерения с revision. Legacy gamma/gain/resync/freeze переключатели
не становятся её настройками по сходству названия. При наличии declaration
`NativeOwnerEditSpec` возвращает её политику до чтения legacy fallback.
Состояния и счётчики не являются факторами опыта. Принятые A/L/H1,
N0 repeat/order и10 storage Step-проверок зачитываются в указанном охвате;
34 новых детерминированных Train для этой сверки не запускались.

Code review PulseLib `025d809f7b86cc79e18ddd711c6adc40e2396bf8` охватывает
34 исходные записи. Это legacy controls, производные состояния и некоторые
зеркала native policy. Все runtime ограничения плана сохраняются.
Публичный bool не имеет setter, если отдельно не указано обратное.

## Общие свойства

| Свойство | Тип/default/единицы | Фактический setter/consumer и lifecycle | Условия применения и проверки |
|---|---|---|---|
| NormalizationMode | int, 1; N0=0 structural, N1=1 tip Rs | Setter отвергает иные значения, а при native declaration — любое отличие от объявленного mode. N0 очищает derived resistance bounds; N1 может принять реальные tips только при полном readback и принудительно задаёт Ns=1 | Native search.normalization должен совпасть с ModelSpec. N0 и N1 имеют одинаковую CapturedPerInput цель, но разные управляющие переменные. Не требовать разных L; проверять действующий bank/updates |
| SynapseResistanceStep | double, 1e9 Ом | Legacy setter в N0 применяет candidate value к extra Exc synapses k>=2 существующих tip membranes; в N1 сразу возвращает true без физического эффекта. Новый candidate guard при NativeTrainingOwned/NativeModelDeclaration/NativeRecognition принимает только прежнее значение и сразу возвращается без child writes; изменённое значение отклоняется до физической записи | N1-factor no-effect сохраняется в legacy. Native editor управляет bank через explicit policy и readback, не этот legacy setter. Guard прошёл scoped ASan gate на M40 (10 storage cases); он не добавляет finite/positive validation и не меняет физику |
| SynapseResistanceBase | double, 8.6e7 Ом | Setter отвергает <=0, но не NaN/Inf. Legacy baseline и fallback для загружаемых/невалидных tips; изменение само по себе не заменяет все live Rs | Native initial individual Rs принадлежат ModelSpec/storage и learned state. Нельзя объявлять uniform live replacement без effective readback. Нужны cold/load ordering/anchor/per-input controls |
| ResistanceAdjustGain | double, 0.4, безразмерный | Setter принимает 0<g<=1, NaN не отклоняется. Legacy P-regulator; EffectiveResistanceGain динамически меняется при overshoot/undershoot | Не параметр native bounded candidate search. Gain change требует реального regulator-path positive control, а не различия результатов любой пары runs |
| AttenuationGamma | double, -1 (auto); показатель на сегмент | Setter не валидирует; <=0 инициирует оценку/fallback. Legacy используется в attenuation feedforward при length edit; auto-estimator может перезаписывать | Не измеренная амплитуда и не критерий сходимости. Native measured search не подтверждает timing по gamma. Проверять valid amplitude, Ns/Rs context, конечность и реальное применение |
| AutoEstimateAttenuationGamma | bool, true | Legacy переоценивает attenuation по амплитуде при подходящей длине/валидности; ResetToUntrained может очистить auto estimate | Fixed configured gamma не обязательно остаётся fixed при true. Нужны baseline/Rs context и фактический журнал обновлений; native explicit declaration не читает это как search mode |
| CorrectAttenuationGammaForTipR | bool, false | Legacy при auto-estimation компенсирует отношение фактического TipR к SynapseResistanceBase, прежде чем считать gamma | Имеет эффект только при выполнении ветви auto-estimate. Значение true без события не является проверкой эффекта. Проверять actual Rs/Ns/amp and estimator output |
| AcceptQuantizedAmpUnderTarget | bool, false | Только legacy N0: StructuralAmpQuantizationTracker хранит соседний bracket и допускает lower count при повторных наблюдениях. Default сохраняет прежнюю строгую ветвь | Старый tracker выбирает highest safe adjacent pair; это не новая measured-distance политика. Повтор знака не доказывает repeatability. Quantized/BestEffort не Exact; N1 фактор не действует. V2 repeatability и measured candidate ordering адресно приняты: [повторы](N0CandidateRepeats.ru.md), [порядок](N0CandidateOrdering.ru.md). Полная N0/quantization/physics matrix остаётся задачей этапа7 |
| ResetNeuronBeforeTrainBurst | bool, false | Legacy BeginTrainingIteration выполняет native Neuron->Reset при true; false сохраняет историческую reset-only-after-edit policy | Не Reset всего learner. Native probe executor уже имеет собственный declared rest/reset protocol; legacy flag не заменяет его. Проверять actual reset events и исходное состояние; отдельные cold/continuous comparisons |
| EnableRmaxLengthEscape | bool, false | Legacy разрешает использовать L как дополнительный escape при ограничении амплитудной коррекции Rmax; ветви зависят от topology/timing и отдельных hold/cooldown guards | Не доказательство физической недостижимости при false или stall. В native search возможные L задаются bounds/candidate policy. Нужны measured overshoot/undershoot/Rmax controls и финальный residual |
| MaxSynapseToMembraneResistanceRatio | double, 1000, Rs/Rm | Setter проверяет finite и >=1, при живых N1 membranes временно применяет candidate, пересчитывает bounds и откатывает scalar при отказе. Reciprocal ratio задаёт configured minimum до stability floor | Проверять effective child C/Rm/conductance/dt, per-input domains, повторный readback после роста. Native ModelSpec.editPolicy и mirror/validate требуют согласования. Scalar rollback не объявлять полным model transaction без проверки всех затронутых значений |
| ResyncAfterNormalization | int, 0 | Legacy Classic mode>0 после norm edit помечает non-reference timing не измеренным; >=2 очищает best-effort. Branch mode1 переоткрывает затронутый/ранние inputs, mode>=2 — все, включая после structural edit | Setter отсутствует, enum/finite preflight обязателен. Mode=1 при count=0 не проверяет реально выполненный resync. Native service всегда инвалидирует затронутые measured certificates своей политикой; это поле не переключает её |
| ResyncAfterNormalizationCount | int, 0, ptPubState | Число реальных legacy resync events; Reset/cold reset очищают | Диагностический counter, не независимый фактор и не число успешных перемеров. Для эффекта режима нужны event и complete fresh observations |

Остальные общие поля таблицы — ptPubParameter. Сохраняются штатным XML/Copy,
но history поисковых проб, текущая динамика и доказательства не восстанавливаются
одними параметрами. Обычный Reset не должен подменяться cold structure reset.

## Только Classic

| Свойство | Фактический контракт | Ограничения |
|---|---|---|
| RminLengthTolFactor | double, Default kRminLengthTolFactor (4); множитель legacy timing slack у Rs bounds; <1 возвращает historical constant | Не меняет исходный SyncTolerance для нового Exact. Завершение по slack — BestEffort. Native exact certificate использует объявленные tolerances; нужна маркировка любого legacy slack |
| DisableMidbandWalkToRmin | bool, false; отключает legacy midband walk Rs→Rmin | Действует только в соответствующей N1/midband ветви. Нельзя задавать Branch case отсутствующим Classic-only параметром |
| PreferConfiguredResistanceMinFloor | bool, false; разрешает дополнительный абсолютный Rs floor при derivation | Не отменяет integrator floor/локальную физику. Native edit policy строит optional configured floor из этого поля только когда declaration ещё не заменяет политику |
| ConfiguredResistanceMin | double, 1e6 Ом; используется при включённом PreferConfiguredResistanceMinFloor | Нет собственного setter finite/positive validation. Фактор условный; при false не следует ожидать эффекта. Проверять effective per-input minima |
| FreezeTipResistanceAfterFirstSync | bool, false; N1 diagnostic control, при первом AllDendritesSynced устанавливает latch | Не freeze всей модели или threshold; legacy AllDendritesSynced не заменяет all-input measured certificate. Нужны freeze-before/after-first-sync и repeated Reset |
| TipResistanceFrozenAfterSync | bool, false, ptPubState; latch предыдущего свойства; Reset/cold reset очищают | Диагностическое состояние, не ручной training factor и не доказательство нормализации |

## Только Branch

| Свойство | Фактический контракт | Ограничения |
|---|---|---|
| UsePerInputAttenuationGamma | bool, false; legacy estimator/readback выбирает отдельную gamma для каждого pulse вместо общего scalar | Эффект требует реального auto-estimation event. При изменении общего кабеля данные должны иметь revision; native reference/final verification управляются отдельно |
| AttenuationGammaByInput | vector<double>, ptPubState; Default заполняется текущим AttenuationGamma (-1), затем auto-estimates | Сохранённая оценка, не конфигурация heterogeneous physics. Размер и контекст проверять при Reset/Load; не активный фактор |

## Проверки, источники и оставшиеся изменения

Прочитаны SetNormalizationMode/SetSynapseResistanceStep/SetSynapseResistanceBase/
SetResistanceAdjustGain/SetMaxSynapseToMembraneResistanceRatio/SetAttenuationGamma
обоих классов; AdjustResistance/length decision, auto-gamma consumers,
ShouldFreezeTipResistanceAfterFirstSync, Begin/FinishTrainingIteration и reset paths.
Сопоставлены defaults и ptParameter/ptState flags в `.h` и конструкторах.

TimeLearnerResistance tests содержат per-input bounds, no common intersection,
Rmax и freeze controls; StructuralAmpQuantization tests проверяют старый tracker,
включая highest-safe bracket. Эти tests не доказывают новую repeatability policy.
NativeModelEdits/NativeTrainingService/FinalVerification проверяют measured
model-bound путь. Полная physics/normalization/public-property matrix остаётся
открытой, как и conditional/no-op factor preflight.

Для новых экспериментов нужно хранить не только значение переключателя, но и
capability выбранного controller version, факт применения, effective model/protocol
и события. Старые отчёты сохраняют свои критерии и не переоцениваются по названию
нового свойства задним числом.

## Candidate: ownership guard для legacyStep

Изолированный Pulse candidate `2c3eb8dcc128b75da3d3f1e6801ec2a2e0a0090b`
в ветке `codex/timelearner-native-resistance-step` основан на Pulse
`e2c6311c0cdd219e3a52c278ce637bd777584dc6` и root
`461cbcc3e1f904083a37ce479c9ee79e077588d1`. Guard расположен первым в
SetSynapseResistanceStep обоих learner, перед N1/no-op ветвью. При native
ownership равное значение допускается без повторного применения scalar к bank;
отличающееся значение возвращает false до записи в children. Отказ обычного
UProperty assignment сохраняет прежнее scalar значение. Это bool setter, а не
новый протокол отказа Build/Calculate/Reset.

`NativeLearnerLifecycle::BeforeDefault` снимает NativeTrainingOwned, declaration
и recognition hold до вызова legacy defaults, поэтому штатный Default не
блокируется. Reset ownership не снимает. Native Build валидирует объявленную
модель; он не должен превращать legacyStep в физический параметр native bank.
VisitNativeModelMirror/VisitNativeParameterMirror не содержат legacyStep и
зеркалируют effective values через SetDataDirect. Native learned/recognition и
prepared-child import устанавливают физику из archive/storage/model declaration,
не через этот setter. Загрузка нового обычного компонента не восстанавливает
private native ownership; существующие configured markers по-прежнему требуют
явного импорта native state при Build. Loading в уже owned экземпляр не должен
обходить guard.

Принятые storage tests находятся в
`Tests/Integration/Libraries/Test_PulseLib_ResistanceStepOwnership.cpp`.
Основные8 cases: Classic/Branch × native N0/N1 и legacy N0/N1. Native cases
используют разные per-input Rs и N0 bank Ns=3/2, сравнивают каждый реальный
synapse, полную model identity и service/probe metadata после changed/same
assignment; повторяют после Reset/Build, native archive→prepared-child import
и повторного native construction после Default. Legacy controls проверяют
реальные3 extra contacts N0 и отсутствие физической записи N1. Класс контакта
NPulseSynapse проверяется явно. Это не проверка active search/reference capture,
connected/external-data bypass или всех других synapse equations.

Ещё2 cases `NativeResistanceStepOwnership.ClassicZeroPacketStoppedDiagnosticImport`
и `BranchZeroPacketStoppedDiagnosticImport` каждый охватывают N0 и N1. Их source
создаётся из реального native-constructed graph: production
RestoreStoppedBoundary задаёт явно административный ExternalStop с0 packets,
без references/certificate; ExportNativeLearnedState и
ConvertNativeStoppedToDiagnosticRecognition(identity) формируют проверяемый
diagnostic package; ImportNativeDiagnosticRecognitionState устанавливает
настоящий frozen hold. Затем guard проверяется до/после Reset/Build и повторного
export. Тесты не заявляют успешный Train, не генерируют peaks, не выполняют
Calculate и не требуют внешних packages/env/skip. Ordinary completed recognition,
historical scaled conversion и calibrated recognition этим не подтверждаются.

Предобъявленный focused inventory — ровно10 tests:
`NativeResistanceStepOwnership.*:LegacyResistanceStep.*` в существующем
`Test_PulseLib_StorageComponents`.

Адресный серверный gate принят на M40: все10 storage cases прошли в составе
90 C++/43 Python с ASan `detect_leaks=0`, без skipped и без leak claim.
[Независимая квитанция](NativeResistanceStepAndCodecM40A1Verification.json)
связывает source2c3eb8d, Bin918ae5e, actual loaded files и неизменные resources.
Это исправление ordinary setter в перечисленных boundary states, не полная
матрица нормализации, connected sources или доказательство успешного обучения.
