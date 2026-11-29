# Повторное использование завершённых фаз подготовки Classic20k

Новый schema2 того же `timelearner_windows_closed_frequency_recognition`
доводит сохранённый научный результат до настоящего frozen Test. Train,
успешный полный аудит истории и готовая физическая проекция повторно
не выполняются. Старые файлы сохраняются неизменными; новый запуск имеет
собственные controls, preparation output, Python owner и process records.

Исходная попытка —
`D:/Projects/TimeLearnerWorker/controls/win8-classic20k-actual-recognition-fr1677`.
Её Python preparation завершился с `process_error`, returncode1 после
проверки75 первичных наблюдений и создания DATA. Объектный reader не принял
настоящий массив `process/loaded-files.json`. Этот выход остаётся ошибкой
прежнего процесса. Новый array reader использует штатный строгий `load_json`;
значения, дубликаты ключей и file records проверяются существующим decoder.

Сохранённые границы, зарегистрированные в status fr1688:

| Объект | Размер, байт | SHA256 |
|---|---:|---|
| `train_stopped_state.json` | 429105033 | `75ce5896119377cc9a3954b97a1ed8b2152cdc36e045e73bdb021d1c1f8d4731` |
| `physical-model-DATA.json` | 892008 | `f18a079fb1faa236dd459c907bf49b1e2b2392c2cee756d3de9ec7db069e03c9` |

Model revision:
`3535751ce51411472b103de86554cf184fb22520bd6c596311e45d313775e1cf`.
Semantic digest исходного package начинается с `8bc3ac4a`, DATA — с
`a7d29ff4`. Они не равны хешам файлов в таблице и используются в других
ролях. Значения не зашиты в универсальный код: настоящий request обязан
закрепить фактические полные file records.

## Закрытый request schema2

Сохраняются все поля schema1; добавляется ровно `prior_preparation`.
Старый request должен иметь schema1. Между старым и новым request могут
различаться только schema_version, job_id и python_root. Case, шесть
source records, expected_job_sha256, native_queue, архив и объявленные
бюджеты должны совпадать точно. Новый Python root — отдельный проверенный
commit с исправлением; старый root af84890 остаётся неизменяемым.

`prior_preparation` содержит ровно следующие file records `{path,size,sha256}`
и один объект `source_root`:

| Ключ | Старый путь относительно controls старой попытки |
|---|---|
| `request` | `request.json` |
| `outer_owner` | `owner.json` |
| `preparation_owner` | `preparation-process/owned-process.json` |
| `process_request` | `preparation-process/request.json` |
| `process_result` | `preparation-process/result.json` |
| `preparation_runtime` | `preparation-runtime.json` |
| `outer_process_result` | `preparation-process-result.json` |
| `bootstrap` | `bootstrap.json` |
| `failure` | `exception.json` |

Остальные три records относятся к старому
`jobs/win8-classic20k-actual-recognition-fr1677-preparation`:
`full_primary_audit` → `full-primary-audit.json`,
`physical_projection` → `physical-projection.json`,
`physical_data` → `physical-model-DATA.json`.

`source_root` имеет строго `{directory,commit}`. Для исходной попытки это
`D:/Projects/TimeLearnerWorker/source-python-frequency-followup-fr1677` и
`af84890ac675e173b1b1f87e0ba60ab99c599a35`. Directory связывается с bootstrap
и working_directory настоящего helper request; commit — с прежним
python_root и helper build flags. Поля для поиска последнего результата,
произвольного script или непроверяемого готового DATA отсутствуют.

## Проверки до копирования

`_prior_context` проверяет SHA каждого prior record, точную старую декларацию,
исчезновение прежних supervisor и preparation main по PID/executable/creation
filetime, отсутствие прежнего именованного preparation job object.
Существующий пустой named job также не принимается как отсутствующий.
Старый Python SOURCE проверяется текущим `_source_snapshot` по его исходному
commit. Frozen native SDK и native runtime проверяются отдельно.

Старый helper request обязан содержать настоящие пять arguments:
`-B -m Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition
--primary-worker <old-request>`. Его working directory, cancel file,16GiB,
16 processes, прежний wall budget и job name связываются с сохранённым
owned-process. Helper runtime реконструируется из native runtime и ровно
тех Python replacements, которые делает штатный supervisor: Python
executable/compiler, app_ini старого request, прежние role/python_root flags.
Его собственный fingerprint проверяется отдельно от native fingerprint.

Оба сохранённых process result должны совпадать. Допускаются completed/code0
или честный process_error/nonzero_exit при validity=valid, child_resumed=true,
all_processes_closed=true и loaded_files_captured. Для Python helper требуется
`cooperative_capture=not_requested`. Ненулевой выход допускается только с
закреплённым старым `closed_frequency_full_preparation_failed`. Проверяется
и настоящий массив загруженных файлов helper, включая его executable.

`_reuse_preparation` связывает полный старый audit с текущими точными
execution/package/process-result/case-closure/owner records. Production
`_artifact_records(native,execution)` повторно вычисляет все SHA первичных
файлов и проверяет полный состав native directory. Повторного чтения
истории как модели или запуска `audit_execution` здесь нет. Единственная
истинная artifact inventory берётся из execution.json; в summary
`training_audit` массива artifacts нет.

Проекция связывается с тем же source package, semantic source boundary,
model revision и SHA DATA. Clock, topology, target и implementation должны
совпадать с исходным job. Небольшой DATA заново проходит production
`audit_physical_model_data(...,frozen=False)`. Это проверка документа и
физических полей; она не объявляется native import или новым Train audit.

## Новая подготовка и ожидание Test

DATA и полный audit копируются new-only с проверкой исходных и выходных
SHA/size. В projection меняется только `output` file_record свежего DATA;
семантические digests остаются прежними. `source-preparation-reuse.json`
сохраняет старый ненулевой исход, источники, closure checks и явные
`full_primary_audit_repeated=false`, `physical_projection_repeated=false`,
`native_import_verified=false`, certificate/calibration=false.

Настоящий portable primary archive содержит закрытый научный case,
frozen declarations, реальные loaded runtime files, новую preparation и
старые controls/preparation целиком. Поэтому старые exception,
bootstrap-failure, stderr, process records и исходные три результата
остаются в новом архиве. Новый valid preparation terminal пишется только
после реального pack/store и повторной проверки исходных artifacts.
Pipeline run manifest не создаётся.

`supervise` schema2 использует прежние source closure, memory/disk/cancel
guards. Перед любым native conversion/Test он продолжает ждать exact
исходный matrix owner13620 с его creation filetime и проверяет все закрытые
native groups. После этого длительного ожидания `_recheck_reused_preparation`
снова проверяет старые records, Python source, raw hashes, новый DATA,
перепривязанный projection и reuse proof. Изменение raw или DATA останавливает
переход до conversion; новый Train автоматически не назначается.

Дальнейшая цепочка — существующие native identity conversion, baseline8,
порог/настоящее confirmation при candidate и отдельный frozen Test8.
Отрицательная калибровка сохраняет исходный порог и отдельный Test.
BudgetExhausted остаётся диагностическим исходом; DATA не переносит
сертификат обучения или калибровки.

## Приёмка

В `tests/test_windows_closed_frequency_request.py` добавлены адресные
declaration и production-boundary failure tests: schema/record roles,
exact old/new bindings, helper process/runtime/nonzero scope, живой owner,
существующий named group, смешение file/semantic hashes, changed raw,
запрет fallback на тяжёлые фазы и отказ перед conversion после ожидания.
Metadata fixtures намеренно не являются физическими моделями; отдельная
проверка требует их отказа у настоящего DATA auditor.
Добавлено16 тестов; всего в этом файле41 тест. Независимый read-only
просмотр фактических API/producer bindings не выявил P1 для неизменённого
fr1677; это не заменяет исполнения адресных серверных тестов.

Локальные unit/native/integration tests и модели не запускались. Серверу
остаются адресные tests и source-preparation reuse новой уникальной попытки
на неизменяемом current Python source. Полный audit и проекцию fr1677,
равно как исходный Train, повторять для этой приёмки не следует.

## Серверная проверка и отдельный запуск продолжения

Корень `9aed20fe95869ef0c9b1fad1df729c001432f4e7` опубликован в отдельной
рабочей ветке. На M40 выполнены все83 объявленные metadata/failure tests:
41 из этого модуля,16 постановки stock Gen/PSI,11 отрицательного читателя
и15 проверки source snapshot. Ошибок, отказов и пропусков нет. Побайтовые
снимки исходников до и после совпали. Control Git:
`c27523e1c613b78239055455984ad4c9d93bad9c`;
выходы `readbacks/StockPsi-and-frequency-declarations-fr1696` в
`/media/user/Data/TimeLearnerRefactor`. Это не native import или проверка
качества распознавания.

На Windows.8 зарегистрирована новая попытка
`win8-classic20k-reuse-preparation-fr1698` с тем же корнем Python.
Seed control Git `a721f94325a5cbeadba745cb67d73c034f11e670`.
На09:50:13UTC supervisor15988/creation FILETIME134404193001528811
и preparation helper11780/FILETIME134404193612746403 подтверждены живыми
через kernel API. Helper принадлежит именованному Job
`Local\TimeLearner-4c97d92c-254b-471f-8966-9700c141dec4`.
Bootstrap проверил1048 исходных файлов, настоящий частотный job и marker
канонического архива. Исходный native Train уже закрыт; исходный matrix
controller ещё жив. Подготовка и архивация продолжаются; их успешное
завершение, native import и Test этим наблюдением не подтверждаются.

На09:52:45UTC новая preparation завершилась с `completed/valid`, exit0,
все её процессы закрыты;39 загруженных файлов зафиксированы. Wall time
helper составил130,469с. Реальный terminal подтверждает reuse, отсутствие
повторного полного аудита и повторной проекции. Supervisor15988 остаётся
живым и ожидает исходный matrix controller; нового native Test ещё нет.

Архив содержит446 членов,1529585276Б до сжатия. Канонические внешние
объекты относительно `/media/user/Data/Nmsdk-StructTrainExpArchive`:

| Объект | Размер, байт | SHA256 |
|---|---:|---|
| `objects/sha256/7b/7b9b663a02091db69b7297336b1db75a5f45cc4bcbd5a95430dc36b73e7957f5` (`primary.tar.xz`) | 59264388 | `7b9b663a02091db69b7297336b1db75a5f45cc4bcbd5a95430dc36b73e7957f5` |
| `objects/sha256/65/652ffbe03f089aa6ba79060dda5d3575c3dfd65b7a149d8ad0d43313e453d974` (`bundle.json`) | 79579 | `652ffbe03f089aa6ba79060dda5d3575c3dfd65b7a149d8ad0d43313e453d974` |

Публикация этих объектов штатным pack/store завершена. Независимое
восстановление нового архива, native import, калибровка и Test остаются
отдельными проверками. Исходный `budget_exhausted` не переименован в
успешное обучение.
