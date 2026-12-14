Actual414 завершён9.12.2026UTC natural0/valid/allclosed/noforce108.2383128с,
FT134412560215195837→134412561296562653. Producerce2c0a87e57b757a6039340d86deaf2eacc8b909,
Bin31711ce76348eed821715c910e448af2902115e6.
Все7 новых targeted source tests прошли, старые suites не повторялись.
Proof852B SHAca53ef558f7ba4b7e6a582f0eeb1a9c398483da1bba802e0487381d59a684f21;
reading55370B SHAeaca451a36bfe2c7f4a8604d31a30b68bb0970bd257976ccfd94914f10720f65.
Owner1225B SHA8814b572de1a341fa49ac548370e79802fcb886d3ae41ec2cd5b42b630c45b01.

122 исходных artifact members сопоставлены без изменения имён; unassigned0.
Lifecycle/capture/Job/JUnit binding теперь complete; исходный process_error1
согласован с одним failed case. Архив154файла/103014695B прочитан дважды,
SDK686/allocations неизменны. Engineering_gate_accepted=false и models=null
сохранены. Это завершённое чтение с отрицательными/неполными outcomes,
а не принятая научнаяP8.

Физическое чтение complete у15/23 cases;8 остаются неподтверждёнными:
6Cal случаев отклонены по full_soma_roster,2 active-feedback по
physical_edit_resulting_revision. Silent receiver control физически прочитан:
оба receiver имеют6 valid windows,0origin/feedback/изменений, controls=true.
Восемь ошибок reader не выдаются за научные отрицательные результаты.

Исходный двухполучательный active case имеет6 invalid windows только уr2:
r1 completed_observations6/6,r2 0/6 при полных сырых записях. В первом r2
окне записаны burst_ambiguous:0 и peak_ambiguous:axon_Train2_first;
четыре волновых максимума канала0 при двух событиях источника.
Это записанная штатная оценка, независимый somatic assignment здесь ещё
не пересчитывался. Критерий целой пачки не ослабляется.

Static source review объясняет следующие адресные задачи:
native_design ошибочно задаёт4 soma_channels для физического receiver;
нужно связать число с настоящим NumSomaMembraneParts/compiled fixture.
CommitProposedDelays использует std::nextafter(tick/frequency,+infinity)
только при изменении floor(current*frequency), а reader строил tick/frequency.
Нужно точно воспроизвести binary64 историю всех edits, включая возврат
к начальному tick; приближённое принятие hash/одного ULP запрещено.
До адресной серверной проверки это гипотезы исправления reader, не приёмка.

Сохранены11 raw receipts69415B;manifest4494B
SHA13c7ec23992239a78b298abe0ab1bf68a7bd8852cd2ce93998a45c1bc1114ac8.
Original396/413/414 не меняются и не повторяются; следующий415 должен
проверять только новые source cases и новые reads того же физического архива.
Native/Train/compiler не требуются. Полные P7/P8/Store5/интеграция остаются.


# Адресное чтение настоящей раскладки Native23

Следующий после закрытого413 этап414 исправляет только два выявленных
несоответствия reader фактически сохранённым данным. Original396/413,
порог/модели/SDK/runtime/claim/allocations и все отрицательные статусы
сохраняются. Compiler/Native/Train/Cal/Test и старые source suites не запускаются.

AxoneNativeProbeCheck::Save в compiled Root9475c9f5 пишет
AxoneNativeProbe/<current_test_info.name>/<file>. Новый adapter допускает
только эту раскладку, ровно три безопасных компонента пути и имена физических
cases из уникального объявленного roster23. Он строит биекцию к прежним
JUnit suite names; callbacks читают исходные пути, архив не переписывается.
Неизвестный suite/test, projection artifacts, дубли и traversal запрещены.
Все прежние численные case readers и audit_cases неизменны.

Scope process reader принимает конечное численное wall28800.0, равное
объявленному28800. Memory/processes по-прежнему строго int; bool, строки,
NaN/Inf и изменённое wall запрещены. Лимиты и документы опыта не меняются.

Новый admitted protocol требует реальные закрытые owner/proof/reading413,
исходные Native396 owner/pointer/witness и физический compiled Save source
116039B SHA5d4c841fe7fbf8c4f53c2e2c0be4d14d481ea1142a341969ce0348149d8c5d52,
который сверяется с Git9475c9f5. Default archive reader сохраняет прежний
declared_suite режим; inherited layout выбирается новым entry явно.

Один bounded414 job сначала выполняет только7 новых targeted source tests,
затем при их7/7 читает тот же закрытый архив двумя полными inventories.
Предел1GiB/16process/14400с, отдельные native23-layout414-source/owner/job-01
и Reviews/native23-layout414-01. Он сохраняет предыдущий403 read и null
models, не заменяет отрицательный Native успешным и не объявляет fullP8.

До фактического серверного результата код не считается проверенным.
После чтения обязательна диагностика6 observation_valid=false исходного
двухполучательного активного контроля; повышение допуска через изменение
метки не допускается. Store5/полная P8/P7/интеграция остаются в плане.
