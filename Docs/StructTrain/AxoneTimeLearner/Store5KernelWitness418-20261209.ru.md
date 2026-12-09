# Независимый live kernel witness первого Store5

Наблюдатель418 сопровождает только исходный Store417 worker17884/
FT134412587114541147 и attempt durable-store5-d497-112ae76f-n15-01.
Его271B identity record и controller26556B связаны с recipe поSHA.
Runtime397 используется без изменения. Наблюдатель не создаёт и не повторяет
Native, не резервирует дисковую квоту, не принимает чужой процесс в свой Job
и не имеет terminate rights для наблюдаемых процессов.

Переиспользуется неизменённый native_kernel_witness.py4297B из принятой
квалификации404(8/8). Старые8 tests не повторяются. Load/natural/bound/
progress/observe сверяются поAST с qualified404; единственное допустимое
изменение observe — текст phase waiting_for_store5_native_identity.
До ожидания проверяются реальные self kernel sample, первоначальный worker,
exact FILETIME и физический EXE runtime397.

Только QUERY_LIMITED_INFORMATION|SYNCHRONIZE(0x101000), poll200мс,
maximumwait172800с. Собственный observer job256MiB/8process/174600с.
Сохранённый witness описывает один действительно живой kernel sample;
он не подтверждает будущую полноту расчётов, lifetime DLL closure или
независимо проверенное членство Native в Job. Эти области проверяются
отдельным reader исходных process/capture/limits/JUnit/files.

После исчезновения наблюдаемого worker отсутствие live witness сохраняется
как отрицательный результат наблюдателя, не повод повторного Native.
Новый default entry не поддерживает --qualify, прежние qualified tests
не могут быть случайно запущены этой регистрацией.

До actual результата witness не заявляется полученным. Store5/полнаяP8,
P7/16740 и финальная интеграция остаются отдельными этапами.
