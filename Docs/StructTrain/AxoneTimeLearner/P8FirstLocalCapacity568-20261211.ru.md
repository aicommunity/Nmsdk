# Проверка общей физической ёмкости .14 — 568

Original567 завершился до Native и permanent claim: worker9908/
FT134414396419036444→134414396495517677, return1/allclosed/noforce.
Причина — перенесённый с .15 абсолютный минимум30GiB. Реальная .14
имеет32107872256B visibleRAM (29,9GiB), available16378593280B.
16raw receipts32839B сохранены в Attempts/p8-local567-unstarted обоих
репозиториев и .15E/Reviews/p8-peer567-negative-raw-01; исходный отказ
не переписан и не является результатом локального обучения.

568 вычисляет minimum_total_physical_bytes из объявленных квот:
existing8GiB+new8GiB+minimumfree2GiB=18GiB (19327352832B).
Отдельные проверки availablebefore12GiB иavailableduring2GiB,
лимиты Native6GiB/owner8GiB, пределы времени/данных и old551 lane
сохраняются. Эти guards — наблюдаемые ограничения, а не физическая
предварительная резервация RAM; при падении доступной памяти
останавливается только собственный Native по штатному cancel/Job.

Новая immutable Own/source/task568 использует тот же firstlocal attempt
`p8-local567-n14-span25-r01-teacher-plastic-01`, config39981B/0e7f1442…,
physical80532634… и уже существующий566ticket8GiB. Нового reserve нет.
До первого Native проверяется именно actual closed567 с models=false,
native_launch_consumed=false, исходной ошибкой/истинными process times.
Постоянный claim directory всё ещё обязан отсутствовать. Поэтому это
новая попытка инфраструктурного допуска до первого исполнения модели.

Постановка [567](P8FirstLocalCohost567-20261211.ru.md),7actualcohost
controls,20c1assets,2inputs, schema2 currentowner claim и final
closed-controller marker сохраняются. Старые Own567/runtime/выходы
и текущий551 не меняются. Full currentlocal Train/Cal reading, publisher,
archive/quantity, Test/cold imports, interleaved/shared/growth/lifecycle,
полная программа P8 и заключительные работы остаются. P7 отложен.
Source568 до AST/actualrun не принят.
