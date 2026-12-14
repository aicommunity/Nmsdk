# Согласование файлового guard с длительным Native лимитом

При проверке полного пути522 обнаружен второй предел86400с:
main_execution_budget.validate_limits вызывается конструктором штатного
OutputBudgetGuard. Изменение Windows backend515/SDK518/runtime519/reader520
этого отдельного конструктора не меняло. В522 guard создаётся до reserve
и permanent claim, поэтому такой отказ не выполняет Test и не потребляет
его физическую попытку. Живые522/Cal510/511 не изменяются; исходный отказ
будет сохранён. Источники523 ещё не запускались: их prefix wrapper
предназначался для522 и потребует явной привязки нового запуска.

Прочитан фактический контракт guard: __call__ проверяет только primary/log
bytes и свободное место. Поле wall используется для validation/report,
реальное истечение времени обеспечивает Native Windows Job. Новый явный
LongWallOutputGuard — отдельный управляющий адаптер для exact qualified520
runtimec1a0ad77…; SDK и его production validator остаются неизменными.
Адаптер отдельно проверяет int wall1…604800 и qualified flags/fingerprint,
проверяет реальные runtime bytes. Конструктор прежнего guard получает
ограниченную проекцию wall≤86400 для своей исходной validation; затем
report/stop сохраняют настоящий объявленный Native wall. Проекция и
владелец времени явно записываются в report. Все non-wall validators,
owned-path/identity checks, sampling, preflight и cancellation methods
наследуются без копирования или изменения.

Новые8 проверок должны подтвердить четыре бюджета108000/159600/187200/
604800, отказ старого runtime/неправильной policy/нечисловых и чрезмерных
wall, исходные non-wall ограничения и наследование методов. Два реальных
quota overshoot в собственных fixture-файлах проверяют primary/log stop и
запись только собственных cancellation files. Модели/Native/compiler,
резервации, изменение frozen SDK/live controller запрещены. Эти проверки
не изображают реальное ожидание44часов или новый научный запуск.

524 принят после .15 AST4/двухfinitepackets/registrar parser0:
8/8 проверок, failures/errors/skips0. Worker5892,
FT134414023811692195–134414024478358334,
Local\AxoneWorker-6fbde2f4-1fcc-41c4-84f8-1a3fd21ddd5c,
natural0/valid/allclosed/noforce66.69724090001546с.
Proof1040байт/836dbf2e3ac25b7f63b65729c1fd6b4108dcd111e7466ff3f1cb89421e059645.
Оба actual quota controls записали корректные собственные cancellation
files; inherited validators/methods и frozen SDK остались неизменными.
16rawreceipts/20499байт сохраняются в обоих Git, без fixture payload.

Независимое511 завершилось natural0/allclosed/noforce: проверены все51Cal
окно/1530051кадр/22950765dense scalars, actual reconstruction/export/freeze,
итогR01 Confirmed, threshold0.054520671118012246у.е. WholeP8/Test этим не
подтверждаются. Source523 прошёл .15 AST3 и registrar ValidateOnly;
его task не регистрировался, полный reader ещё не принят.

После приёмки нужен отдельный
Evaluation controller с этим объявленным адаптером и повторным использованием
готового522 phase packet/принятого511, если они уже созданы. Train/Cal и
успешная подготовка522 не повторяются. Затем actual Test и полное
независимое чтение всей Evaluation; P8 остаётся открытым, P7 отложен.
