# Подготовка следующего условия P8: 50 мс на .14

После положительного численного контроля539 следующий заранее объявленный
случай — p8s_span50_r01_same_o7_uniform_managed_seq: M4, matrix_7, один
получатель, начальное uniform, managed, complete_sessions. Это второе
условие исходной первой когорты из семи, а не новый вариант алгоритма.
Случай25мс уже имеет принятые Train/Cal и текущую Evaluation525; его
обучение не повторяется. P7 для этой работы не нужен.

Источник50мс из494 сохранён:32799B/cd7bbb6c…. Кандидат521:
38452B/2b0add1d…, physicalkey88446329…. Проверяется byte identity кандидата
в Git, полная исходная цепочка authority/receiver archive и все оригинальные
input bytes. Native50мс пока не запускался. Остальные100/200/480мс и два
R02 случая из первой когорты остаются самостоятельными следующими условиями.
Все остальные методы и конфигурации большого P8 также остаются в плане.

540 на .15 выполняет только подготовку: повторно проверяет accepted521
и numerical539, валидирует неизменный кандидат, проверяет отсутствие его
permanent claim и резервирует8GiB для конкретного Train/Cal на .15E.
Перед reserve проверяется наличие общей ёмкости48GiB для шести оставшихся
Train/Cal первой когорты; резервируется только текущие8GiB.

Ресурсный realm686dbaf1… в ticket сохраняется по контракту legacy promote.
Это идентичность установленного quantity pool, а не версия исполняемого SDK.
ExecutionSDK остаётся cleanfd6950fa…; научный runtime — c1a0ad77… из519/532.
Контрольный EXE535 с FPcb47f8bd… для нового обучения не используется.
Доработка C++ или повторная сборка для данного условия не требуются.

Из binding521.promote получается actual runtime-case с неизменным physicalkey,
истинным capacity admission и запретом передачи независимых Test rows в Train.
До Native его точные байты публикуются в Bin/Configs/SpikeSamples/StructTrain/
AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/
p8s_span50_r01_same_o7_uniform_managed_seq-541-n14.json.
Receiver reference — тот же полный архив P5:1074213B/577c04fa…;
это исходный физический прототип, а не повторное обучение P5.

540 не потребляет Train/Cal claim и не запускает Native/models/compiler.
После публикации конфига отдельный peer runner должен проверить реальные
RAM/disk/host slots, clean SDK,20 assets и оба Native data inputs, затем
однократно потребить исходный claim88446329… в P8PrivateTrainCal.
Пути, журналы и новая ветка не создают новую физическую identity.

Envelope521 сохранён: до128 Train, одного fresh joint и51 Cal окна,
всего до180 окон/5400180 root samples. Физическая сетка20кГц/endtick30000
остаётся общей с другими длительностями. Native6GiB/16/108000с,
outer8GiB/32/118800с, primary<=6GiB/log<=64MiB/minfree64GiB.
Это предельные бюджеты, не обещание фактической длительности.
Для wall>24ч применяется уже проверенный адаптер524, без изменения SDK.

После actual closure нужны перенос на .15E, seal/quantity и независимое
полное чтение Train/Cal/экспорта; Evaluation допускается отдельно.
Отказ метаданных или публикации не разрешает повтор модели.
Source540 до .15AST/фактической подготовки не принят. FullP8 остаётся
открытым, P7 отложен; ongoing525/527 и чужие задачи не изменяются.

Подготовка540 принята: AST2/два finite Git packets/ValidateOnly; worker6664,creation134414180395780928→exit134414180649060660, return0/valid/allclosed/noforce. Proof1503B/31d1548e…; actual config39809B/7304a3e3… и admission4456B/d9ed218d… сохранены. Один reserve8GiB для50мс/541; проверено наличие48GiB для шести оставшихся TrainCal. Все исходные биты и physicalkey88446329… неизменны, firstclaim не потреблён. 17raw receipts63509B и exactconfig сохраняются в обоихGit/Bin. Следующий шаг — первый Native541 на .14; CPPсборка/25мсретрейн/независимыйTest в540 не выполнялись. FullP8открыт,P7отложен.
