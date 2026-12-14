# Реальный SDK-дескриптор файла для bounded control pipeline

## Обнаруженный разрыв интерфейса

Первая source qualification300fbe76d1b прошла18/18 новых проверок
и оба runtime/preflight без моделей. Job2650015b-96a6-4545-b79e-3b824005fd08
естественно закрылся с0 за55.2533591с. Затем первый controller4160 в
Job bf773762-8186-4dfc-b28f-592b96a15aa0 естественно отказал с1 за2.5601848с
до создания ready/sequence output. Handoff не выполнялся. Его request
содержал entry {path,sha256,size}, а verify_controller_envelope ожидал
{path,sha256,bytes}. Та же ручная реконструкция ожидалась ещё не исполненным
require_outer_envelope pipeline298. Старые source-факты и отказ сохраняются;
они не являются научным отрицательным исходом или повтором Native.

Оба места теперь используют file_record(Path(__file__)) из того же
замороженного SDK, который использует OwnedWorker. Общий технический
record {bytes,sha256} для архивов/транспорта остаётся прежним: это другой
контракт. Изменять все bytes на size в документах/протоколах нельзя.
В compiled SDK, C++ модели, gate, рецепты и физические лимиты правок нет.

## Pipeline301

Источник a155e212f21d8d2f7847331b9efd0e6bab2da0f2 сохранил AST boundary,
validate_outer_envelope, preflight, execution_context и configuration;
в require_outer_envelope изменён только вызов штатного file_record,
а в execute — пути новой source qualification. Прежние11 fault checks
и12 boundary checks сохранены без повтора. Отдельный настоящий Python
worker получил request от действительного OwnedWorker24GiB/64/48000с.
Проверены его реальный named Job, PID/creation identity, actual parent_pid,
kernel limits и принятие штатного entry; старый bytes-дескриптор отвергнут.
Нейромодель не запускалась. Это проверка API/containment, не физический1+10:
metadata-fixture находится внутри ограниченного3GiB source-worker и
не выделяет заявленные24GiB памяти.

Source Job06e74428-e32e-4e8b-86fd-9a9228b6e9fa естественно закрылся с0 за30.1895725с;
его probe Job b3bdcd4d-2af7-4f91-8360-334a21327b20 — с0 за0.3322381с.
Proof4258B,SHA2560bf225dc4078b8518ca5dd7f1aa6bfa2614a42ec1e4d842d24c4e21c66f9a271.
Все пять SDK сохранены; preflight23 runtime файлов, baseline и отдельной
64GiB capacity повторно принят без выполнения моделей.

Launch1291B,SHA2568b6e78ab5c228b7349081b3d5ae0abf0f310a1066636c0410e3b478535a5af7f
опубликован в Bin f94c893bdeed94ad000f4343c2ccc73d7d256f8b по пути
Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-group-control-2d04abb4-v3/pipeline301.json.
Publisher fef5ad34cc02687604398c7616f5cab2b38250e3 проверил raw Git bytes,
повторный preflight и отказ текущей незакрытой boundary. Job
8c65fcad-797f-41fb-aceb-81b3a24a5c28 закрылся естественно с0 за29.8567728с.
Proof1803B,SHA25621aaf2e8888c56de22e2e7d719c6460fab9dc694b9b199616f065241aa63b703.
Pipeline298 не исполнялся; для будущего запуска применяется только301.

## Sequence302

Источник391266bad4e359afe81bcfe35638f56df088574a перенёс controller в
свежие namespace02, применил SDK file_record и новый pipeline binding.
Сохранены18/18 без повторного исполнения: тестовый файл идентичен,
AST проверенных guard-функций, save и controller сохранён; единственная
правка verify_controller_envelope — SDK record и новый output path.
Физические run_stage/seal/admission AST совпадают с288. Полная готовность
216/13, preflight301, реальные живые query handles16464/195 и все пять SDK
сверены заново. Job acd81b1a-af45-44d9-af22-10fe338fbfed естественно
закрылся с0 за40.4143986с. Proof5247B,SHA256
815f67201476efd6b583d50d240180fa0bfcf62d40e7c4dabcb963cab29185bd.

Bin e3fffd3f3f25df3fa9905a8de16fc684dc3e96b0 содержит
Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-sequence-v3/launch.json.
Новый controller9092,creation_filetime134410882776475426, создал ready после
действительного kernel Job check32GiB/64,flags8712. Job
Local\AxoneWorker-d6f31707-b10a-4914-81af-f6b5495196fa, внешняя оболочка
345000с при Task PT96H. Исходный Native195 сохранён; отдельный фактический
handoff описан ниже. Последовательность остаётся
175/195 closure → исходный216 → адресный13 → контроль1+10/99 и reader
→ возврат исходного poller. Научные P6/P7/P8 и80 M=4 не сокращаются.

## Фактический handoff и сохранённые квитанции

Task AX300-Idle-Handoff-n15-02 завершился положительно. Его отдельный
Job13b96a1e-ea1b-49dd-b080-847263543671 естественно закрылся с0 за10.6930735с,
без остатков или принудительного удаления потомков. Proof7732B,SHA256
1ec636125b2ffb6377aabb78293e3f486f93e0a5f68d4d5156da78a55b6f7717.
Побайтово прежний windows_metadata_fence удерживал handle16464 с
creation_filetime134410758881705391, подтвердил отсутствие worker children
и повторил idle/ready/195 проверки в suspended callback. Только этот
metadata-процесс завершён кодом9002; на том же handle подтверждён
exit_filetime134410883222667990. Его conhost9004 закрылся естественно.

Старый result716B,SHA256648f485508d8da244d4ce74ec1d703534ee2d2d0df87ff8e8d58ceefd9b89eb4
не переписывается и сохраняет старое finished=false: доказательство
закрытия — kernel handle/exit times и handoff proof. Все reserved inputs
и исходная g06 claim сохранены. Native19510588 проверен query handles
до/во время/после и не остановлен. Нативные216/13 не начаты.

Новый9092 после положительного закрытого handoff-owner получил исходный
node mutex, сверил все reserved inputs и перешёл в
waiting_for_original175_and195_closure с stages={}. Это действующий
координатор, не завершённый научный опыт. Данные и конфиги текущих P6
не менялись; прироста независимо прочитанных условий этим этапом нет.

В Attempts/control-sequence-api-301-302 сохранены65 технических файлов72853B
и manifest24376B,SHA2566a449bd1f6c5bc2cfd5e2ce4dd50da7f5cc321c5832e2ee07e3b757e4f19ad78.
Они включают обе source qualifications, первый отрицательный controller,
реальный301 probe/publication, положительный handoff, request/kernel limits
живого controller и отдельное наблюдение его/195 query handles. Все source,
probe, publication и handoff Jobs закрыты; controller Job ещё действует.
Нейромодель1+10,80 M=4, полная научная P8 и итоговая интеграция остаются
открытыми. Тяжёлые данные и runtime в этот технический комплект не входят.
