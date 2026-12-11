# Технический допуск повторной пары R2: 679

Срез 12.12.2026. Подготовка допуска завершена; научное исполнение этой пары ещё не подтверждено.

## Исходная задача

Повторяются два исходных условия P8: M4, 25 мс, 20 кГц, два получателя, matrix_0/matrix_1, uniform/managed. Они различаются расписанием complete_sessions / safe_step_round_robin. Пять длительностей всего исследования и остальные условия P8 этим допуском не заменяются.

Старые исполнения 652 остановились до обучения. У seq точный код arbor_sequence_controller_attachment_failed, у roundrobin — arbor_interleaved_attachment_failed. В обоих study пустой training_report; записаны только case и initial-fingerprints. Старые использованные claims сохраняются.

Исправление допускается на основании фактических подтверждений 665 (подключение обоих расписаний), 667 (31 аудит холодной структуры и сохранение fingerprints), 675 (побитовое совпадение одного контрольного окна) и 676 (проверка среды длительных запусков). Их область доказательства не расширяется до успешности нового обучения.

## Что выполнено

679 проверил все 367 исходных и сохранённых файлов 652, включая два точных соответствия корней: Cohorts/... → Reviews/.../primary и C:/Projects/...652 → Reviews/.../aggregate. Размеры и SHA-256 исходника/копии совпали.

Созданы новые конфиги с неизменными training_binding, calibration_declaration, source_evaluation_record, factors, topology и schedule. Сохранены точные исходные конфиги 647 и ссылки на прежние результаты/claims. Новый физический ключ зависит от исходного условия и действительных байтов EXE/INI/DLL/backend; имя новой попытки в него не входит.

Десять проверок отвергли изменение научных параметров, декларации Cal, ключа, доступности Test и уже использованный claim. Новые claims пока не потреблены. Атомарно выделены два новых билета по 8 ГиБ в прежнем пуле 96 ГиБ; ёмкость пула не увеличивалась.

Parent679: PID1460, FT134415034541529275→134415034634438884, natural0/valid/allclosed/noforce, 9.325 с. Producer Root9686f01e3b8daa7c09fe7dbd816480418168d9d7 / Bin5b78903158859aaae73edb57426929c0ffa2d067.

## Точные конфиги для повтора

Каталог Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1:

| Условие | Суффикс файла | Размер | SHA-256 |
|---|---|---:|---|
| seq | p8s_span25_r02_cyclic_o0_uniform_managed_seq-679.json | 81061 | b42f97f0679687be1ae568ba847579435b497922ce851b082f1a83707c4b4922 |
| roundrobin | p8s_span25_r02_cyclic_o0_uniform_managed_roundrobin-679.json | 81138 | 7c864a387a8da30415aec46a1d622bb9963eb6c42047b5dd5bc447711abb03d9 |

Новые физические ключи:

- seq: 1cacfdae0a991079c7102abc3224415a5a18ea8dca986016c0e9f525eae982e7;
- roundrobin: c9636b976ad8ead622876e077849faa19fe1e12cccc1dcc9297c949c35ca0794.

Попытки p8-traincal679-n15-span25-r02-managed-{seq,roundrobin}-01. Native6GiB/16/187200с; owner8GiB/32/198000с; primary6GiB на условие. Runtime d13bad1c6c23c97f424d3ca6ee37cd4b5e53b0e3f6d0b28a8ea202be5142077e, отдельный реальный compiled-fixture SDK686 и чистый execution SDKFD. Потенциалы остаются в условных единицах модели.

Raw подтверждения: Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pair679 в Root/Bin. Проверено равенство Git blobs и исходных байтов без фильтров. Тяжёлые данные в Git не добавлялись.

## Диспетчер и текущий предел готовности

Подготовлены p8_rewired_r2_dispatch.py, отдельный p8_rewired_longwall_output_guard.py и источник квалификации680. Старый guard/runtime работающих задач не менялся. Пакет680 содержит все13 зависимостей, включая peer_closed_transport, необходимый MemoryGuard. Серверный этап Stage/ValidateOnly прошёл. В квалификации разрешены только чтение допуска и проверка полных ограничителей; Native и новые билеты запрещены.

При Register AX680-QualifyFixedR2 SSH-соединение с .15 завершилось тайм-аутом подключения. Последующие проверки .15 и прямой .8 также не установили соединение. Регистрация/исполнение680 не подтверждены. После восстановления связи сначала проверить Get-ScheduledTask/Get-ScheduledTaskInfo и C:/Projects/nmsdk-axone-control/p8-peer680-aqua3060-01; не регистрировать задачу повторно до проверки фактического состояния. Недоступность наблюдения не означает остановку старых расчётов и не разрешает их перезапуск.

После фактического успеха680 нужны отдельный production-протокол с точными квитанциями квалификации и теми же критическими исходниками, запуск только двух новых физических claims, полное архивирование/независимое чтение и отдельная Test-оценка. Полная P8, P7, неполные результаты P6 и итоговая интеграция остаются открытыми.

Подготовительные отказы677/678 сохранены. Оба закрылись до выделения ресурсов и Native; их нельзя считать отрицательными научными результатами.
Связь восстановлена: фактическая Windows-задача AX680-QualifyFixedR2 отсутствовала, затем зарегистрирована ровно один раз.680 PASSED natural0/valid/allclosed/noforce23.025s; owner11584 FT134415041434102207→134415041664197509. Прочитаны2actualconfigs,7resource boundary controls, полный combined memory/file guard,187200sNative/86400legacyconstructorprojection,11critical source hashes. Raw Attempts/p8-dispatch680.
681 actual scientific technical repeats RUNNING: Root34355c89e021243dce78ee024df216490a80b156/Binfabd3daaa...,13source/AST/finiteGit/ValidateOnly; aggregate4800/FT134415045621193636/Job3730be96-539f-48dd-9dc5-ca265af4dba2. Seq owner6176/FT134415045853141616/Job816628d8-7757-4608-ba37-2232d2d188c5, Native11552/FT134415046279083885/Job4e6ed15a-6afd-4b68-be7e-ad01118d032b. RR owner16764/FT134415045853872643/Job425656c9-20f1-49c9-8add-e01befe98259, Native18352/FT134415046279648441/Job140e670e-b464-4865-9b1d-99c567d05a6c. Both d13bad1c... runtime; twoNEW679claims consumed once. Actual sameFT live observations23:22:43UTC: NativeCPU334.953/334.906s, train0 files created; no closed learning results yet. Native6GiB16/187200s,child8GiB32/198000s,aggregate12GiB64/199800s. Primary .15E Cohorts/p8-rewired-R2-pair679-aqua3060-01. Old652claims unchanged; no automatic replay/reset.
Startup snapshot-01 was metadata-only partial because late capture-ready/ack were not yet present. Retained untouched. Complete snapshot-02 records actual presence=false rather than requiring future files;33compact files retained and transported hash-verified into Attempts/p8-rewired681-startup Root/Bin. It proves source/config/declared limits/identities and live observation, NOT eventual loaded-file provenance or whole science. Cooperative capture remains mandatory on actual Native closure. Old14Native on15/8 observed with originalFT/CPU growth;14 unchanged plus2new. Next bind actual681 cases, arrange closed archive/quantity/full independent managed sequential/interleaved reader646, then separate Test/cold evaluation. FullP8/P7/goal remain open.


682 actual execution binding PASSED natural0/valid/allclosed/noforce18.584s; owner17168 FT134415056152003460→134415056337536320. Exact5actor PID/FT/Job/kernel-limit observations,13executed source files,2published configurations/private inputs/claims checked without model execution or new reservations. Bindings43677B SHAadd55b25797547dceb6589d3dc5684a3f1ffcc5f1eef9026056a63564be244de published raw in Bin/Configs/P8/rewired-R2-execution-bindings-v1/actual681.json and Attempts/p8-binding682. Loaded-runtime provenance deliberately NOT attested by startup metadata.
683 closed-case publisher started: PID13224/FT134415062709345940/Job77270429-b843-4641-987e-8cd41fd387b5. Eight-source packet/AST/ValidateOnly;12actual-metadata mutation controls rejected, files unchanged. At23:46:25UTC exactPID/FT live/CPU0.484375, waiting specific original case owners.2GiB16/205200s, wait199800s. Will independently copy/verify each whole closed681 case into NativeChecks, retain runtime/source/cohort context, verify actual late runtime capture, seal and account its SAME679ticket. Closed negative outcomes retained, not replayed; no new Native/claims/reservations. New p8_rewired_case_archive dispatch exists only in isolated publisher source; old live SDK/readers unchanged. Startup Attempts/p8-publisher683-startup. Full archive contract/quantity/scientific acceptance still await real case closure. Next full managed sequential/interleaved reader using frozen646 context, then independent Test/cold evaluation; fullP8/P7/goal remain open.


684 full reader RUNNING: Root45740c2d587584f46e323e6f2ec93f35707bba98; actual18388/FT134415066937856087/Job03eb02bd-f566-49b6-9200-317da08150c9. At2026-12-11T23:57:29Z same identity live, CPU0.609375s, no verification/closed owner. Preflight complete: exact qualified646 inventory and25 frozen modules, full sequential/interleaved reader context loaded. Waits actual683 per-case sealed publications; no Native/TrainCalTest/newclaims/newreservations. Limits4GiB16/219600s; wait205200s. Startup evidence Attempts/p8-reader684-startup in Root/Bin and .15E Reviews/p8-rewired-R2-reader684-startup-01. Actual full archive reading/scientific acceptance/Test/cold-import remain pending; fullP8/P7/goal remain open.
