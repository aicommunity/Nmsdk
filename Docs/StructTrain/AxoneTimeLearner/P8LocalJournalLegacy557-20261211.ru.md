# Явный исторический профиль локального журнала — 557

Попытка556 закрылась штатным отказом reader, без запуска модели:
worker14768/creation134414308524310916→exit134414308673313723,
return1/valid/allclosed/noforce. Причина — KeyError `peer_transitions`.
Сохранённые P5 отчёты предшествуют добавлению этого поля. Это подтверждает
исходный `AxoneLocalTraining::Report()` в PulseLib6ce80bd1…: поле отсутствует,
остальные проверяемые phase/journal поля присутствуют. Современный reader
не должен молча приравнивать любое отсутствующее поле пустому журналу.

Новый helper принимает явный профиль `legacy_P5_without_peer_transitions_v1`
только по аргументу caller; он требует исходного отсутствия поля.
Default `current_sequential_v1` требует явного пустого `peer_transitions`.
Первичка P5 не переписывается, пустое поле в неё не вставляется.
Квалификатор557 связывает исторический профиль с теми же четырьмя
закрытыми P5 историями548 и проверяет полный seal до/после.
Самостоятельный будущий P8 LocalTrainStream использует современный профиль.

Сохраняются исходный отрицательный556 и его closed owner/result.
557 выполняет4positive whole metadata histories и40semantic negatives:
девять изменений556 на каждую историю плюс обязательное отклонение
исторического отсутствия поля современным профилем. Всего44checks,
.15 2GiB/16/1800с, выходы16MiB; source до AST/actualrun не принят.
Модели, Train/Cal/Test, compiler, claims/reserves не запускаются.

Ограничение прежнее: journal/certificate metadata не заменяют полное
чтение dense/feedback, пересчёт всех batches, typed auxiliary context
и cleanup. Полная локальная P8 приёмка и interleaved reader ещё нужны.
Действующие525/527/551/554/555 не меняются; P8 открыт, P7 отложен.

## Фактическая приёмка помощника

Source557 Root019071cbe4398f4aace5a6439f7953d4b495c428 /
Bin2396f7617b722b85aa4be31fbdad17e9b8897858;
AST3, два finite Git packets и ValidateOnly пройдены.
Worker13080/creation134414310733916346→exit134414311037520084,
Job `Local\AxoneWorker-ed5cbaec-7fac-4a0a-9c45-bf5a2bfee3f0`,
natural0/valid/allclosed/noforce,30.374с. Все44checks пройдены.
Proof910B/SHAa147a5abc56307e21524cf46f8befacf1a07f1e4c2b504402e250ea272a1cf0c;
checks16195B/SHA89f38a2487028f7ed66db6b32aa9c6d4daed0d183ca8634aba2fa80a357e3134.

Прочитаны все512 Train metadata: по128 на каждую из четырёх историй,
4reference+120learning+4freshfinal. Все128 наблюдений каждой истории
валидны; финальные сертификаты существуют и все16 residuals пересчитаны.
Во всех четырёх случаях OutsideTolerance/exact=false сохранён.
У teacher/plastic29 изменений задержек; у teacher/frozen,
activity/plastic и activity/frozen —0. Это результаты проверки
исторических P5 метаданных, не новые P8 опыты или новые dense измерения.

Весь исходный P5 seal и SDK до/после неизменны. 27компактных технических
receipts39229B вместе с отрицательным556 сохраняются exactbytes
в Root/Bin под `Attempts/p8-journal556-557`. Тяжёлые данные не включены.
Принимается helper полной phase/journal/certificate проверки;
полный LocalTrainStream, измерение каждого события/batch, typed auxiliary
images, cleanup и текущий P8 локальный scientific run остаются открытыми.
