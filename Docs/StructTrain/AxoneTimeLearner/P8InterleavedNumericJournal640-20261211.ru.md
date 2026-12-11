# Interleaved managed: независимое численное чтение журнала /640

Добавлен p8_interleaved_managed_journal.read_managed_interleaved_journal.
Последовательный journal_reading и его требование пустого peer_transitions
не менялись. Новый reader каждый раз сначала заново проверяет полный
peer ledger639 по physical timeline, всем получателям и финальной tree SHA.
Получателя, исходный target и report выбирает из того же stream/coordinator.
Подстановка произвольного доверенного context или очистка peer журнала
не используется как разрешение на приёмку.

Для каждого собственного candidate_measurement восстанавливается его
resulting_revision сразу после своего private step из первичной tree identity.
Она может отличаться от ревизии следующего собственного capture: между ними
прошли чужие private steps. Проверяются точный результат собственного edit,
фактические delay bits/ticks, own epoch и полная проверенная цепочка foreign
adoptions на границе между двумя собственными наблюдениями. Все границы
проходятся ровно один раз; ни один peer adoption нельзя пропустить.
Без собственного candidate собственные delays/epoch должны сохраняться,
а смена глобальной model revision допускается лишь по проверенной цепочке.

Численные candidate residuals, raw potentials, arrival/plateau bounds,
reference/final amplitudes, timing допуски и четыре final residuals
пересчитываются из тех же физических observation, которые прочитаны из dense.
Final certificate привязан к своей замороженной final четвёрке, а terminal
current_model_revision включает все последующие чужие updates. Число
собственных edits сверяется с независимо восстановленным ledger639.
Порядок поиска заново не реализуется; проверяются его реальные измерения,
изменения и конечные остатки. Формат и численные правила sequential reader
не ослабляются. Прежние работающие contexts не обновляются.

private_receipt_content_read=false, joint_Cal_export_read=false,
scientific_TrainCal_accepted=false остаются явными. Вызов требует уже
прочитанные все физические окна, global schedule и verified final tree;
изолированная numeric функция не является полным архивным reader.

## Фактическая квалификация

Source Root e7de74317a0195e46b33d72584f0cad6a6a71288 /
Bin10e09bbf78be56a313dbc9709734157d0bed5aea,
14source files, packs85348/25060B, server AST/ValidateOnly0errors.
AX640-InterleavedJournalQualification зарегистрирован один раз на .15.
Точный frozen607 proof/owner и все19reader module bytes проверены до tests.
Все34test methods прошли:13schedule,13peer и8numeric journal.
Положительные numeric fixtures покрывают1/2/4/8/16получателей, в том числе
терминального получателя с историческим certificate и новой tree revision.
Отрицательные проверки отвергают подмену own resulting_revision на ревизию
следующего capture после чужого edit, неправильные raw/amplitude/timing
остатки, неверный delay proposal, подмену измеренного potential, certificate
остатков/Exact, стирание peer transitions и подмену primary trial.
Все fixtures синтетические: actual_M4_interleaved_Native_read=false.
Новых моделей, Train/Cal/Test, claims и reserves не было.

Job Local\AxoneWorker-0448e0cc-80ff-4355-9d68-0bfef6a33a48,
creation134414897738481554/exit134414897763042799,
2GiB/16/1800с, natural0/valid/allclosed/noforce за2.492с.
14compact raw receipts+inventory/attrs сохранены на .15E Reviews/
p8-journal640-qualification-01 и Root/Bin Attempts/p8-journal640.

Следующее: independently read actual serialized private mutation receipts,
связать Train physical/schedule/peer/numeric с полными fresh-joint/Cal/typed
exports, квалифицировать единый frozen reader и выполнить исходную R2seq/
roundrobin научную пару с последующими Test/cold imports. Локальное
interleaved обучение требует отдельного расширения. Текущие научные расчёты
не изменены. Полные P8/P7,10partial P6 и итоговая цель остаются открытыми.