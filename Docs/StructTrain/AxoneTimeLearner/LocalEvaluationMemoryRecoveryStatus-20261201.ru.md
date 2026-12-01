# Восстановление P6 после отказа ресурсного допуска

SDKf0f01afb [собран и развёрнут успешно](LocalEvaluationExecutionBuildAcceptance-20261201.json);
[архив сборки](LocalEvaluationExecutionBuildArchive-20261201.json) сохранён.
Первая P6-группа остановилась до ключей и процессов на пороге 17 GiB
доступной памяти. [Отрицательный результат](LocalEvaluationMemoryFailureGroup-20261201.json),
[архив группы](LocalEvaluationMemoryFailureGroupArchive-20261201.json) и
[архив матрицы](LocalEvaluationMemoryFailureMatrixArchive-20261201.json)
не изменялись. Поле native_groups_started_this_invocation=1 обозначает
один запуск Python-supervisor, а не исполненную нейронную модель.

[Проверка перед восстановлением](LocalEvaluationMemoryPreclaimEvidence-20261201.json)
подтвердила отсутствие первичных ключей, Native-попыток с rootf0f01afb,
выделений в ledger и созданных групп работников. Владельцы 14012/6236
и supervisor1772 отсутствовали в ОС. Оба отрицательных архива перечитаны.
Для вспомогательного анализа Windows Job не захватывался; положительное
доказательство закрытия несуществовавших Native этим не выдумывается.

[Новый код ожидания памяти](LocalEvaluationMemoryAdmissionProtocol.ru.md)
прошёл [30 проверок на .15](LocalEvaluationMemoryAdmissionQualification-20261201.json).
Порог 17 GiB и десять работников сохранены. Два достаточных измерения
требуются до ключей и перед работниками, на каждое ожидание отведено
не более 900 с. Ошибка API и нехватка к сроку остаются отказами.

Повторная привязка очереди 05 выдала 57 файлов. Пять P5 inputs остались
побайтово прежними, поэтому старое требование 57 Git-изменений было
неверным. [Исправление публикации](LocalEvaluationRebindingPublicationProtocol.ru.md)
прошло ещё [30 проверок](LocalEvaluationRebindingPublicationQualification-20261201.json).
В diff могут отсутствовать только эти пять известных файлов; фактические
Git-байты всех 57 всё равно проверяются. Очередь 05 PID3744,
creation2026-12-01T19:01:11.4017640Z, остаётся в waiting_for_publication
без publication.json. Публикацию ей не подавать. Её данные не меняются.

Научный источник новой очереди —17867dbdc49305041e8538c5a71d23c0839ae37b,
ветка 81. C++, PulseLib/Rdk, входы и критерии прежние. Вспомогательный
источник —f7ea04dbb7271d8f7137f391d7181c94afddef4a;
[его квалификация](LocalEvaluationRebindingRecoveryPreparation-20261201.json)
подтвердила точные байты обоих проверенных изменений, прежние 17 тестов
упаковщика и четыре PowerShell-файла. Повторного исполнения прежних
17 тестов не заявляется. [Владелец №06](LocalEvaluationRebindingRecoveryLaunch-20261201.json)
PID288, creation2026-12-01T19:08:44.7046290Z, связал 50 сохранённых
исходов. Все 57 файлов опубликованы в Bin e91f0a2 и rootda0e2350;
[серверная приёмка](LocalEvaluationMemoryPublicationAcceptance-20261201.json)
подтвердила все байты, происхождение и неизменность кода/библиотек
относительно научного источника. Начата подготовка SDKda0e2350.
Требуются его сборка и настоящие Cal/Test с независимыми читателями.
Научная P6 ещё не выполнена.

Зависимая [очередь P4 №02](MainRecoveryP6PredecessorFailureTerminal-20261201.json)
завершилась до своих authoring/build/Native, поскольку P6 №04 не закончилась.
Её зависимость обновлена: [очередь P4 №03](MainMemoryRecoveryStatus-20261201.ru.md)
с проверенным ожиданием прежнего порога памяти ждёт P6 №06.
260 условий обучения не меняются.

Отдельная [проверка пригодности SDKf0f01afb для P8](TrainedArborEarlierSdkPreflight-20261201.json)
остановилась до binder: этот научный срез не содержит arbor_transfer_runtime.py
и M4 transfer fixture, имеющихся в более позднем направлении. SDK не менялся,
модели не запускались. Для 50 переносов P8 нужен собственный полный
источник и допуск; инженерные M=2 проверки не заменяют эти измерения.
