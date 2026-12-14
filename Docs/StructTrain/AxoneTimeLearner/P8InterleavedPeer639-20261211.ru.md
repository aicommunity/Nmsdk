# Независимый managed peer-revision ledger /639

Добавлен p8_interleaved_peer_reading.audit_managed_peers. Входом служат
полностью прочитанный physical stream636, квалифицированный global schedule635,
настоящий report и final tree SHA из независимо проверенного joint image.
Нельзя подменять physical timeline списком ревизий, взятым только из report.

Для каждого получателя descriptor сохраняет его собственные source/paths/
receiver identity; подставляется фактический tree SHA и независимо вычисляется
полная model revision. По каждому private step сверяются собственный actor,
все capture revisions/epochs, физические смены tree между окнами и конецшага.
Разрешено не более одного managed delay edit за safe step; это не доказывает
все низкоуровневые записи, которые ещё проверяются по journal/receipts.
Каждый чужой получатель должен иметь ровно один peer adoption, включая
шаги без изменения дерева. Его before/after revision, собственный epoch,
requested/actual/completed counters и false restart/recapture/rewrite flags
должны точно совпадать с восстановленным состоянием. Финальные session
reports должны покрыть весь physical inventory и все переходы, без потерь.

Отдельно проверяются revision anchors исходных references и полного
четырёхоконного final certificate. Сертификат уже завершившего получателя
не обязан иметь новую финальную ревизию общего дерева после последующих
чужих edits: он должен сохранить ревизию собственного измеренного frozen
final pass. Подмена certificate на текущую tree revision отвергается.

Это только peer ledger. Возвращается scientific_TrainCal_accepted=false и
managed_residuals_and_receipts_read=false. Search residuals, действительные
transaction receipts, сам certificate numeric content и joint/Cal/export ещё
не прочитаны этим модулем. Частичные/InvalidObservation отчёты не превращаются
в Complete; полная научная приёмка требует отдельного отрицательного пути.
Функция пока не подключена в полный parent reader и не меняет живые contexts.

## Серверная квалификация

Source Root eefeba944 /Bin229de1a99; finite packs50200/24913B проверены.
На .15 p8-peer639-tests-01/run-01 все13test methods прошли, failures0/errors0.
Аналитические roster fixtures1/2/4/8/16 включают завершившего получателя,
который продолжает принимать чужие tree revisions при неизменном certificate.
Контроли отвергают неверные before/after revisions, own epoch/counters,
потерю noop adoption, rebase certificate/reference, restart, ложный tree-change,
подмену physical epoch, устаревшие final states и незакрытые/missing sessions.
Fixtures явно синтетические: нативные M4 R2 научные данные не фабрикуются.

Job Local\AxoneWorker-8297ed9f-a60d-4834-8c67-8b62c9e35a89,
creation134414893041180378/exit134414893043812878,
1GiB/16/600с: natural0/valid/allclosed/noforce за0.275с.
13raw receipts+inventory/attrs сохранены на .15E Reviews/
p8-peer639-qualification-01 и Root/Bin Attempts/p8-peer639.
Модели, claims, reserves, source SDK и научные процессы не изменялись.

Следующее: связать весь per-receiver managed journal с восстановленной
глобальной ревизией без искусственного обнуления peer_transitions; проверить
actual delay transactions и численные final residuals. Затем joint/Cal/export,
квалификация полного frozen reader и исходная R2seq/roundrobin научная пара,
отдельный Test/cold import. Локальный interleaved reader остаётся отдельной
работой. Полные P8/P7,10partial P6 и итоговая цель не завершены.