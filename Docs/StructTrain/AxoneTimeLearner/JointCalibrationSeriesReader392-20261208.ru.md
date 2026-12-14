# Независимое чтение полных серий Cal392

joint_calibration_series.py связывает независимую декларацию с полными
общими окнами schema3, используя принятый full-frame reader390.
Проверяются все получатели, все уникальные ссылки, ordinals и фазы
Characterization/Candidate/Confirmation, целые полные проходы, реальные
числа предъявлений и закрытых наблюдений, threshold history и canonical
hash каждого original observation из журнала.

Primary projection каждого получателя содержит только его собственную
цель и общий Cal-foil roster. Цель другого получателя исключается из
его primary projection. Все общие физические окна при этом сохраняются
и читаются целиком. Run/trial/sample/label/ISI/source ticks задаются
независимо от измеренного metadata; одна и та же пачка/часы обязательны.

Для Candidate/Confirmation по native spike histories независимо
пересчитывается прежний критерий: целевой ответ после LastStimulus с
заданными offsets, без ранних/поздних событий, а foil не должен давать
событий во всём наблюдённом окне. Отрицательные CandidateRejected и
ConfirmationFailed сохраняются и сверяются с фактическими записями.
Подмена Confirmed при отсутствии реальных спайков отвергается даже при
обновлённых hashes изменённого пакета.

Characterization proposal, включая NoMeasuredGap и BudgetExhausted,
этим модулем численно заново не вычисляется. Его поле
characterization_proposals_recomputed=false остаётся явным.
Семантическая проверка только reported state не является независимым
подтверждением выбранного threshold. Сами threshold edits/полное физическое
владение также требуют дополнительных evidence; модели и Test не запускаются.

## Действительная source qualification на.15

До запуска опубликованы Root9d88a8b755073d4c5e29e68472a35b2820a14f5d,
Bina724eff203a8d0888901fec86c37ef5e48a57201. Три новых Python AST и
фактически отформатированный wrapper проверены на.15. Прежний reader390
и его fixture импортированы; старые12 tests не повторялись.

AX392-Joint-Cal-Series-Reader-Qualification-n15-01 выполнил8 новых tests,
failures0/errors0/skipped0. Whole Job natural0/valid/allclosed/no force
48.226641с,FT134412282095243096/134412282576396543. Console host на
main signal ещё существовал, затем вышел естественно; весь Job закрыт.

Проверки охватывают1/2/16 получателей, неизменность входных документов,
все отрицательные recipient states, пропуск/лишнее/alias окна, изменение
interior soma при прежнем журнале, перестановку получателей, исключение
чужой цели из primary Cal, ложный Confirmed после удаления native events
и обновления hashes, неполный проход/порядок фаз/неподдержанный anchor.

Proof455B SHA
646f6df0730fa5a80606db6c590885d1727b5dbf8b504e81e5e0b14c7efecd7b.
Base SDK tracked source closure до/после совпала. Fixture — сериализованное
объявленное свидетельство для тестирования reader, не результат модели.
Ни compiler, ни Train/Cal/Test не вызывались; actual Native23 ещё не прочитан.

## Сохранение и остающиеся этапы

10 raw technical files9479B сохранены в Attempts/closed-series392-evidence-01,
manifest SHA0edba2612145d9a006ed497788ff647aad2d093d34a984a42492885f29117d49.
Транспортные размеры/SHA проверяются; raw JSON/log не нормализуются (* -text).

18:32:29UTC исходные authority319 PID10720/FT134411169634910052,
publisher37514376/FT134411986918572284,его worker12500/FT134411986942315849
живы с растущим CPU. Все10 Native g19 на.15 сохранили исходные FT.
Первый controller391 parent13228/FT134412270709702060 и
worker4088/FT134412270746526733 живы, ожидают P6 host/fence.
Новых моделей, повторного Native или изменения claims не было.

До полного independent reading Native23 нужны lifecycle/JUnit/capture,
seal/quantity, все реальные Cal frames и own-feedback traces, а также
отдельный численный пересчёт Characterization proposal. Полная scientific
P8, новый store, P6/P7 и финальная интеграция остаются обязательными.