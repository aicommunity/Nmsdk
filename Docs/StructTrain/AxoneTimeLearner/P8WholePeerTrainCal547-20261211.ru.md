# Полная приёмка фактического Train/Cal 50 мс после публикации .14

547 — bounded reader на .15 для существующего541. Ждёт закрытый
publication542 с фактическим закрытием producer и publisher; PID с .14
не запрашивается как локальный PID .15. Нет Native, Train/Cal/Test,
compiler, новых claims или резервов. SDK и действующие workers не меняются.

Новый отдельный p8_peer_traincal_archive поддерживает именно kind541,
не контракт контрольного537 или прежнего P6. Сверяет все переданные байты,
исходники541/542, точные actor PID/creation/job и kernel budgets, permanent
claim, два входа,20runtime assets, runtime fingerprint и исходный541result.
Закрытый отрицательный исход может быть запечатан с явными unknown/error
в provenance. Закрытие, целостность архива, scientific Train и Test —
разные статусы. Положительная Native-приёмка не выводится из archive seal.

После закрытия publication выполняются два полных inventory/seal/verify и
commit_closed исходного8GiB ticket540, без нового резервирования. Если
полного Native capture нет, чтение scientific Train/Cal завершается честным
отказом после архивации и учёта; отсутствие данных не разрешает replay.

При полном capture read_parent читает все Train, fresh joint, все Cal/native
frames/dense scalars, реальный export/freeze и typed физический граф.
Используются принятые helper context526/511, negative-prefix reader546 и
явный relocated Store543: report.root остаётся исходным .14C, actual bytes
читаются на .15E. Предыдущий R01/InvalidObservation сохраняется и не
подменяется условием Exact/Confirmed. Последующий независимый Test
требует собственного admission; 547 его не запускает.

До ожидания5 реальных helper checks: закрытый actor544, отказы неверных
PID/creation/wall и отбрасывание чужого kind537. Это квалификация helper,
не whole541. Бюджет4GiB/16 процессов/129600с; ожидание118800с с отдельным
именем и явным отсутствием restart authority. 547 до закрытого фактического
чтения остаётся pending в собственной ветке; приёмки527/512/484 не меняются.

547 подготовлен и зарегистрирован один раз на .15: SourceRoot
a8b27de55d7a3e5a72d368917b02d1f114512aad/Bin5938384de30dfdcfe068394cac0d73a70e455142,
AST7/два finite Git packets/ValidateOnly. Worker18324,
creation134414238408917358,JobLocal\AxoneWorker-94d58fc2-e495-4c6e-8caf-bd3cba2f786a,
подтверждён живым с тем же creation. Все5 реальных helper checks прошли:
checks968B/SHAfdd7f31a624b1bfbbc218bea061b51f55eca20c857d52733bb98f046edc7ea81.
Теперь ждёт actual closed publication542. Это не приёмка whole archive
контракта на541: тот будет проверен только после фактического закрытия.
NoFF546 с121raw receipts уже включён в pending542: Root84b3398b9588c9912eebc0e9251c0de3c4c18556,
Bin5a142396251d5f209224a070ef8d2ac7ca1c15e3. Цель остаётся активной.

## Фактическое полное чтение547

547 завершён на .15:worker18324,creation134414238408917358→exit134414262583961003,
natural0/valid/allclosed/noforce. Whole peer publication542 также закрыт,
1308/creation134414206955049149→exit134414261508913106. Проверены реальные
owner/Native/kernel budgets, source541/542, original inputs и runtime,
late capture/maps, весь transport, export/freeze и typed physical graph.

Научный исход50мс отрицательный, данные полные: Train1презентация,
R01/InvalidObservation/0valid observations/0delay edits, source4спайка,
все4terminal по5. Затем1fresh joint и все17фактических Cal windows:
510017native frames/7650255dense scalars. Cal R01/NoMeasuredGap, порог1.0у.е.
сохранён. Characterization proposal независимо пересчитан; Candidate и
Confirmation не выполнялись, поскольку не найден measured gap. 51окно —
максимум объявленного бюджета, не обязанность дорабатывать ещё34 окна
после законного terminal NoMeasuredGap. Нового Train/Cal не требуется.

Область этого результата — один case p8s_span50_r01_same_o7_uniform_managed_seq,
а не все паттерны50мс, другие начальные состояния или все аксонные методы.

Изменений первоначального report.root при .14C→.15E переносе нет:
explicit relocation543 проверил69Store files/2224677B. Export graph178nodes/
39class images согласован с фактическими окончательными physical images.
Native XML cold roundtrip и независимый Test50мс этим не выполнены.
NoMeasuredGap не объявляется обученным распознавателем или успешным Test;
последующий evaluation требует отдельной исходной политики/admission.

Whole archive342files/53767965B запечатан и повторно проверен. Исходный
ticket540 учтён:exceeded_reservationFalse/over_capacityFalse. Proof2795B/
SHA476f89d2b3042fb642be795772c645abec082b27b963cf4274cc642e418e0410;
full reading3959B/SHA7ca20529cd59a77a9165462a72c7a530fa0a831762f284ae629f0f2cf0f82e81;
pointer1396B/SHA51cff68cd51239ac3bf52410b624ed6e3ac02b6036d620eb6215c26d2d4ab62e.
Полнота источников/архива, negative scientific outcome и завершение полного
P8 сохраняются как разные статусы. P8 остаётся открытым, P7 отложен.
