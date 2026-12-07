# Контроль1+10 между исходными216/13 и возвратом научной очереди

Текущий принятый вариант302 и исправление реального SDK entry contract
описаны в [протоколе приёмки](OwnedWorkerEntryContract-20261207.ru.md).
Фактический handoff выполнен: новый9092 ждёт175/195 с пустым stages;
остановлен только старый ожидающий16464. Native195 сохранён.

Этап300 заменяет только ожидающий metadata-координатор288. Исходный
Native19510588,его версия732244a2, лимиты и первое исполнение сохраняются.
Стадии216/13, attempts, SDK, протоколы, бюджеты и алгоритмы запечатывания
сохраняются из288. Ни один начавшийся Native не повторяется. Набор80
M=4 и полная научная P8 остаются отдельными незавершёнными задачами.

Передача разрешена только точному16464 с creation1796602288170ms,
producer35ee1a4c, finished=false, models_executed=false, фазой ожидания
175/195 и пустым stages. Сохраняется побайтово прежний windows_metadata_fence:
retained handle, временный suspend только metadata, запрет worker-потомков,
повторная проверка в suspended callback, resume при любом отказе до stop.
Если195 закрыт либо216 уже начат, handoff запрещён. Сам195 удерживается
query handle и проверяется до/во время/после; остановка Native не разрешена.

Новый controller сначала проверяет свой реальный named Job32GiB/64 процесса,
wall345000с при Task PT96H, создаёт ready и ожидает отдельного положительного
handoff-owner. Такое ограничение охватывает длительный подсчёт файлов,
чтение, stage metadata и дочерние seal Jobs. Оно не меняет внутренних
лимитов Native216/13. Внешняя оболочка контролируется ранее принятым
OwnedWorker без изменения его пределов7суток/64 процесса.

После закрытия175/195 выполняются первые исходные216, затем13. После
seal/verify/quantity settlement обеих стадий controller сохраняет фазу
both_native_closed_original_poller_resume_pending, освобождает исходные
node/native mutex и напрямую создаёт принятый pipeline298 OwnedWorker
24GiB/64 процесса/48000с. Его actual parent_pid равен ready.pid sequence.
В течение работы pipeline документ владельца sequence не изменяется.
Pipeline вновь получает исходные reservations и сам проверяет closed
boundary, exact parent handle, внешний kernel Job, готовые297/293 и
неизменённые SDK. Proxy-контроллер и запуск из предиката guard не используются.

Pipeline roota155e212 и launch Bin f94c893b закреплены в
Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-sequence-v3/launch.json
из Bin e3fffd3f. Первоначальный вариант300 сохраняется в истории вместе
с его отказом metadata-entry до ready; старый pipeline298 не исполняется.
После его закрытия возврат прежнего poller разрешён только при finished,
all_owned_jobs_closed и safe_to_resume_original_science, подтверждённом
закрытом внешнем Job без принудительного удаления потомков. Отрицательный
контроль не запрещает возврат науки при доказанном безопасном закрытии;
итог sequence при этом остаётся отрицательным. Неизвестное закрытие требует
отдельного аудита. Исходный poller174170e8 и неизменная g06 claim сохраняются.

Объявлены18 новых source checks для другого predecessor288, pipeline/Job
binding, отказов handoff/resume и реальной sharing violation Windows при
metadata save. Старые12 guard288 и11 pipeline298 не повторяются. Source
qualification сравнивает AST исходных run_stage/seal/admission функций,
оба готовых runtime и preflight298, фактические живые handles16464/195,
исходные node documents и все пять SDK до/после. Она не исполняет модели.

Первые18 source checks прошли; повторная приёмка302 сохранила их без
повтора и проверила фактический ABI отдельным Windows Job301. Handoff
закрыт естественно с0; исходные195, очередь299 и g10/.8 сохраняются.
Первые216/13, физический1+10/99 и независимое чтение ещё не выполнены.
