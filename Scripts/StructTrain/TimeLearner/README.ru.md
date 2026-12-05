> Политика хранения пересмотрена 14.11.2026: primary bundles и полные галереи
> сохраняются во внешнем общем архиве M40. В Git — metadata и проверенные
> `*.archive.json` ссылки. [Доступ и восстановление](../../../Docs/StructTrain/TimeLearner/ExternalExperimentArchive.ru.md).
> Завершение коррекции истории само по себе не означает научную приёмку.

# Поддерживаемый пакет TimeLearner

05.12.2026: [актуальная карта десяти общих команд, диагностического DATA-пути
и границ их приёмки](../../../Docs/StructTrain/TimeLearner/CurrentExperimentEntryPoints-20261205.ru.md).
Последний manifest содержит467 записей; [этап9 принят сводной квитанцией](../../../Docs/StructTrain/TimeLearner/Stage09Accepted-20261205.ru.md)
после повторного фактического CLI на независимо восстановленном комплекте.

Перед выбором протокола: [принятые возможности и отдельно проверяемый кандидат](../../../Docs/StructTrain/TimeLearner/ControllerCapabilities.ru.md).

Запуск из корневого репозитория: `python -m Scripts.StructTrain.TimeLearner`.

Сохранённые CSV анализатора схем1–4 можно читать модулем
`python -m Scripts.StructTrain.TimeLearner.legacy_selectivity_metrics CSV --verbose`.
Его библиотечный интерфейс — `classify`, `evaluate_path`, `format_line`;
импорт не запускает обработку. Это сохранённый CSV-критерий metrics_version4,
а не scorer новых native JSON-наблюдений. Поля `acc_legacy`/`ok_legacy`
сохраняют исторический критерий, включая августовские4/8–6/8.
`ok_audit` требует собственной полноты CSV и временного критерия; его нельзя
подменять наличием TP по целому окну в текущем DATA-протоколе. Код завершения0
означает прочитанный CSV: отрицательные метрики и невалидные наблюдения
нужно читать из результата, а не превращать returncode в научный PASS.
Модуль перенесён из Bin без изменения вычислений. Набор
`Scripts.StructTrain.TimeLearner.tests.test_legacy_selectivity_metrics`
проверяет перестановки строк, повреждения, полноту и исторический критерий.

Общий Iris-replay вынесен отдельно в
`Scripts.StructTrain.Classifier.iris_replay`: запуск с обязательными
`--project-dir` и `--manifest`. Он читает накопленные биты классовых нейронов
и сохраняет многобитный ответ как неоднозначный. Это контроль классификатора,
а не дополнительный режим алгоритмов TimeLearner.

`python -m Scripts.StructTrain.TimeLearner.acceptance_primary REQUEST.json`
сохраняет закрытые проверки Git migration CLI и перенесённых readers во
внешнем архиве. Декларация задаёт точные source/control commits, тип проверки,
пределы выходов и действующие Main/Data2 реестры. Коллектор включает повторно
использованные Git-пакеты из прежнего корпуса, контрольные Git-комплекты и
исходные квитанции. Это архив метаданных проверки: он не выполняет старые
скрипты, не меняет источники и не подтверждает целиком этап миграции.
Фактические Native-опыты сохраняются своими специализированными коллекторами.

Для большого уже проверенного JSON-пакета доступен отдельный транспорт
`python -m Scripts.StructTrain.TimeLearner.json_transport SOURCE DESTINATION
--expected-bytes BYTES --expected-sha256 RAW_SHA --manifest MANIFEST`.
Размер и raw SHA берутся из исходной записи артефакта. Удаляются только
пробелы JSON вне строк; содержимое строк, числовые токены, параметры и вся
история сохраняются. Исходный файл не изменяется. Это не валидатор модели:
перед Test обязательны штатное строгое чтение, проверка semantic package SHA
и связи с исходным исполнением. Новый файл и `.pending` не перезаписываются;
после ошибки неполный `.pending` не является опубликованным пакетом.

Для записанного `physical-model-evaluate` предусмотрен тот же построитель
графиков: `report EVALUATION.json --format physical-model-evaluation
--model MODEL.json --output NEW_DIRECTORY`. Он использует строгий DATA-scorer,
сохраняет исходные наблюдения и модель, строит все пары паттерн/сома, общую
временную серию и фактический LT-потенциал с входными импульсами. Обзоры и
увеличения не прореживают отсчёты. `report RUN_MANIFEST --format pipeline-run`
также различает эту операцию. DATA-отчёт не подтверждает исходное обучение,
импорт модели, калибровку либо независимость Test. Полная галерея хранится
в кэше сервера; в Git — текст и проверенные ссылки на общий архив.
Адаптер от20.11.2026 уже применён к настоящим Console DATA в принятых
[восьмидесяти реакциях](../../../Docs/StructTrain/TimeLearner/Actual80IndependentReadersAndFigures-20261203.json)
и последующих полных Test. Проверенный объём указан в отдельных квитанциях;
изменение Python не обновляет runtime выполняющихся заданий.

Для визуального разбора сохранённого полного Train-пакета предназначен модуль
`python -m Scripts.StructTrain.TimeLearner.composite_training_temporal NATIVE OUTPUT
--groups 12 14 18`. Числа — позиции записей в measurement archive, начиная с 1;
их выбирают явно по журналу обучения. Запускать в owned analysis job на сервере.
До построения проверяются весь model package, summary и все внешние primary CSV.
Для каждой выбранной группы и каждой сомы строятся обзор и увеличенный фрагмент
в PNG/SVG/PDF: полная пачка до/после и каждый omission control, с собственными
фактическими входными импульсами. Внутри группы масштаб Y одинаков для controls;
все отсчёты сохраняются. Полоса окна — только прогноз, она не обозначает найденный
пик. Отказы selection и исходный outcome остаются в manifest. Графики не создают
сертификат, не заменяют frozen Test и требуют визуальной проверки. Полный набор
хранить кэшем M40, в Git — текстовое описание и проверенные ссылки на primary data
и рисунки в общем архиве M40.

`python -m Scripts.StructTrain.TimeLearner.candidate_window_diagnostic_replay
NATIVE OUTPUT.json --groups 12 14 18` независимо пересчитывает геометрию исходного
окна и полного сохранённого окна. Поддерживается остановленный candidate-window
package6; до пересчёта проверяются package/summary и все внешние CSV. Это post-hoc
DATA-анализ без запуска модели: он не меняет Train, references или сертификат.
На фактическом Classic N4 L=54 полное окно даёт ambiguous вместо исходного missing.
Для composite/candidate-window режим AdvanceUnassignedBurst пока не реализован:
существующий режим относится к scalar/burst-пути. Runtime2 явно отвергает такую
настройку; требуется новый типизированный контракт, а не обход проверки parser.

Для сохранения закрытых заданий Linux `owned_python_job` поддерживает отдельную
операцию `closed-primary-bundle` с привязанным SHA-256 manifest. Manifest задаёт
полное множество файлов и glog-алиасов, точные kernel bindings всех сохранённых
owned units и явные ограничения размера. Коллектор проверяет полное пространство
имён и закрытие units до и после потокового создания lossless `primary.tar.xz`.
Исходные файлы и результаты не изменяются; неизвестные ссылки, добавленные файлы,
живые процессы и изменения первичных данных запрещают итоговое подтверждение.
`primary-bundle-proof.json` подтверждает сбор байтов и закрытие процессов:
он не подтверждает сходимость, научный PASS или публикацию в Git. Независимая
проверка восстановления и Git closure остаются отдельными обязательными шагами.
Windows этой операцией пока не поддерживается.

Для staging закрытого Python-пакета использовать `closed_python_validation stage
CLOSED_CACHE --repository REPOSITORY --publication-output NEW_REPORT_DIRECTORY`.
Команда сохраняет payload в общем архиве M40 и передаёт Git только metadata
и проверенные ссылки. Старый режим staging сырого primary.tar.xz прекращён.
Полные команды и политика: [внешний архив](../../../Docs/StructTrain/TimeLearner/ExternalExperimentArchive.ru.md).

`stock-candidate-window-study prepare COLD_CHARACTERIZATION --runtime-manifest RUNTIME
--output JOBS` создаёт два stock N4/N1 cold7 задания по проверенным начальным
наблюдениям. `preflight JOBS` и `train JOBS` требуют явные `--case`, `--controller`,
`--runtime-manifest`, `--output`. Новое обучение само захватывает per-input references;
характеристика задаёт только proposal windows. Исходный SyncTolerance=.02 сохранён.
Линейный прогноз задержки является гипотезой; его нельзя считать измерением или
доказательством сходимости. Версии плана и выполненные проверки необходимо
сопоставлять по фактическим source/runtime/job bindings конкретного запуска.

`stock-candidate-window-study prepare-full-window COLD7_PLAN --runtime-manifest
RUNTIME --output JOBS` создаёт N1 plan3/configuration8 с полной областью
наблюдения кандидата; reference capture windows остаются исходными.
`stock-candidate-window-study prepare-N0 FROZEN_N1_PLAN --runtime-manifest
RUNTIME --output NEW_JOBS` принимает именно такой plan3 и создаёт отдельный
N0 plan4. У неопорных входов Ns=1..128, каждый Rs фиксирован в собственном
исходном значении; опорный вход N−1 не меняется. Физический cold graph,
паттерн, частота, допуски и общие бюджеты сохраняются. Это новый fingerprint
условия, не импорт обученной N1-модели. Имена N0 cases:
`Classic-stock-cold8-N0` и `Branch-stock-cold8-N0`.
Последующие `preflight`/`train` выполняются через owned controller с явными
bindings. До Train необходим настоящий native preflight; успешное чтение
декларации не подтверждает сходимость или фактическое изменение Ns.
[Постановка и текущая серверная приёмка N0](../../../Docs/StructTrain/TimeLearner/StockNormalizationControl.ru.md).

Для новых Train явно задавать `--finalization-seconds 300`: внешний timeout
процесса становится native search wall budget +300 s. Сам бюджет поиска,
конфигурация модели и допуски не меняются. Запас покрывает запуск процесса,
завершение текущего управления и экспорт диагностического состояния; он не
гарантирует экспорт при зависании или иной ошибке. `execution-limits.json`
записывает оба ограничения, фактический timeout также находится в process request.
Без флага сохраняется исторический режим одинаковых deadlines. Для `prepare`
и `preflight` ненулевой запас запрещён как неиспользуемый фактор. Внешний
controller budget следует назначать отдельно, учитывая также последующий аудит
primary data. [Завершённый Classic cold4 с отдельным allowance и полным DATA
аудитом](../../../Docs/StructTrain/TimeLearner/ValidationPlans/M40N1CoupledClassicCold4A1-20261114/RESULT.ru.md)
подтверждает этот путь на указанном снимке. Равные deadlines остаются риском
постановки; причинная роль в конкретном старом timeout требует его собственного
контроля и не выводится из более позднего успешного завершения.

`stock-cold-characterization prepare --topology both --output JOBS` объявляет
восемь диагностических проб свежей `NSPNeuronGen`: Classic/Branch × четыре
закреплённых импульса. `run --source JOBS --runtime-manifest RUNTIME.json
--controller OWNED_CONTROLLER --output RESULT` использует native `probe` и
managed leases. Проверяются эффективная stock-физика без LT-мембраны,
неизменность графа и первичные данные. Это не Train: широкое диагностическое
окно не становится окном обучения, а невалидное назначение пика сохраняется
отдельно. Применение на сервере требует отдельной runtime-приёмки.

`stock-phasea-preflight BUNDLE --runtime-manifest RUNTIME.json --output NEW_DIRECTORY`
создаёт native stock `NSPNeuronGen` без LT-мембраны для Classic/Branch с четырьмя
входами и проверяет эффективную физику до Train. [Протокол](../../../Docs/StructTrain/TimeLearner/StockPhaseAPreflight.ru.md).

`phasea-matrix --bin-repository BIN --output NEW.json` извлекает все четыре ISI
и метки восьми паттернов из точного исторического Bin Git commit. Исторические
response metrics не импортируются, scheduler/ITI этим не воспроизводятся.

`stock-threshold-study prepare/run/analyze/failure-report` проверяет четыре холодных stock
условия на одном immutable runtime: Classic/Branch ×0.0117/100. Для100 нужен
явно поддерживающий ModelSpec2 SDK; это отдельный construction parameter,
не скрытый legacy knob. [Протокол](../../../Docs/StructTrain/TimeLearner/InitialThresholdConstruction.ru.md).

`stock-stopped-evaluation prepare/run/analyze/report` использует полные фактические
остановленные модели и восемь исторических паттернов с новым reset-per-trial
протоколом. Опубликованы32 пробы без нового Train/калибровки,5+6 readers;
TP/FP здесь означают любой спайк за полное окно2s. Незавершённый Train не становится
успешным обучением. `report` строит80 trial-soma pairs; render и3 report readers
пока ожидают серверного выполнения. [Данные, CLI и ограничения](../../../Docs/StructTrain/TimeLearner/StockStoppedEvaluation.ru.md).

`n1-protocol-study prepare/run/analyze/report` — заранее объявленная проверка двух
сохранённых N1-кандидатов при фиксированных порогах, разных порядке, Reset и
полных окнах. Это same-matrix candidate probe без повторного обучения или
подбора порога; не independent Test. [Протокол и ограничения](../../../Docs/StructTrain/TimeLearner/N1ProtocolRobustness.ru.md).
Для `run SOURCE_BUNDLE --runtime-manifest ORIGINAL_RUNTIME.json --source-evidence FULL_SHA --output NEW_DIRECTORY`
обязательны исходный runtime и полный Git SHA доказательства. `analyze STUDY --output NEW.json`
повторно проверяет полные данные и пересчитывает метрики. Серия завершена:
528 полных проб и5/5 readers; временные отчёты для792 пар и3/3 report readers.
Выбранные28 PNG непосредственно просмотрены; полный ручной просмотр кэша не заявлен.
Это изменённый двухвходовый профиль с LT-мембраной, не stock-модель августа.
Нулевого FP при target hit не получено; научные ограничения приведены в протоколе.
`report STUDY --output NEW_CACHE` строит все временные графики сом и фактических
входных импульсов, overview/zoom и общее оглавление условий; полный cache хранится на M40.

Import не запускает эксперименты. Реализованы `inventory`, native-подмножество
`analyze`, `report`, `bundle`, `publish`, `history resolve` и анализ измерений
`calibrate run/select/confirm`, owned `train/export/evaluate` и portable
`analyze --format pipeline-run`. Runtime/process supervisor также имеют module CLI.
Добавлены scoped `prepare` (декларативная размерная матрица) и `preflight`
(эффективная native-модель без Calculate); адресная normal/ASan приёмка
завершена: по32 размерных случая и20 reader/prepare checks,46 одинаковых
начальных моделей между workers. Общий prepare для всех profiles/modes, сквозной scheduler
и полная миграция остаются открытыми. [Контракт](../../../Docs/StructTrain/TimeLearner/NativePreflight.ru.md).

Активный анализатор старой Branch schema-1 телеметрии перенесён из Bin:
`analyze DYNAMICS.log --format branch-dynamics --time-step-hz 2000 --output NEW.json`.
Работа возможна из другого cwd при установленном пакете или явном PYTHONPATH
корневого checkout. Нет sys.path-патчей на Bin и работы при import. Результат
descriptive-only (`validity=unknown`, без recognition verdict); local gain не
подтверждает устойчивость всей модели, envelope не задаёт её rest state.
Повреждённый SynapticInputs не превращается в укороченный корректный вектор.
Для этой команды нужен закрытый неизменяемый файл: изменение во время чтения
отвергается, существующий output сохраняется.
[Контракт миграции](../../../Docs/StructTrain/TimeLearner/BranchDynamicsMigration.ru.md).

`publish` принимает schema 2 с explicit push transport и обязательной проверкой
checksum inventory по committed blobs. Producer helper умеет явно добавлять
selected ignored/sparse artifacts. [Контракт, ограничения и приёмка](../../../Docs/StructTrain/TimeLearner/GitArtifactPublication.ru.md).

Добавлен `posttune JOB.json --source-solo CASE_learned_state.json --runtime-manifest
RUNTIME.json --wall-seconds 900 --output NEW_RUN` и portable
`analyze NEW_RUN/run-manifest.json --format posttune-run`. Он использует реальную
Console-операцию `--timelearner-posttune` и общий owned runner калибровки, а не
однократную генерацию кандидата. Сборка Console подтверждена; полный корпус
18 новых jobs и регрессии прежней calibration operation ещё проходят приёмку.
Условия и ограничения — в [контракте измерительного PostTune](../../../Docs/StructTrain/TimeLearner/NativePostTuneController.ru.md).

`report TRANSACTION.json --format posttune-transaction --source-solo
CASE_learned_state.json --output NEW_CACHE` строит графики всех завершённых
weight matrices и actual threshold-grid/fresh-confirmation. Полные cache
сохраняются на Data M40; в Git включаются компактные первичные данные/метаданные
и выбранные проверенные рисунки. Этот renderer не превращает подбор параметров
в independent Test и сохраняет partial probes без выдуманных полных графиков.

```text
python -m Scripts.StructTrain.TimeLearner analyze record.json --format domain
python -m Scripts.StructTrain.TimeLearner analyze trial.json --format probe --trace trial.csv
python -m Scripts.StructTrain.TimeLearner analyze case_learned_state.json --format learned-solo
python -m Scripts.StructTrain.TimeLearner analyze case_stopped_state.json --format stopped-solo
python -m Scripts.StructTrain.TimeLearner analyze case_recognition_state.json --format recognition
```

`--output new.json` создаёт новый файл и отказывает при существующем пути.
Без этого параметра результат выводится в stdout. Ошибки дают structured
diagnostic в stderr и exit code 2. Code 0 означает завершённый анализ записи,
но не Exact, пригодность domain либо успешное распознавание: эти признаки
содержатся отдельно внутри `analysis`; `evaluation_verdict` остаётся null.
Ошибки содержимого имеют validity=invalid. Ошибка файловой операции, включая
существующий output, имеет execution=process_error / validity=unknown:
сбой записи не доказывает повреждение исходных данных.

Для исторической domain schema 1 требуется `--allow-legacy`; результат всегда
с `physics_verified=false`. Нельзя подставлять этот адаптер в другой формат.
Original primary CSV обязателен для отдельной probe; learned/stopped loaders
требуют связанные исходные пакеты по их versioned naming contract.
Recognition analysis требует исходный solo package с первичными пробами,
conversion record и declared frozen transport spec/observation/CSV schema 1.
Проверяет математику преобразования и неизменность остальных model properties;
unknown/incomplete transport не принимается. Spikes остаются unknown, а не 0;
это проверка переноса/состояния, не recognition selectivity verdict.

Для полных frozen trials общий строгий scorer доступен как
`analyze EVALUATION_SPEC --format recognition-evaluation --model RECOGNITION_PACKAGE`.
Исторический spiking CSV и полный production runner ещё не мигрированы.
Старые запускатели будут удалены после замены
их действующих функций и записи commit/blob в migration manifest.

`analyze <case_reconstruction.json> --format posttune-reconstruction` проверяет
фактический graph/heterogeneous C и полные parallel traces до/после native
реконструкции/rollback. Проверяются объявленная one-pass Dataset policy и
stimulus timestamps. Это evidence audit; native execution и научный PASS
команда не утверждает. Требуется полный комплект spec/observation/CSV файлов.

`analyze <case_transient.json> --format posttune-transient` проверяет закрытую
схему полного transient presentation, actual onsets/relative arrival windows,
сохранность training goal и raw presented ISI в каждом frame. Неполные окна,
NaN, неизвестные схемы и скрытая временная подмена запрещают valid result.
Native execution, training certificate и scientific PASS команда не утверждает.

`condition.py` — рабочий общий codec content references/ConditionSpec, matrix,
analysis и attempt identities. Это ещё не preflight/runner и не замена Bin queue.
`runtime.py` создаёт manifest schema 2: deploy/resource/compiler paths исключены
из content identity, полная provenance сохраняется. Историческая schema 1
не пересчитывается. Source 670f2ff79 прошёл 18 Python tests на каждом worker
и реальный relocation/startup A2 binary с суффиксом `.rs2`: production snapshot
сохранил fingerprint. Теперь runtime/process supervisor подключены к native
`calibrate run`; общая очередь всей кампании остаётся незавершённой.
Runtime capture включает RelWithDebInfo/Minsize и linker flags. Артефакты и ограничения:
[ConditionIdentities.ru.md](../../../Docs/StructTrain/TimeLearner/ConditionIdentities.ru.md).

`config_document.py` добавляет lossless edits существующих text leaves с полным
путём и обязательным expected-old. Numeric names `<00>` сохраняются. По семь
tests на workers и реальный native readback на M40 ASan прошли; BOM/declaration
дефект исправлен в Rdk. Это ещё не effective component preflight:
[ConfigDocument.ru.md](../../../Docs/StructTrain/TimeLearner/ConfigDocument.ru.md).

### Frozen owner observation audit

`python -m Scripts.StructTrain.TimeLearner analyze CASE_owner_recognition_state.json --format recognition-owner`
проверяет conversion/source proof, actual before/after owner/reference hashes,
полное paired waveform и negative controls. Требуются source trial JSON/CSV
и schema-2 owner observation; schema-1 prototype без hash readbacks не получает
достроенных значений. Это validation evidence, без scientific verdict и spikes.

`analyze trial.json --format recognition-trial --model recognition_state.json`
проверяет полную frozen-пробу по primary кадрам, включая реальные stimulus/LT
истории событий, counts/timestamps, onset, покрытие окна и model hashes.
Молчание может быть валидным отрицательным наблюдением. Отмена и пропуск кадров
остаются `valid_observation=false`; успешное чтение согласованного файла не
означает успешного распознавания. `evaluation_verdict` остаётся null.
Проверка одной пробы не доказывает полноту матрицы; для неё требуется ожидаемое
множество run/trial IDs и sample/label/pattern hash из job spec. Размещение
target первым в файле не требуется. Подробности и область серверной проверки —
Docs/StructTrain/TimeLearner/FrozenRecognitionTrials.ru.md в корне.

### Метрики и крупные графические отчёты

`analyze evaluation.json.gz --format recognition-evaluation --model model.json.gz`
оценивает объявленное полное множество trials по labels/IDs/hash паттерна.
Критерий окна ответа задаётся явно; early target и любой foil spike во всём
окне не скрываются. Reset policies выводятся отдельно. Глобальный scientific
verdict требует общего runner/provenance и здесь остаётся null.

`python3 -m Scripts.StructTrain.TimeLearner report evaluation.json.gz --model model.json.gz --output NEW_DIRECTORY`
создаёт переносимый diagnostic index.html, primary данные, analysis.json,
manifest и контрольные суммы. На каждую trial/soma пару — отдельные PNG
1920×960, SVG/PDF overview и zoom-панели максимум по 100 native ticks.
Рендерить на workers; требуется matplotlib. Существующий каталог не заменяется.
Открывать полный PNG или vector-ссылку для анализа деталей. Schema-1 units
помечены model units / SI unverified; финальная визуальная матрица не закрыта.
Подробности: Docs/StructTrain/TimeLearner/VisualReportRenderer.ru.md.

Обучающие native probes имеют отдельный адаптер без выдуманных target/foil labels:

```text
python3 -m Scripts.StructTrain.TimeLearner report probe.json --format probe --trace probe.csv --output NEW_REPORT
python3 -m Scripts.StructTrain.TimeLearner report report-spec.json --format probe-set --output NEW_REPORT_SET
```

`probe-set` проверяет явные trial IDs, сохраняет portable spec и использует общие
Y limits каждого soma по всем пробам. Доступны overview, 100-tick zoom и явно
подписанный detail для слабого ответа; actual input waveform берётся из CSV.
При отсутствии регистрации spikes count остаётся unknown. Полнота отдельного
subset spec не доказывает полноту кампании. Схема, данные, серверные проверки
и открытые ограничения: Docs/StructTrain/TimeLearner/NativeProbeVisualReports.ru.md.

Для явно неполной пробы используется `--format probe-diagnostic`. Набор с
schema 2 и `observation_policy=complete_or_partial` включает censored и
невалидные наблюдения с серыми неизвестными интервалами и явным качеством данных.
Пустое наблюдение не получает придуманную кривую; NaN ординаты остаются разрывами.
Полнота CSV не превращается в валидность измерения. Подробности и серверные
проверки: Docs/StructTrain/TimeLearner/PartialProbeVisualReports.ru.md.

Для полного текущего native test run используется объявленный контракт cases,
фаз и отдельных исполнений:

```text
python3 -m Scripts.StructTrain.TimeLearner report Scripts/StructTrain/TimeLearner/specs/repeat-boundary-native-v1.json --format native-test-run --artifacts IMMUTABLE_READBACK --output NEW_REPORT
```

`IMMUTABLE_READBACK` содержит `native.xml` и `native/`; выход находится вне
этого каталога. Проверяются все ожидаемые фазы, recorder counters и packets/CSV,
включая partial, warm и embedded fresh-process probes. Пропавшая фаза либо
orphan CSV не могут молча уменьшить ожидаемое покрытие. Это адаптер конкретного
native fixture suite, не замена общего experiment runner. Контракт и ограничения:
Docs/StructTrain/TimeLearner/NativeTestRunVisualReports.ru.md.

### Компактные первичные данные в Git

По выбранной пользователем политике полный PNG/SVG/PDF набор остаётся
воспроизводимым кэшем M40. В Git сохраняются lossless primary archive, модели,
конфиги, метрики/manifests и выбранные source-bound PNG:

```text
python3 -m Scripts.StructTrain.TimeLearner bundle pack-native-tests CONTRACT.json --artifacts IMMUTABLE_READBACK --selected-report COMPLETE_CACHED_REPORT --output NEW_BUNDLE
python3 -m Scripts.StructTrain.TimeLearner bundle verify BUNDLE
python3 -m Scripts.StructTrain.TimeLearner bundle extract BUNDLE --output NEW_EXTRACTED
```

`--maximum-bytes` задаёт явный budget uncompressed bytes для pack/verify/extract
(default 8 GiB). Превышение budget, повреждение payload/metadata, paths/links,
неучтённый файл или несовпадающий выбранный рисунок запрещают успешную проверку.
Из распакованных данных строится полный report версией renderer из manifest;
научный verdict не следует из наличия архива. Контракт и scope:
Docs/StructTrain/TimeLearner/CompactArtifactBundles.ru.md.

### Git closure publication

`python3 -m Scripts.StructTrain.TimeLearner publish publication.json --root CHECKOUT --output NEW_RECEIPT.json`
публикует подготовленные commits всех сабмодулей, затем корня, без force и
переписывания истории. Проверяет committed gitlinks/.gitmodules, чистые exact
checkouts, локальные branch tips и фактические remote tips. Любая ошибка
останавливает дальнейшую публикацию; receipt отделён от научного verdict.
Spec/receipt хранить вне публикуемого checkout. Полный контракт и ограничения:
Docs/StructTrain/TimeLearner/GitClosurePublisher.ru.md. Это ещё не сквозной
experiment runner, очереди или доказательство полноты артефактов эксперимента.

После сбоя Linux publisher используйте отдельную команду
`python3 -m Scripts.StructTrain.TimeLearner publish-recover --root CHECKOUT --output NEW_RECOVERY_RECEIPT.json`.
Она не выполняет push: проверяет kernel guard, host/boot/PID/start и inode,
сохраняет прежнего владельца и отказывает при живом Git-процессе. Старый
PID-only lock или неизвестный формат требуют отдельной проверки.
Контракт и серверные fault tests:
Docs/StructTrain/TimeLearner/PublicationLockRecovery.ru.md.

### Процесс задания

`python3 -m Scripts.StructTrain.TimeLearner.process_runner --runtime-manifest runtime.json --working-directory RUNTIME --output NEW_ATTEMPT --wall-seconds 60 -- ARGUMENTS`
запускает объявленный executable, проверяет runtime, сохраняет PID/start/boot
identity, mappings, логи и результат. Timeout/cancel сигнализирует принадлежащему
заданию процессу через pidfd. Cancel — файл NEW_ATTEMPT/cancel.request.
`inspect_attempt` возвращает unknown при исчезновении процесса без результата;
не перезапускать job автоматически из-за обрыва наблюдения. Пока ownership
охватывает только launched executable, не fork/daemon tree. Контракт и
оставшиеся ограничения: Docs/StructTrain/TimeLearner/OwnedProcessSupervisor.ru.md.

### Измеренный порог

```text
python3 -m Scripts.StructTrain.TimeLearner calibrate select SPEC.json --measurements SEARCH.json --source-solo CASE_learned_state.json --output NEW_SELECTION.json
python3 -m Scripts.StructTrain.TimeLearner calibrate confirm SPEC.json --measurements SEARCH.json --source-solo CASE_learned_state.json --selection NEW_SELECTION.json --confirmation FRESH.json --output NEW_CONFIRMATION.json
python3 -m Scripts.StructTrain.TimeLearner report EVALUATION.json --format threshold-candidate-evaluation --model CANDIDATE.json --output NEW_CACHE
```

Это анализ реальных native measurements и диагностические рисунки. Команды
не исполняют Train, не устанавливают calibrated state в learner и не подтверждают
native import. Положительное подтверждение требует полной свежей матрицы с
отдельным run ID; silence, пропуски и search reuse не превращаются в успех.
Выбранный порог сам по себе ещё не является результатом калибровки.

SEARCH/FRESH — descriptor `timelearner_threshold_measurement_set`, schema 1:
`measurements` содержит `candidate`, `evaluation` (относительные пути внутри
каталога descriptor) и `execution` (attempt_id, clock_id, stage, selection_sha256).
Подтверждающий descriptor содержит ровно один measurement. Первичные observations
допускают JSON.gz; источники learned-state проверяются по настоящим sibling CSV.
Ошибки дают code 2 без положительного результата; NonSeparable или BudgetExhausted
являются допустимыми результатами анализа, различимыми в JSON при code 0.
Существующие выходные файлы не заменяются.

Обычный recognition-evaluation scorer намеренно отвергает threshold candidates:
для них существует отдельный calibration scorer. Candidate report явно помечен
диагностическим, не сертифицирует обучение или scientific Test. Подробный контракт:
Docs/StructTrain/TimeLearner/NativeThresholdCalibration.ru.md.

`analyze ASSESSMENT.json --format native-calibration-assessment --evaluation EVALUATION.json --model CANDIDATE.json --source-solo CASE_learned_state.json`
сопоставляет native response assessment с первичными observations и общим scorer.
Проверяются полный набор, label/ID, reset policies, все spikes и response windows;
true/false вместо числовых полей отклоняются. Raw observation auditor v2 требует
ровно один отсчёт на native tick и различимый dt. Статус исполнения simulator
и commit калиброванной модели этой командой не подтверждаются.

`analyze CALIBRATED.json --format calibrated-state --source-solo CASE_learned_state.json`
проверяет proof сохранённого `timelearner_calibrated_recognition_state`:
две успешные полные матрицы выбранного candidate, fresh run, raw observations,
source CSV и точное сохранение физического графа. Это анализ сохранённых данных;
команда не исполняет native import, не проверяет всю сетку и не запускает Test.

`recognition-evaluation` и обычный `report` принимают такой calibrated package,
повторно проверяют proof и оценивают новые полные observations тем же scorer.
Calibration run нельзя выдать за новый frozen evaluation run. Результат отдельно
содержит calibration evidence consistency и свежие response metrics; statistical
independence и partition separation автоматически не подтверждаются.
Сам отчёт остаётся диагностическим и не создаёт новую калибровку.
Native selection/commit/rollback доступен через `calibrate run` ниже. Его
адресная приёмка не заменяет полный PostTune и научную матрицу режимов.

Renderer entry points заранее проверяют headless matplotlib/Agg и Pillow до
создания report directory. Недостающий backend даёт структурированный отказ,
не оставляя partial report из-за этой ошибки. Manifest сохраняет фактический
Python executable и версии matplotlib/Pillow. На M40 используется существующий
`/media/user/Data/TimeLearnerRefactor/plot-venv-a1/bin/python`; system Python
этого сервера не содержит matplotlib. Interpreter нового worker должен быть
явно выбран и проверен; старый системный путь не является его настройкой.

### Native calibration transaction evidence

`analyze TRANSACTION.json --format calibration-transaction --source-solo CASE_learned_state.json`
проверяет полный записанный grid через общий scorer, sole-edit derivation и
source primary CSV. Свежая confirmation привязана к выбранному кандидату,
источнику, всему завершённому поиску и заранее объявленному design.
Частичный grid не даёт calibrated verdict; NonSeparable отличается от
BudgetExhausted. Cancelled/Failed/RecoveryRequired — diagnostic-only; проверка
не подтверждает физический rollback или подлинность native исполнения.

Это анализ фактических результатов `NativeThresholdCalibrationTransaction`.
Для запуска служит отдельный `calibrate run`; полный Train→Test pipeline и
интеграция общей очереди остаются открытыми.

`report TRANSACTION.json --format calibration-transaction --output CACHE_DIR`
строит все завершённые candidate matrices и fresh confirmation: каждый
паттерн и все soma channels, фактические входные импульсы, native-resolution
overview/zoom/series в PNG/SVG/PDF. Пороговые данные остаются calibration
diagnostics. Незавершённые пробы сохраняются как первичные данные, но не
выдаются за полную реакцию. Backend и raw evidence проверяются до создания
каталога. Полный отчёт предназначен для M40 cache; в Git сохраняются compact
primary и выбранные рисунки согласно общей политике.

### Production native calibration

```text
python3 -m Scripts.StructTrain.TimeLearner calibrate run JOB.json \
  --source-solo SOURCE_learned_state.json --runtime-manifest runtime.json \
  --wall-seconds 600 --output NEW_ATTEMPT
python3 -m Scripts.StructTrain.TimeLearner analyze \
  NEW_ATTEMPT/run-manifest.json --format calibration-run
python3 -m Scripts.StructTrain.TimeLearner report \
  NEW_ATTEMPT/run-manifest.json --format calibration-run --output NEW_M40_CACHE
```

JOB schema 1 содержит полный source recognition package, явные thresholds,
maximum_candidates, ordered NativeCalibrationRequests, response criterion,
одну частоту дерева, maximum_model_ticks и canonical SHA. Preflight проверяет
исходные primary CSV/JSON; worker сохраняет их snapshot, исполняет стандартную
Console через pidfd supervisor и связывает итоговую модель с полным grid,
fresh confirmation, runtime/process и hashes кода анализа. Повторное использование
output запрещено. Подменённые declarations/model/provenance отклоняются даже
после пересчёта внешних hashes.

Model-tick budget и wall timeout различаются. Первый даёт диагностическую отмену
с восстановлением source; незавершённый процесс не получает calibrated claim.
Portable audit проверяет согласованность, не подлинность чужих execution records.
Калибровка не повышает source Train до Exact и не подтверждает independent Test.
Source этих контрольных моделей имеет search_unresolved. Runtime mappings —
стартовый снимок процесса, без обещания полного позднего plugin census.
Контракт, ограничения и адресная приёмка:
[NativeCalibrationWorker](../../../Docs/StructTrain/TimeLearner/NativeCalibrationWorker.ru.md).
# Native Train/export/evaluate

Добавлены production команды `train`, `export`, `evaluate` и
`analyze --format pipeline-run`: [контракт, CLI и ограничения](../../../Docs/StructTrain/TimeLearner/NativePipelineWorker.ru.md).
Завершение exit0 отдельно от операционной диагностики: ERROR или неизвестный
stderr запрещают положительный pipeline audit. Первичные потоки и данные
сохраняются; [политика и проверка реального Classic-6](../../../Docs/StructTrain/TimeLearner/OperationalDiagnostics.ru.md).
Это отдельные owned Console операции с immutable runtime и сохранёнными primary
data, без шаблонного Test fallback. Первый выпуск требует optional modes Off
и reset-per-trial evaluation. Общая очередь и полная матрица остаются открытыми.

## Адресный анализ native ModelArchive transfer

Для schema1 characterization fixture поддерживается отдельный модуль:

```sh
python3 -m Scripts.StructTrain.TimeLearner.archive_transfer_reports --input /path/to/immutable/run --output /path/to/new/report --plots
```

Он требует все12 условий transfer, успешные native16/unit10 receipts и полные
source/import данные. Проверяются native clock, actual synapse input,
Soma2.SumPotential, отдельный ExcChannel.Output, точные matrix references и
semantic identity/images. Неизвестная схема, неполное окно или несогласованность
блокируют положительный audit. Historical pre-schema fixtures не дополняются
придуманными timestamps или complete=true.

Рисунки показывают реальный выход $.Soma2 с наложенным входом; shared scale и
100-tick tiles сохраняют детали. Один выходной ряд не переименовывается в Soma1.
Это проверка переноса одной импульсной characterization пробы, не восьмипаттерновая
классификация и не mid-probe checkpoint. Full figure cache хранится на M40,
в Git публикуются сжатые primary, метрики и выбранные проверенные изображения.
Границы и receipts: Docs/StructTrain/TimeLearner/ArchiveF64Precision.ru.md.



Для source-only проверки переноса scripts доступен `history verify-migration`:
Full root SHA и новый output receipt обязательны; для sparse worktrees нужны
явные пути repository handles.
Проверяются все manifest records по immutable Git blobs и точным gitlinks;
архивные программы не исполняются. Это проверка retrieval/absence/replacement,
не полнота migration и не numerical/runtime parity. Контракт:
[ScriptMigration](../../../Docs/StructTrain/TimeLearner/ScriptMigration.ru.md).
# Контроль полного переноса ModelSpec1/2

`python -m Scripts.StructTrain.TimeLearner model-spec-transport prepare REPO --output PREPARED`
восстанавливает из закреплённого Git-коммита положительное production N1
задание и его первичные данные, сверяет все hashes и реальные Exact certificates.
До Train объявляются четыре jobs Classic/Branch × ModelSpec1/2; схема2
добавляет только construction threshold1. Физика, протокол, bounds и допуски
сохраняются. Это двухвходовый инженерный LT-профиль, не stock физика августа.

`python -m Scripts.StructTrain.TimeLearner model-spec-transport run PREPARED --runtime-manifest RUNTIME --output RUN`
выполняет штатные Train/export, измеренное предложение сетки порогов, native
calibration с fresh confirmation и импорт полного пакета в новый Console
с frozen target/foil probes. Пара[.01,.03]/[.01,.24] объявлена до Train;
калибровка same-matrix и не доказывает независимый научный Test.
Незавершённое обучение и NonSeparable не создают успешный transport verdict.

`--completed-prefix PREVIOUS_RUN` разрешает продолжить только с закрытых
операций того же job/runtime. Manifest, primary closure и фактический runtime
проверяются повторно, на Linux проверяется PID/start_ticks. Reuse явно
фиксируется отдельно от новых native процессов; середина пробы не поддержана.
# Диагностика границы stock-обучения

`stock-threshold-study failure-report STUDY --output NEW_CACHE` строит графики
терминальной невалидной пробы и предшествующей валидной пробы того же входа
для всех четырёх stock-условий. Используются сохранённые JSON/CSV, без запуска
моделей; все сомы и фактические входные импульсы, общие оси и native zoom.
[Контракт, проверка волн и ограничения](../../../Docs/StructTrain/TimeLearner/StockFailureBoundaryReports.ru.md).



Отчёт изменения выбранного C-интервала создаётся штатной командой:
`report CASE_capacitance_region_region.json --format capacitance-region --output NEW_M40_CACHE`.
Сначала проверяются effective C0/child physics и полный набор before/after проб
каждого входа. Отчёт сохраняет проверенный portable snapshot, метки phase/input,
все записанные soma и реальные input pulses с исходным шагом, общие Y limits
внутри сравнения и дополнительные detail views. Это characterization штатной
пачкой, не классификация полной матрицы и не сертификат сходимости.
Полный кэш хранится на M40 Data; визуальная приёмка и выбранные рисунки отдельно.
Серверный render gate использует `tests.test_capacitance_region_reports` с
`TIMELEARNER_CAPACITANCE_REGION_DIR` и новым
`TIMELEARNER_CAPACITANCE_REGION_REPORT_CACHE`; декларация3 tests/32 trials/48
trial-soma pairs требует actual восьми native fixtures, а не синтетических копий.
Пока gate не выполнен, наличие команды не означает проверенный отчёт.


Полная история C-search визуализируется командой
`report CASE_stopped_state.json --format capacitance-search --output NEW_M40_CACHE`
(также поддерживается completed learned state). Перед построением проверяются
package, summary, C-state/history и все первичные JSON/CSV; отчёт работает по
portable проверенному snapshot. Каждая проба связана с phase/input, точным
model revision и C witness, включая transient кандидатов после последующего
восстановления лучшего состояния. Общие Y scales и detail views формируются
production probe-set renderer. Это все записанные training probes; отдельные
полные реакции на каждый classification pattern по-прежнему обязательны для
научного Test. Полный figure cache остаётся на M40 Data.
`tests.test_capacitance_search_reports` требует четыре actual activation cases
и persistent `TIMELEARNER_CAPACITANCE_SEARCH_REPORT_CACHE`; ожидаемая матрица
48 trials /72 trial-soma pairs ещё требует серверной render/visual проверки.


C-search render-v3 построил все48 actual probes/72 soma пары, но gate остался
failed: test ошибочно требовал присутствия fallback phase search probe, хотя
все12 trial каждого реального case уже относятся к reference, candidate,
candidate anchor либо final verification. Исправлен exact expected phase set
этого corpus; renderer и аудитор не ослаблены. Результат и рисунки v3 сохраняются,
новая проверка/прямой просмотр требуются до visual acceptance.

Подробный контракт и границы: [C-search temporal reports](../../../Docs/StructTrain/TimeLearner/CapacitanceSearchVisuals.ru.md).

`analyze INPUTS.json --format legacy-statistic-traces --output NEW.json` — строгий описательный адаптер числовых StatisticLog; явные layout/width/hash, без trial или training PASS. [Схема и область](../../../Docs/StructTrain/TimeLearner/LegacyStatisticTraceReader.ru.md). Elder12/12 и M40 12/12 приняты; это не сертификат обучения.

Managed pipeline schema2 добавляет вычисляемый ConditionSpec и journal binding; schema1 сохраняет historical operational semantics. [Схема, границы и pending приёмка](../../../Docs/StructTrain/TimeLearner/PipelineConditionBinding.ru.md).

`python -m Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence --supervise REQUEST.json`
ожидает точного владельца полного аудита Linux Train и затем выполняет
штатный импорт DATA, восемь baseline-реакций, предложение одного порога
и реальный пороговый повтор. Новый Train не запускается. Все четыре фазы
имеют отдельные ограниченные группы владельца и нативного потомка;
используются production native pipeline, ConditionSpec и первичные аудиторы.
Это Same-Matrix diagnostic, не независимый Test и не сертификат сходимости.
[Точная постановка и незавершённая приёмка](../../../Docs/StructTrain/TimeLearner/ClassicRoundRobinRecognitionContinuation-20261125.ru.md).

`python -B -m Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery REQUEST.json`
пересчитывает закрытые16/32 последовательности по внешнему первичному
архиву и строит полные Soma/LT-графики без запуска модели. Вызывать
в объявленной4-ГиБ группе с отдельным IO-резервом; полный кэш находится
на disk2tb, локально сохраняются компактные результаты.

Request schema1/2 сохраняют `dereferenced-glog-aliases-v1`. Schema3
требует явное `restoration_compatibility`: этот adapter либо
`retain-regular-glog-aliases-v1`. Последний сохраняет все регулярные
байты, включая логи прерванной попытки без обычного owner manifest;
он не восстанавливает отсутствующего владельца или исходную symlink.
Новая policy допускается только для свежего восстановления. Не менять
schema или policy старого запроса ради переоценки его прежнего отказа.
Размеры, SHA, полнота наблюдений и аудит фактических модели/порога
сохраняются в обоих режимах.
[Схема, принятые проверки и ограничения](../../../Docs/StructTrain/TimeLearner/BalancedOrderArchiveAndReader-20261201.ru.md).
