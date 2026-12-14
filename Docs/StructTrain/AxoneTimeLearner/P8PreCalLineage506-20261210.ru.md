# Отказ pre-Cal export505 и исправление lineage

Подготовка505 прошла в отдельном bounded Job8304:
FT134413826766926642–134413826826672808,
natural0/valid/allclosed/noforce6.004206599900499с. Проверены SchedulerReady/exit1,
SQL allocations0 и отсутствие Native для обоих503/504; полный контекст499
загружен. Физический Cal key621a326a3a03d365bb46f133bfe3d2a513d12fc8d81b0134066d5b2e252888f8
получил первый claim и8ГиБ reservation.

Первый Native50513964/FT134413826965798113–134413826986486200,
JobLocal\\TimeLearner-572fe877-b4b0-4448-b83f-a818e8bddf35,
естественно закрылся returncode1/process_error/valid/allclosed/noforce,
7.01543050003238с. Case-worker16772,
FT134413826827040087–134413827070275829,
JobLocal\\AxoneWorker-0806e531-4bc5-43ed-8bcc-5704e8507f08,
natural0/valid/allclosed/noforce24.35560859995894с. Original505 complete=false,
все primary data sealed, quantity settled, reservation0.

Причина — служебное поле role в lineage нового pre-Cal ExportAxoneArborArchive.
AxoneArchiveLineage.h разрешает ограниченный набор ключей; role в него не входит.
Archive.cpp проверяет lineage до создания snapshot. В выбранном entry Restore
идёт до case.json и Calibrate; отказ оставил пустой study inventory, case.json
не записан и Cal store не создан. Это отдельная техническая ошибка нового
кода восстановления, не отрицательный исход Cal или распознавания.
Проверенный Train499 Exact14 и original495negative не меняются.

Source506 убирает неподдерживаемый lineage field; роль остаётся в собственном
reconstruction report. Параметры, обучение, рецепты и пороги не меняются.
Кроме того, фактические full tree/source/receiver images сохраняются в
restored-physics.json перед archive export. Последующая ошибка metadata
не должна уничтожать структурированное свидетельство восстановленной физики.
Эти C++ изменения ещё не скомпилированы; старый успешный OBJ501 не повторяется
ради metadata. Для изменённого TU потребуется новый codegen с95 retained OBJ.

Отдельный readonly reader506 должен проверить actual closed505 actors,
sealed inventory, JUnit выбранного entry, точный compiled source501,
пустой study/отсутствие Cal store и source barrier Restore→case.json→Calibrate.
Он сохраняет proof нулевых Cal calculations без новых моделей/claims.
Отсутствующего typed reconstruction witness он не выдумывает. Первая claim505
остаётся неизменной; новый runtime и отдельная явно связанная continuation
запись потребуются до исполнения ещё не начатого Cal. Автоповтор запрещён.

Reader506 принят после packet3/AST2/registrar0: worker16348,
FT134413833611163908–134413833639832226,
JobLocal\\AxoneWorker-dff21d67-4da3-4dec-ad05-c2bd3668a724,
natural0/valid/allclosed/noforce2.9033057000488043с. Proof641байт,
SHA384908b8bd8fa9b351eb9990b49852fb60974a377834640d67a13d565b2eaec9.
Независимый unstarted-Cal505-proof2517байт,
SHA3a1afae927b3db0ee2a3b12fa8e4d7f6175e3c5fdb9095fc014578b9104bd735,
подтверждает zeroCal по закрытому Native/whole seal и source barrier.
Original first claim не менялся. C++ source repair ещё не компилирован.
51raw88157байт обоих прежних loader refusals, подготовки/закрытого negative505
и принятого boundary506 сохраняются в Attempts/p8-503-506-audit. Их manifest
и attributes проверяются точными байтами в обоих Root/Bin. Сам actual admission505
сохраняется также в Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/
actual-Cal-only-inputs-v1/p8cal_span25_r01_same_o7_uniform_managed_seq-505.json.
Это снимок уже потреблённой первой claim и ticket, не новое право запуска.
P8 остаётся раньше P7. Full Cal/export/Test и общая цель ещё открыты.
