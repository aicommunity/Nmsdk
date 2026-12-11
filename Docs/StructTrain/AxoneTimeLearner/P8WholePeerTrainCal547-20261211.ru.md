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
