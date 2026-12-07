# Закрытая группа P6 g10 и неопределённое закрытие одного reader

Краткий readonly-опрос7 декабря2026 установил завершение g10 на .8:
peer-main-b80d969b-g10-n08-01/result.json имеет finished=true,complete=true.
Прежние четыре Native PID12468/8048/4704/4608 отсутствуют; текущие десять
Native относятся уже к g11 и имеют новые пути. Никакой запуск не повторялся.

На .15 финализатор C:\Projects\nmsdk-axone-control\
peer-main-queue299-g10-finalizer-01/result.json закрыт с complete=false.
Все десять Native приняты и учтены, transport audits положительны.
Девять независимых reader имеют reader_complete=true, естественное закрытие
Job с0 и analysis pointers. Для axone_span200_c25pf_rs_hetero_s09_b2048
(attempt peer-main-b80d969b-103-01) returncode reader равен0, но
all_processes_closed=false и reason=incomplete_windows_job_membership.
Это отказ подтверждения закрытия Windows Job; он не доказывает ошибку
численных данных или отсутствие завершённого анализа.

Закрытый финализатор пытался выполнить main_capacity.commit_analysis_closed
после чтения analysis pointer. Защита отклонила job с неизвестным закрытием,
а общая очередь299 сохранила g10 в phase=review. Это корректный отказ;
ослабление natural/job-closure проверок и повышение группы до complete
по одному returncode0 запрещены. Девять уже готовых reader сохраняются.

Следующее действие — ограниченное чтение точных исходных worker/result,
owned-process, limits и запечатанного анализа103. Проверяется возможность
отдельного доказательства исходного закрытия без изменения его документов.
Если доказать естественное закрытие исходного Job невозможно, разрешён
новый независимо ограниченный reader тех же замороженных Native-данных
в новом каталоге с отдельной ёмкостью и сохранением старого отказа.
Повтор Train или Native103, всей g10 либо g06 не требуется и не разрешается.

Живые authority299, sequence302, Native216 и g11 не изменены. Прежняя
авторитетная полная приёмка P6 остаётся80/260; девять новых отдельных
reader g10 не объявляются завершённой группой. Настоящие Cal/Test и
научное качество сохраняют собственные критерии.

## Принятый readonly-аудит311

Root6b329e387121934eba97242309eef3a2e1a84a62, Task
AX234-Retained-Reader311-Audit-n15-01. Ограничения512MiB/8/600с;
owner закрылся естественно с0, all_processes_closed=true, без
принудительно завершённых потомков. Проверены точные hashes восьми
неизменных входов, frozen source_closure b80 и исходный Job/процесс.
OpenJobObject вернул2 (объект отсутствует), OpenProcess —87 (PID
отсутствует). Это не восстанавливает историческое естественное закрытие.

Анализ103 действительно сохранён: analysis_complete=true,
native_execution_verified=true,317 окон/9510317 отсчётов. Его manifest
связан с исходным Native pointer. Исходный job returncode0 и отрицательный
вердикт all_processes_closed=false сохраняются побайтово; сертификат
численного анализа не принят. Требуется новый reader одного сохранённого
Native, отдельный каталог и отдельная reservation; девять других анализов
не повторяются. Исходную reservation64MiB автоматически не освобождать.

Verification3972B,SHA256
e9278c2c6bdbd7b979c88ef0aafad248eada09ea5303dd3046bb8a55b750f8b5;
owner1222B,SHA256
9667536583a051731468812be81e1b694140e8095713b0e345c0348510e3effe.
Компактные proof/owner/source сохранены в Attempts/retained-reader-311-audit;
большой численный документ и исходные данные остаются на .15 E:.

## Объявленная одиночная повторная обработка312

В Bin734204dab8a8a5904f8f2bb4853377e39e85c4b0 заранее опубликован
P6/retained-reader-103-closure-v1/diagnostic-contract.json. Новый analysis
peer-main-b80d969b-103-01-analysis-closure312-01 использует исходные
запечатанные Native-данные и неизменный reader SDKb80. Его Job ограничен
2GiB/8/14400с, внешний owner —3GiB/32/15000с. Отдельная reservation64MiB
не заменяет прежнюю неопределённую reservation. Train/Native запрещены.

До обработки проверяются закрытый положительный audit311, точные hashes
восьми исходных документов, исходный Native seal и frozen source_closure.
После нового естественного закрытия выполняются seal/verify, учёт новой
analysis ёмкости и сравнение прежних/новых численных итогов. Отдельный
производный group-result сохраняет девять прежних результатов и исходный
отрицательный worker103 вместе с новым reader. Исходный финализатор и
живая queue299 не переписываются; допуск производного результата в очередь
остаётся отдельным безопасным этапом. Исходник312 ещё не исполнен.

312 запущен из Rootf8bc65d1956a045907eb7b09140da9a5192a3f3a,
Bin734204dab8a8a5904f8f2bb4853377e39e85c4b0, Task
AX234-Retained-Reader312-Reanalysis-n15-01. Конфиг1738B,SHA256
be10240c3362a251dca47318c79e73c0da5277dfd715a4b98c8aed3b42d16a23.
Worker reader10404/creation_filetime134411088419237763,
Job Local\AxoneWorker-0fcef0d2-b8a8-44ed-949e-22ba762e34dc.
AST entry проверен на .15; завершение нового анализа ещё не подтверждено.

## Закрытый положительный результат312

Reader завершился естественно с0, validity=valid,all_processes_closed=true,
без принудительно завершённых потомков,263.0179871999426с. Внешний
owner также естественно закрыт с0. Новая analysis reservation учтена по
проверенному seal; прежняя неопределённая reservation не освобождалась.
Подтверждены317 окон/9510317 отсчётов, совпадение исходных/новых
historical_counts, independent_counts и остальных объявленных численных
полей. Frozen source и все восемь исходных документов остались неизменны.

Verification2434B,SHA256
41877ff27618e263102b7d67652f325b207f48636eca5ac1103c34d5386e3a00;
owner1223B,SHA256
0a552bad623aacf17dd813153213c7a50ada7b9441d5ee65d46059c292fd19bb.
Производный group-result33360B,SHA256
b40c875d3ac1fc2eff97d58718fc3ba283c1fd5781e3f686f3bd9b24573ce470
содержит девять прежних закрытых reader и новый положительный103. Старые
отрицательные worker/error явно сохранены в отдельных полях; исходный
group-result не менялся. В Attempts/retained-reader-312-reanalysis находятся
10 технических файлов42395B и manifest; первичные численные данные в Git
не переносились. Безопасный metadata-допуск этого результата в живую
queue299 ещё обязателен. Полная P6/P8 не объявляется завершённой.
