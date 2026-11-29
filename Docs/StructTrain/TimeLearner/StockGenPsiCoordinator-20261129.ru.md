# Bounded партии stock Gen/PSI

`Scripts/StructTrain/TimeLearner/stock_gen_psi_coordinator.py` составляет
существующие Linux production операции в последовательность полного
исследования одного условия. Действующие очереди и SDK он не меняет.
Реализация подготовлена для серверной приёмки; локального выполнения
моделей, native/integration tests и изменения Git не было.

## Две операции и ограничение24 часа

Request schema1 имеет operation `admission` либо `cases`.

- `admission` — отдельная попытка: шесть preflight,48 коротких cold controls,
  полный аудит эффекта PSI, запись shared-admission и публикация первичных
  байтов. Train в этой операции запрещён.
- `cases` — новая попытка с отдельным job_id, новым output и ссылками на
  закрытый shared-admission и terminal предыдущих партий. По умолчанию
  выбирается один следующий неисполненный case. `case_subset` позволяет
  явно выбрать уникальное подмножество; оно всё равно должно помещаться
  в реальные объявленные бюджеты и24 часа.

`matrix_id` стабилен для всех партий; полный реестр всегда содержит
Classic/Branch × Rs × Gen/Preinh2,5/Preinh10 при2000Гц. По каждой партии
сохраняются case_subset, previously_attempted, unexecuted и unaccepted cases.
Уже завершённое или неудавшееся предыдущее обучение автоматически не
повторяется. Ошибка postprocessing не превращается в команду нового Train.
`case_attempted=true` требует настоящего owned native Train launch receipt
с точным binding, job и runtime. Атомарные отказы `reserve` по capacity
или конфликту повторяются в пределах общего `capacity_wait_seconds`.
Если native Train не запускался, результат — `operational_preparation_error`,
`case_attempted=false`, `cell_unexecuted=true`; партия останавливается,
а новый job_id может выбрать этот же case. Наличие пустого output и
`closed(empty)=true` доказательством запуска не считается. Неизвестное
состояние launch требует отдельного разбора, не автоматического повтора.

Минимальный whole budget складывается из всех реально объявленных фаз:

```text
admission: 6*preflight_wall + 48*control_wall
cases:     N*(train_wall + 3*evaluation_wall + 2*3600)
обе:       postprocessing_wall + archive_wall + capacity_wait
```

Число3600 — настоящий текущий предел одной production conversion/threshold
операции, его нельзя объявить900 без изменения поддерживаемого API.
При controls900с общий admission может занимать43200с плюс preflight,
reader, ожидание и публикацию. Он не совмещается с Train той же попытки.
В cases учитывается подтверждение выбранного порога; отрицательный исход
может выполнить меньше фаз, однако заявленный максимальный бюджет
не уменьшается задним числом.

`maximum_whole_seconds` не превышает86400. Фактический contained owner
должен иметь достаточный остаток собственного lifetime с запасом60с,
точно совпадающие memory/tasks limits и тот же PID/binding. Лимит backend
не расширялся. Ожидание capacity имеет один совокупный предел на попытку.
`postprocessing_wall_seconds` исполняется как отдельный совокупный deadline:
monitor включает его по закрытому process/result перед штатным аудитом
`run_job`, затем тот же предел покрывает дополнительный полный аудит и
проекцию. При исключении deadline снимается, затраченное время сохраняется;
primary lease освобождается только при закрытом native и безопасном RSS.

## Исходные условия и общий допуск

Декларации создаёт `stock_gen_psi_matrix.declare_matrix` из точных байтов
двух исходных заданий. Обязателен явный
`profile_family_intervention='fast3_to_stock_gen_psi_v1'`.
Первоначальные file/job/configuration SHA256 сохраняются. Запускавшийся
TLNativeFast3F2000_Neuron не переименовывается в stock Gen: у нового
семейства иные общие C и DissociationTC, и оно имеет собственные Gen-базы.

Поддержаны training job1, configuration9/base8, ModelSpec2 и окно2
`declared-native-envelope-window-v2`. Используются штатные
NSPNeuronGen/NSPNeuronGenPreinh2_5/NSPNeuronGenPreinh10_0 и
profile_archives=[]; родительские physics overrides не добавляются.
Точные параметры и источники приведены в
[постановке блока](StockGenPsiBlock-20261129.ru.md).

Общий допуск вызывает настоящие `native_pipeline_worker.run_job`,
`stock_gen_psi_matrix.audit_preflight` и `audit_dynamic_controls`.
Реальный PSI readback и полные реакции проверяются по всему графу и всем
каналам; синтетические fixtures не являются доказательством действия фактора.
У всех шести conditions сохраняются полный scientific payload и fingerprint,
включая effective graph, runtime content, search/outer execution limits,
восьмёрку паттернов и явную смену семейства.

Shared-admission подписан, связан с immutable request, matrix input digest,
исходными file records, runtime, точными54 manifests и шестью fingerprints.
Reuse требует закрытия исходного Python owner с точным kernel binding и
всех его поздних native groups, включая Train/Test и edit-процессы.
Все54 старых manifests и первичные файлы заново проверяются штатным
аудитором. Новый контрольный расчёт при этом не выполняется. Оригинальные
файлы и их архивное владение не меняются. Несовпадающие исходники,
runtime/config/conditions, текущий живой либо неизвестный owner отвергаются.

## Полная цепочка одного case

После допуска очередной партии:

1. Настоящий `run_job('train',...)` с bound_cgroup policy; закрытие группы
   и штатный `audit_run_manifest`.
2. Полный `audit_execution('train', native, actual_job)`, проверка исходной
   identity против собственного preflight, `audit_uniform_profile` для
   фактического terminal package и выросших сегментов.
3. `physical_data_projection.project_file` из записанного execution.package_path
   с точными размером/SHA256. Historical state не подменяет фактический
   schema9 terminal state. Полная история остаётся отдельно.
4. `prepared_physical_export.prepare_conversion` и `run`: настоящая
   identity-конверсия solo DATA → recognition DATA с native roundtrip.
   Историческое масштабирование сопротивлений Branch N1 не применяется.
5. `run_job('physical-model-evaluate',...)` для baseline всех восьми паттернов
   при исходном пороге100, затем
   `propose_physical_same_matrix_threshold` по полностью записанной матрице.
6. Candidate: production threshold edit, фактическое подтверждение выбранного
   порога и отдельный frozen Test того же DATA. Nonseparable/unresolved:
   candidate и confirmation не создаются; исходный DATA/порог100 сохраняются
   и проходят отдельный frozen Test.
7. Portable `calibration_route`/`frozen_binding` из действующего
   `windows_closed_frequency_recognition` проверяют эту развилку и
   неизменность DATA/порога/восьмёрки. Они не вызывают Windows API.

Selected_threshold=null и actual_confirmation_complete=false сохраняются
при отрицательной калибровке. Показатели baseline, confirmation и Test
раздельны. Кандидат или административное завершение не означают успешной
калибровки. DATA не переносит сертификаты; calibration_confirmed=false.
Исторический Same-Matrix протокол не объявляется независимой оценкой.
TP/FP/FN/TN и реальные времена остаются в штатных первичных результатах.

BudgetExhausted и SearchUnresolved не требуют Exact или8/8. Явный native
model_tick_budget_exhausted может сохранять diagnostic external_stop.
Cancel, invalid_model/invalid_observation, training_start_failed, неполная
история или потеря модели при переносе не допускаются к learned claims
и дальнейшему Test этим координатором. Ошибка case сохраняется отдельно;
переход допустим только после подтверждённого закрытия его процессов.
При operational admission failure партия останавливается.

## Ресурсы и владение байтами

Все новые данные находятся вне Root/SDK: Data2/experiments/timelearner/job_id,
metadata — execution_root/readbacks/job_id; native edits используют свои
свежие requests/readbacks каталоги существующего production exporter.
Предыдущие выходы не открываются для записи или продолжения.

Primary quantity lease оплачивает только локальную запись metadata и
совокупную память controller+native. Data2 в primary scopes только reader;
сам внешний outputwrite покрывает отдельный schema4 lease. Source DATA
передаётся как source.parent directory, а file_record самого файла
отдельно сверяется до/после запуска. Это сохраняет контракт реестра,
принимающего деревья каталогов и запрещающего оплату чужой FS локальным
дисковым пределом.

Минимальная память controller зависит от операции: admission-only допускает
1ГиБ controller + неизменные8ГиБ native, то есть настоящую совокупную
quantity reservation9ГиБ для шести preflight и48 коротких L1 controls.
Для cases с Train/full-history audit минимум controller остаётся16ГиБ;
прежний admission с16ГиБ также допустим. Фактический contained controller
должен точно совпадать с request, а native budget и все capacity/ownership
проверки сохраняются. Это объявленные пределы, не измерение RSS.

`resource_registry` может указывать только непосредственно в execution_root
на `resource-reservations.sqlite3` либо
`resource-reservations-<suffix>.sqlite3`, где непустой suffix состоит из
`A-Z`, `a-z`, цифр, `_` и `-`. Политика остаётся `existing_pool_v2`:
открывается только уже существующий schema2 pool с прежними проверками
worker/filesystem/schema/capacity, без создания или изменения capacity.
Primary, Data2 volume и root volume — разные роли и разные paths.
Имя пула и controller memory не являются scientific factors:
`_matrix_input` и condition fingerprints их не включают. Shared-admission
всё равно связан с точным старым request; прежние handoff проверяются
по его исходным volume/root registries, без подстановки текущего pool.

Отдельный pool сам по себе не гарантирует общий RAM budget машины.
Для дополнительного pool на M40 caller обязан явно зафиксировать
физическое разделение32ГиБ legacy +10ГиБ auxiliary +4ГиБ system/control
и держать существующий exclusive report I/O lease на всю попытку.
Это политика данного размещения, а не универсальные ёмкости других
исполнителей. Координатор не создаёт auxiliary pool, не назначает
разделение памяти машины и не меняет работающий Count.

Root metadata и outputs conversion/threshold дополнительно покрываются одним
настоящим **whole-root schema4 disk-only lease**. Новый обязательный
`root_volume_registry` расположен в execution_root на local ext4;
его `disk_root` точно равен execution_root, а capacity.disk_bytes не превышает
capacity.disk_bytes существующего primary pool. Координатор открывает этот
реестр только через `Reservations.open_existing`; pool не мигрируется.
Для текущего M40 primary disk pool32GiB используется отдельный bounded
root ledger4GiB; для cases minimum maximum_root_new_bytes остаётся4GiB.
В admission-only минимум maximum_root_new_bytes составляет128MiB,
прежний admission с4GiB также допустим. Fixture8GiB больше не
используется. Slots=0 не объявляется: штатный
schema4 принимает ровно `{disk_bytes: ...}`.

Для дополнительного M40 admission parent dispatcher непрерывно удерживает
собственный32MiB root claim от первой записи bootstrap/controller binding
до подтверждённого закрытия child и завершения своих записей. Science claim
128MiB берётся в том же existing root ledger4GiB: суммарно160MiB, без
изменения capacity. Namespaces parent и37 science scopes не пересекаются;
controller binding находится вне37 свежих science directories. Формула
root_volume_demand, freshness и physical-capacity guards не менялись.
В M40 auxiliary RAM policy отдельно оплачены parent1GiB + controller1GiB +
native8GiB =10GiB. Этот административный writer не подменяет kernel binding
controller и не передаёт ему фиктивное владение.

До первого mkdir и записи приватного metadata резервируются37 заранее
определённых directory scopes: основной metadata плюс controls/inputs/output
двух edit-фаз для всех шести уникальных case names. Подмножество партии
по-прежнему по умолчанию содержит один case; дополнительные имена не
запускают опыт и не увеличивают суммарную bytes capacity. Production export
пишет только в эти объявленные scopes. Lease heartbeat действует на всём
пути, включая полные аудиты, export, calibration, Test и архивную публикацию.
Освобождение stage primary128MiB/export256MiB не освобождает root bytes.

Root preflight проверяет quantity demand<=обеих реальных disk capacities,
атомарное получение whole-root lease и OS free не ниже root floor плюс
полная capacity root ledger, фактически held primary disk claims и256MiB
предельных transient outputs одной своей export-фазы. Если архив находится
на том же actual st_dev, добавляется весь maximum_archive_new_bytes.
Полный32GiB primary ceiling не прибавляется к свободному месту как будто
он уже зарезервирован. Для M40 floor16GiB, root ledger4GiB, held128MiB,
transient256MiB и archive max8GiB получается28,375GiB; наблюдавшиеся
31 506 636 800 свободных байт больше этой величины. Это пример preflight,
при запуске считываются новые фактические значения.
Отказ root quantity происходит до metadata/Train; чужие leases не меняются.

**Один whole-output volume lease** резервирует maximum_total_data_bytes
на всю новую партию; это значение должно помещаться в фактическую capacity.
Stage4ГиБ/total24ГиБ при capacity4ГиБ отвергается до расчёта.
Вложенных конфликтующих volume write leases нет. Лимиты этапа и всей
партии проверяются одновременно; предыдущие уникальные выходы не исчезают
из quantity учёта после очередного native этапа.

Volume SQLite/WAL должны быть в execution_root на фактическом local ext4,
с каноническим путём и тем же st_dev, что у base. Реестр schema4 отдельно
подтверждает настоящий disk_root Data2. SQLite на CIFS не принимается.
Пределы областей разделены в новом неизменяемом request:
`/media/user/Data/TimeLearnerRefactor` использует явно объявленный
`minimum_root_free_bytes>=16GiB`, остальные разрешённые execution roots
сохраняют32GiB. Это сохраняет32GiB для jump/root профиля .12 и16GiB для
фактического M40 Data ext4. Data2 использует
`minimum_data_free_bytes>=16GiB`, архив — `archive_min_free_bytes>=16GiB`.
Это явный профиль новой попытки; действующие задания не меняются.
До первого native проверяются root quantity/совместный physical budget,
Data2 floor+maximum_total_data_bytes и NAS floor+maximum_archive_new_bytes.
Во время расчёта monitor сохраняет NAS floor и остаток всего объявленного
publication budget. Порог проверяется снова до каждого реального копирования.
Временный incoming файл и уже опубликованные уникальные bytes учитываются
раздельно; повторные content hashes используют проверенный canonical object.

NAS проверка является early capacity admission, а не совместным quantity
lease: `archive_shared_quantity_reserved=false`,
`archive_multiwriter_ledger_implemented=false`. Конкурентные чужие записи
могут привести к operational остановке собственного задания; этот предел
контролируется monitor. Generic NAS multiwriter ledger не добавлялся.
Data2 по-прежнему покрыт настоящим schema4 whole-output lease.
Штатный `external_archive.store` копирует точные bytes, поэтому
`archive_compression_applied=false`; оценка бюджета не обещает сжатия.
Для малой партии Gen/N1/M4/2k request может объявить Data2/archive max8GiB
при archive floor16GiB. Этот пример не назначает8GiB универсально клеткам
с большим Ns либо C. Достижение bytes cap — execution/data_budget_error,
не SearchInfeasible и не подтверждение точной сходимости.

После закрытия всех собственных science groups каждый новый первичный
файл публикуется через настоящие `external_archive.store/resolve` в
канонический M40 archive с проверенным marker и побайтным readback.
Создаётся неизменяемый placement catalogue с source records и archive refs;
сам каталог тоже сохраняется и проверяется в архиве. Только затем пишется
storage-handoff и освобождается whole-output lease. Оригиналы остаются
неизменными. Reuse только читает их и проверенные canonical refs, проверяет
полноту исходной primary inventory и released-состояние старого lease;
владение ими заново не меняет.

Root lease остаётся held и после Data2 handoff: поздние storage-catalogue,
storage-handoff и terminal ещё должны получить архивного владельца.
`_publish_root_handoff` публикует и проверяет полный окончательный root
inventory вместе с этими файлами. Последний root placement catalogue
создаётся на NAS staging, сохраняется через штатный store/resolve и сверяется
с неизменившимися исходными root bytes. В root после этого файлы не пишутся.
Точная canonical archive reference закрепляется строгим JSON в durable
`Reservations.release(...,note=...)`, длина note<=1024. Этот released row,
его token и проверенный catalogue являются полномочием Root handoff;
один terminal сам по себе этого не доказывает. На NAS учитываются и staging
catalogue, и его canonical object; один archive wall budget покрывает обе
публикации. Это устраняет цикл, при котором terminal пришлось бы дописывать
уже после освобождения его root claim.

При reuse `Reservations.read_snapshot` читает прежние ledgers без writer API.
Проверяются released token, quantity, все37 scopes, note/archive reference,
producer request и точный полный root inventory с побайтными canonical refs.
Недостающий late terminal, лишний файл или изменённые bytes дают отказ.
Старое владение и исходные файлы не переоформляются текущей попыткой.

Любой сбой до root release сохраняет quantity ownership, включая
bootstrap-failure/failure metadata. TTL не освобождает его автоматически.
При неопределённом подтверждении release COMMIT новый private failure.json
не пишется: оператор читает durable ledger, не предполагает результат.
Recovery требует закрытия owner и всех его native/edit groups, фактического
архивирования полного текущего root inventory и проверки каталога. Только
затем штатный `recover_closed_worker` может записать тот же проверяемый
handoff note. Recovery является операцией владения ресурсом; Train и
численные наблюдения для неё не повторяются.

Glog aliases сохраняются явной политикой retain-regular-glog-aliases-v1,
без обещания восстановить происхождение исторической ссылки.
Архивация полного runtime/source closure и независимое восстановление
всего научного комплекта остаются отдельными приёмками; каталог передачи
владения первичными байтами не объявляет их выполненными. После сбоя
публикации unique outputs остаются под whole-volume lease и требуют
явной последующей публикации/штатного recovery, без нового Train.

Combined primary lease Train удерживается **через полный аудит, загрузку
package и проекцию DATA**, хотя native уже закрыт. Heavy controller не
остаётся без quantity reserve между этими шагами. После удаления больших
деревьев проверяется RSS≤1ГиБ; только затем lease освобождается и вызывается
production exporter с его существующими9ГиБ=caller≤1+native8.
Его текущий API поддерживает legacy existing_pool_v2, поэтому schema1
не обещает managed-family pool3 и не переделывает действующие реестры.
Если RSS не уменьшается, требуется отдельный bounded audit worker;
ресурсный контроль не смягчается и Train не повторяется. Текущая попытка
останавливает научные этапы и сохраняет controller quantity lease до выхода
owner и явного primary recovery; tokens и причина записываются в terminal.
Heavy controller не публикует данные без оплаченной памяти.

## Request и серверная приёмка

Закрытый schema1 request: kind timelearner_stock_gen_psi_coordinator;
job_id новой партии; стабильный matrix_id; operation; actor_commit,
python_source,execution_root,sdk_source; runtime file_record/fingerprint;
два source_jobs file records; явный profile_family_intervention; patterns
file_record; полный case_order; optional case_subset; shared_admission
record/null; prior_batches records; resource/volume/root_volume registry и policy;
Data2 root/marker; canonical archive root/marker; фактический
controller_directory; gate_directory и четыре gate file records; limits.
Точное множество полей и допустимые значения задаёт validate_request.
Произвольного worker, shell, alternate backend или physics overlay нет.

Набор паттернов — JSON-список ровно восьми строк sample_id,label,
pattern_hash,pattern_isi: один точный target, семь уникальных foils.
Физический Test длится2с на паттерн с reset_per_trial,4005 capacity,
4001 полным отсчётом; каждый result должен быть valid/complete/uncensored.
Native gate форматов3/5/6 заново проверяется по точному JUnit и source/build
flags. Ноль, skips и unfinished не дают допуска.

В `tests/test_stock_gen_psi_coordinator.py` находятся38 declaration/controlflow
tests, включая шесть проверок root ownership. Их фактическая серверная
приёмка и первоначальный отказ описаны ниже. Для исполнения моделей
остаются настоящий frozen-runtime native gate, отдельный admission-only
attempt, затем case-only партии с реальными audits/roundtrip/confirmation/Test
и проверенной публикацией.
Это подготовка следующего блока общей матрицы, не закрытие этапов0–12.

## Реальная серверная проверка29.11.2026

В корне `aab35e8930798ed394d6a17b22eaf94dca0d9ec4` реализованы
постоянный root claim и его передача архиву. Первый серверный набор
из121 checks завершился с120 успешными случаями и одной ошибкой:
`RootDiskOwnership.test_run_exception_after_unknown_release_commit_does_not_create_root_failure_file`.
Тестовая заготовка не создавала административный `owner.json`, поэтому
production `file_record` останавливался до моделируемой потери COMMIT ack.
Исходная неудачная попытка `StockPsi-and-frequency-declarations-fr1713`
и её traceback сохранены. Эта ошибка не является результатом обучения.

Коммит `fb0a9ad4ba1a2ce27bb99cce150dcd4740409c52` добавляет ровно
один административный файл в данный тест. Код координатора и модели
не менялся. Затем на M40 выполнены все38 затронутых coordinator tests:
0 ошибок,0 отказов,0 пропусков; source-before/source-after совпали.
Выходы `/media/user/Data/TimeLearnerRefactor/readbacks/StockPsi-coordinator-ownership-fr1718`,
control Git `5d183dc962803c254c0e3d7bf44aa8437795f228`.
Другие83 metadata/failure checks ранее прошли в корне9aed20fe9;
это отдельные наборы, не единый новый green121.

В отдельной Linux SDK прошли45 pure policy checks с реальными JUnit
и capture загруженных файлов. Они не исполняют Environment/model и
не заменяют оставшиеся72 declaration/codec и34 native checks этой SDK.
Настоящие6 preflight,48 динамических контролей, холодные Train и frozen
Test данного блока всё ещё не выполнены. Root ledger на M40 ещё не создан;
его конфигурация должна проходить описанную выше проверку перед запуском.

Шесть последних тестов проверяют именно root capacity/scopes и lifecycle:
настоящие SQLite quantity rows и canonical byte archives без модели,
отказ архива и изменение private bytes до release, сохранение late terminal,
неопределённый COMMIT и запрет дополнительной записи после него. Они не
являются научным admission шести условий.

После этой серверной приёмки добавлены ещё пять declaration/quantity tests:
admission1ГиБ против cases16ГиБ, совместимость прежнего16ГиБ admission,
строгие имена/расположение и разные роли registries, настоящая SQLite
reservation9ГиБ с отказом capacity8ГиБ, административная независимость
shared matrix identity от controller/pool. Эти новые тесты локально не
выполнялись; их серверная проверка pending. Они не запускают native/model.

Следующее узкое изменение добавляет ещё два теста, всего45 объявлений:
admission root128MiB с сохранением cases4GiB и отказом ниже минимума;
настоящий schema4 SQLite ledger4GiB одновременно учитывает parent32MiB
и science128MiB, отвергает пересечение namespaces и сохраняет parent claim
после освобождения science. Эти два теста локально не выполнялись,
серверная проверка45 pending; модели и новые ledgers для science не запускались.

Однократная серверная подготовка root ledger использует существующий API
(в текущей задаче этот код не выполнялся):

```python
from pathlib import Path
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
base = Path(actual_execution_root)
pool = Reservations.open_existing(Path(actual_resource_registry))  # exact request path
root_capacity_bytes = 4 * 1024**3  # bounded private outputs, not primary32GiB
assert root_capacity_bytes <= pool.capacity['disk_bytes']
path = base / 'root-volume-reservations.sqlite3'
if path.exists():
    root = Reservations.open_existing(path)
else:
    root = Reservations(path, capacity={'disk_bytes': root_capacity_bytes},
                        disk_root=base)
```

Запускатель Python использует `-B` до импорта SDK. Фактические schema4,
disk_root, ext4/device и capacity повторно проверяет сам координатор до
приобретения lease. Это существующий volume API; новый backend, слоты и
изменение physics не добавлялись.

## Выбор существующего реестра для переноса DATA

Linux-операция `prepared_physical_export.run` принимает административный
аргумент `resource_registry`; при его отсутствии используется прежний
`base/resource-reservations.sqlite3`. Координатор передаёт точный путь из
своего request как для преобразования исходной DATA, так и для изменения
порога. Выбор не добавляется в model job или plan schema1/2 и не меняет
научную идентичность модели.

Допустим только существующий SQLite-реестр schema2 без managed-unit или
disk-only политики: обычный файл без ссылок, непосредственно в execution
root, с именем `resource-reservations.sqlite3` либо
`resource-reservations-<suffix>.sqlite3`. Все три capacity положительны.
Проверка пути и политики предшествует созданию output и вызову native CLI;
неподходящий или отсутствующий реестр приводит к отказу без перехода на
другой pool. Рабочая операция по-прежнему получает настоящий lease на
один слот,9ГиБ памяти и объявленный предел выходов. Файл
`resource-reservation.json` сохраняет выбранный путь, capacity и фактический
lease; terminal содержит ссылку на этот файл как сведения об исполнении.

CLI-флаг `--resource-registry` разрешён только при исполнении на Linux.
С режимами подготовки и Windows он несовместим. Новые metadata tests в
`tests/test_prepared_physical_resource_registry.py` проверяют реальные
частные SQLite main/aux,9ГиБ reservation, отказы по пути, ссылкам и политике,
отсутствие fallback и передачу выбора через обе операции координатора.
Для этого изменения локально выполнена только проверка синтаксиса;
серверная проверка тестов и новое исполнение моделей ещё не проводились.
