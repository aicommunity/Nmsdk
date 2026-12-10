# Ограничения native unit перед измерением скорости

systemd-run создаёт отдельную native unit; affinity и nice Python-контроллера
ей автоматически не наследуются. Поэтому прежнее указание CPU10/nice10
в декларации RecognitionAB-a1 относится только к Python driver. У native
процессов этой завершённой проверки были реальные memory/task cgroups,
но CPU affinity/priority не фиксировались. Это не меняет сравнение записанных
значений и отрицательных scientific outcomes; CPU-профиль по нему не принимается.

Для предстоящих performance profiles добавлена явная operational process
policy schema3 с scheduling={cpu_affinity:[10],nice:10}. Старые policies1/2
сохраняют прежние поля и поведение. Policy3 использует существующий внешний
Main lease владельца; managed schema2 reservation не подменяется.

До start.ack применяются свойства только новой собственной unit:
CPUAffinity, Nice и CPUQuota=100% на один выбранный CPU. Пока Python launcher
ждёт ack, читаются kernel cpu.max, все его threads, affinity и nice, PID/start.
Несовпадение блокирует native exec. Signed scheduling-readback связывается
с contained binding. При post-work capture дополнительно проверяются реальные
threads и cpu.max native-процесса. Portable audit проверяет эти связи;
он не превращает произвольный сохранённый kernel record в execution attestation.

Request этой unit получает отдельную schema2; старые contained requests1
не меняются. Локальные unit properties не изменяют manager defaults, другие
jobs, mounts или общие реестры. Перед серией нужны actual Linux kernel test
и адресный native pilot; unit-тесты сериализации этот допуск не заменяют.

Ранее объявленные16 performance profiles ещё не запускались. Перед запуском
их driver и request fingerprints обновляются для policy3 и нового frozen
Python actor. SDK-a6 и внутренние физические jobs остаются прежними.
