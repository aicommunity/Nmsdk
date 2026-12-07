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
