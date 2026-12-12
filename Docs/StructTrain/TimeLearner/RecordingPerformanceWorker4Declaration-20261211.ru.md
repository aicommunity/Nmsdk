# Проверка производительности на Worker4

Продолжение [матрицы](RecordingPerformanceMatrix-20261210.ru.md) и
[плана R1–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Состояние: подготовлены controls; запуски ещё не выполнены.

Прежние16профилей Classic/Branch × N0/N1 ×2000/20000Гц ×local/SMB
перенесены на Worker4 без изменения подписанных физических jobs. Для каждого
профиля сохраняются10model-секунд, пять пар AB/BA/AB/BA/AB, прежние sample,
tick и wall budgets. Всего160native jobs. Это техническая нагрузка записи,
а не новая серия обучения или поиска. Внутри пары меняется только явная policy.

Новый runtime — отдельный SDK-f3, Root e04bf25176/Rdk82e296a3/Pulsec7a376cf.
До запуска нужны закрытая успешная сборка и закрытая положительная проверка
source-input-a1. Каждый профиль проверяет свободный бюджет действующего Main
и резервирует1slot/3GiB RAM. Native cgroup получает2GiB, controller —1GiB;
все вычисления ограничены CPU3/nice10. Профили выполняются последовательно.
Задания дендритного и аксонного исследований, их реестры и лимиты не меняются.

Local outputs размещаются в собственном подкаталоге
`/home/user/Nmsdk-experiments/jobs/Recording-ProbePerf-local-Worker4-20261211-a2`.
Main disk reservation —1GiB. Для SMB используется существующий CIFS mount
`/mnt/disk4tb`, источник `//10.245.1.17/disk4tb`; это другой измеряемый профиль,
его результаты нельзя выдавать за прежний M40/Disk2tb. Выходы находятся в
`Nmsdk-StructTrainExpArchive/recording-R1-R4/Recording-ProbePerf-SMB-Worker4-20261211-a2`.
Файлы object store и настройки mount не меняются.

SMB-профиль использует действующий volume registry
`resource-reservations-archive-publication.sqlite3` и отдельную резервацию512MiB;
Main резервирует128MiB локального диска для controls/readbacks. Новый объём
outputs каждого профиля ограничен448MiB, readback —32MiB. Всего16сохранённых
партий дают не более7GiB outputs. Перед стартом и во время работы проверяются
фактические floors16GiB local и32GiB SMB. Законченные партии сохраняются.
При занятом бюджете новый профиль не запускается; иной реестр не подставляется.

Wall охватывает полный run_job со штатным аудитом и manifest. Дополнительное
независимое чтение проводится после остановки wall. Сравниваются pre-text
binary64 digest, каждый декодированный sample/timestamp, packet, физические
initial/final snapshots и execution. Измеряются samples/sec, native CPU,
VmHWM, kernel/logical IO, физические байты и файлы job/native; kernel IO не
объявляется сетевым трафиком SMB. Контейнер разбирается по категориям хранения.
Медиана new/legacy должна быть не выше1,05 в каждом из16профилей. Подготовка
controls, успешный расчёт с невыполненным порогом и пропуск профиля не считаются
прохождением. Крупные корпуса, память proof/import и архивное восстановление
остаются отдельными критериями полной приёмки.
