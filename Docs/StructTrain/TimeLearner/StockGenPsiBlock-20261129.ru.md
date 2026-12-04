# Блок stock Gen и пресинаптического торможения

Модуль `Scripts/StructTrain/TimeLearner/stock_gen_psi_matrix.py` подготавливает
шесть независимых постановок и проверяет записанные исходные состояния
и контрольные отклики. Он не запускает расчёты. Цель блока — измерить,
как реально применённое пресинаптическое торможение меняет опорные реакции,
ход настройки сопротивлений и последующее распознавание. Успешный Test
или улучшение при увеличении коэффициента заранее не предполагаются.
Блок расширяет текущую матрицу частот, топологий и нормализации; он не
закрывает остальные требования этапов0–12.

|Условия|Образ нейрона|UsePresynapticInhibition|InhibitionCoeff|
|---|---|---|---|
|Classic/Branch, Gen|NSPNeuronGen|false|0|
|Classic/Branch, PSI2,5|NSPNeuronGenPreinh2_5|true|2,5|
|Classic/Branch, PSI10|NSPNeuronGenPreinh10_0|true|10|

В каждом условии нормализация N1, то есть настройка Rs;2000Гц и M=4.
Два Gen являются собственными базовыми условиями этого блока.

## Явный источник и смена семейства параметров

`declare_matrix` принимает исходные байты двух заданий, явные ожидаемые
SHA256 этих файлов, новый attempt_id и обязательный аргумент
`profile_family_intervention='fast3_to_stock_gen_psi_v1'`.
Без этого объявления постановка отвергается. Поддержаны только training
job1, configuration9 над terminal_base8, ModelSpec2 и явное окно2
`declared-native-envelope-window-v2`. Старые схемы и окна не исправляются
во время объявления нового опыта.

Прочитанные источники — закрытые preflight fr1621:

- `Classic-Rs-2000Hz-preflight/native/job.json`, SHA256
  `2c0d43da2d05be9c329f800905b2b6e23f12cb9f2c62c4ea678984fd49132533`;
- `Branch-Rs-2000Hz-preflight/native/job.json`, SHA256
  `72bb8e6f717e71112a31a3b456c2c61ffd9c0c21fa40d8ae16990b17894f26ae`.

Их локальные неизменяемые копии находятся в
`C:/Users/Bakhshiev/AppData/Local/Temp/timelearner-native-window-admission-records-fr1635/Win8-Cold-frequency-envelope-v2-fr1621`.
Оригиналы относятся к очереди
`D:/Projects/TimeLearnerWorker/jobs/Win8-Cold-frequency-envelope-v2-fr1621`.
Новый исполнитель получает точные проверенные байты отдельным входом;
он не обращается к живому Train для изменения постановки.

Фактический исходный образ — **TLNativeFast3F2000_Neuron** с архивом
`83a9d0aaa4ca8276db68193305269f7ad5f9938a8d6dbf076b5c1d7ef5821c21`.
Его дочерние C=2,5e-10Ф и DissociationTC=0,002с. В новом stock-семействе
C=1e-9Ф и DissociationTC=0,005с. Эта общая смена записана в отчёте;
прежний fast3 Run нельзя переименовать в stock Gen или использовать
как его парную базу. Внутри каждой новой тройки остальные параметры
сравниваются полностью.

Новые задания изменяют только run_id, neuron_class и profile_archives.
Отчёт сохраняет первоначальные file SHA, job SHA, configuration SHA
и fingerprints архивов. Полная обратная проекция каждого задания
проверяет отсутствие дополнительных изменений. Исходная Classic/Branch
пара также должна совпасть после удаления только owner_class, run_id,
branch и распределения исходного кабеля.

## Общие параметры и владельцы

Исходный паттерн задан ISI0,01/0,08/0,16/0,24с: действительные моменты
10/90/250/490мс; относительные моменты паттерна0/80/240/480мс.
Исходные подключения L1,Ns1,Rs86МОм. Опорный input3 закреплён на этих
значениях; для остальных разрешены L1–256 и Rs1–86МОм, Ns остаётся1.
Порог обучения100. Максимум8 кандидатов на вход,160 логических проб,
1280 правок, один проход,10000с модельного и32400с реального времени
Train; terminal-selection30с. Допуски1e-5 по амплитуде и0,02с по времени.
Длительность пробы1,8с, шаг0,0005с, максимум3605 отсчётов. Все остальные
поля исходной декларации, включая бюджеты составных измерений и4096
признаков окна, сохраняются.

Для шести заданий `profile_archives=[]`. Точные frozen-библиотеки должны
создать штатные образы через `NPulseLibrary::CreateClassSamples`:

|Роль|Gen|PSI2,5|PSI10|
|---|---|---|---|
|Мембрана тела/сомы|NPMembraneBio|NPMembraneBioPreinh2_5|NPMembraneBioPreinh10_0|
|Обе роли синапса|NPSynapseBio|NPSynapseBioPreinh2_5|NPSynapseBioPreinh10_0|

PSI принадлежит дочернему NPulseSynapse. Прочитать оба поля у всех
ExcSynapse/InhSynapse, в том числе у неподключённых банков и сом.
Одинаковые синапсы имеют SecretionTC0,001с, DissociationTC0,005с,
TypicalPulseDuration0,001с, PulseAmplitude1, UsePulseSignal=true.
Каналы NPExcChannelBio/NPInhChannelBio имеют C1e-9Ф,
Resistance=RestingResistance=FBResistance=1e7Ом.
LTMembrane отсутствует; LTZone — NPulseLTZoneThreshold с явным порогом100.
UseElementDefaults=false, parent overrides нулевые. Dataset и источник —
NDatasetMatrix/NPulseGeneratorTransit. Полную closure образов роста
сохраняет штатный native export, а не переписанный JSON.

Новые derived images этому блоку не нужны. Для будущих профилей использовать
отдельные уникальные ASCII-префиксы и штатный RegisterStorageProfile;
различные определения одного имени отвергать. Не переопределять штатные
классы и не присваивать параметры мембраны или синапса на каждом такте.

## Допуск исходных состояний и реальные контрольные реакции

Сначала штатный `native_pipeline_worker.run_job('preflight',...)` должен
получить шесть отдельных исходных состояний. `audit_preflight` принимает
путь к настоящему run-manifest4 Linux contained runner и точное объявленное
задание; он вызывает штатный `audit_run_manifest`, проверяет завершённый
valid run, совпадение input/native job и полный initial readback.
Другие форматы manifest этим новым адаптером пока не поддержаны.
Граф, связи, единая частота, интегратор и нулевые счётчики расчёта
проверяются штатным preflight-аудитором. `audit_initial_identity` дополнительно
читает фактические дочерние параметры и проверяет полный исходный состав
мембран и ролей.

`compare_initial_triplet` сравнивает весь semantic graph. Разрешено привести
только три объявленных имени классов и два PSI-поля ожидаемых синапсов.
Другие изменения C,Rm,Rs,TC,feedback,LT,связей,порядка или свойств отвергаются.
Одни parent properties и совпадение произвольных fingerprints не заменяют
действительный граф.

`application_probe_jobs` создаёт на условие восемь cold probe schema1:
четыре input_index и два повтора полного паттерна. Это48 коротких
предъявлений без Train. Существует общий фактический входной паттерн;
input_index задаёт анализируемое окно/канал, не независимый поток.
Все потенциалы сомы уже записывает штатный recorder. Поля импорта
source_stopped и channel_diagnostics в schema1 не добавляются.

`audit_dynamic_controls(jobs, manifests, preflight_manifests=...)` принимает
шесть job,48 путей control manifest и шесть путей preflight manifest.
Для каждого Run повторяется штатный аудит runtime/process/primary closure,
проверяются точное задание и равенство initial identity собственному preflight.
Внутри каждой топологической тройки нужен один runtime fingerprint.
После этого читаются реальные `native/probe_trial_1.csv`; проверяются
полный завершённый интервал, заголовок всех каналов, одинаковые время/стимул
и отсутствие нечисловых значений. Частичная или изменившаяся модель
не допускается к сравнению.

Для каждого выбранного канала PSI сравнивается с Gen по всему интервалу.
Различие должно превышать max(1e-12,10×ошибка повторов обеих моделей).
Результат `factor_response_observed_in_checked_data` означает наблюдаемый
эффект в проверенных данных, без утверждения о распознавании. Если эффект
не превышает порог, сохраняется `factor_effect_unconfirmed`; нужны разбор
и дополнительные реальные контроли. Это не отрицательный Test.
Для PSI2,5/10 не требуется строгая монотонность или различие плато:
PresynapticInhibitionConductance нормирует активный остаток для k>2.

Все новые reader-отчёты сохраняют `native_execution_verified=false`.
Проверка согласованности файлов не создаёт факт их исполнения. Настоящий
запуск, kernel ownership, загруженный runtime и его независимое подтверждение
сохраняются координатором. Синтетические unit fixtures используются только
для проверки reader/metadata и не входят в научную приёмку.

## Порядок дальнейшего выполнения

Координатор реализован в `stock_gen_psi_coordinator.py`:
[контракт отдельных admission и case-партий](StockGenPsiCoordinator-20261129.ru.md).
Он регистрирует новую постановку и ресурсы; после preflight и контролей
выполняет один Train, полный аудит истории/роста, перенос конечной модели,
подтверждение порога и настоящий frozen Test, затем допускает следующую
партию. Его наличие и metadata tests не заменяют настоящие6+48 controls
и последующие исследования моделей.
Перед Train сверять initial identity с собственным preflight; по закрытии
Train использовать `audit_uniform_profile` для старых и новых сегментов
до conversion/calibration. Не наследовать Exact или сертификат источника.
Ошибки настройки, неприменённый фактор и отсутствующие первичные данные
сохраняются отдельно от измеренных budget_exhausted, unresolved, FP/FN
или silent target.

Schema9 задаёт terminal envelope; live finalization через training-job2
с ним сейчас отвергается Python-контрактом. Conversion/PostTune и подбор
порога следует запускать отдельными штатными операциями. Общая матрица
Fast/AsymRm/Tau требует storage-owned профилей; прямые старые образы с
UseElementDefaults=true не допускаются. NextSeg/SegEI задаются явными
ModelSpec.inhibition. C-search требует versioned policy и recorded C0,
а не legacy SyncCapacitanceTrim. Reserved SynapseClassName и пустые
Experiment/IncrementalLearning не являются научными режимами.

Локально выполнены синтаксический разбор новых файлов и проверка JSON
двух фактических source jobs: объявлены шесть заданий и48 контрольных
заданий без запуска модели; native_execution_verified остаётся false. Тесты
`tests/test_stock_gen_psi_matrix.py`, шесть настоящих preflight,48 реальных
контролей и последующие Train→audit→Test остаются для серверной проверки.
Действующие серверные процессы и их SDK не менялись. При освобождении
исполнителя применять порядок Elder,M40,.14,.8,.12,.4, фактические quantity
capacity и ограничения диска из AGENTS; работающие задания не переносить.

Уточнение29.11,08:03UTC: все16 metadata/reader-проверок этого блока
выполнены на M40 вместе с20 проверками частотного обработчика, без ошибок
и пропусков. Проверенный корень —`28d5f32bafbf5361d8eeeed3349b45046665e779`.
Шесть настоящих preflight,48 реальных контролей PSI и Train→Test этим
не заменяются. [Проверки и подготовка Linux runtime](ModeMatrixNextBlock-20261129.ru.md).
