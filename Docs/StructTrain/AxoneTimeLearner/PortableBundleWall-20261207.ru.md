# Отдельная длительная подготовка переносимого SDK

Подготовлен резервный metadata-only запуск331. Он разрешён только после
реального timeout и полного закрытия исходного Job326:
Local\AxoneWorker-aee4baaa-357d-4ca1-b30b-f4f34ab65fbe,
creation_filetime134411246752229688. Положительное завершение326 запрещает
этот запуск. До подтверждения terminal-state запуск331 не выполняется.

Подготовка полного SDK включает около113 тысяч рабочих файлов
(исторический перенос d23),их hashes,частные Git stores и ZIP.
Для отдельной новой попытки задаётся предел14400с вместо3600с.
Память3GiB,16 процессов,объём пакета2GiB,150000 членов,compiled686,
recipe21 и все физические условия сохраняются. Новая политика —
Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-portable-source-v2.json.
Это изменение времени служебного копирования,не времени модели.

Новые source/owner/output/Job имеют префикс portable-readiness331.
Промежуточный SDK — E:\Nmsdk-AxoneTimeLearner-Data\R31,
ресурс пакета — E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-02.
Исходные326,R26 и частичные файлы сохраняются; перезаписи или удаления
нет. Старый worker не останавливается ради новой подготовки и его
immutable предел не изменяется. До/после проверяются восемь SDK.

Проверка предшественника выполняется и в main,и в bounded worker,
включая job_name,creation identity,reason=timeout,all_processes_closed
и отрицательный complete. Результат содержит точный record исходного
owner и весь его закрытый Job. Source14 проверяет transport helper;
ни Native,ни compiler,ни gtest inventory заново не исполняются.

Если новая подготовка действительно понадобится,staging326 может
использовать bundle_directory=326-02 и фактический bundle producer.
Перед допуском Native330 необходимо явно заменить его ещё не
зафиксированные index pin,путь EXCHANGE и ссылки допуска на новый
положительный bundle331; отрицательный owner326 не исправляется.
Нужны настоящий stage proof,14 новых native-contract source checks,
опубликованный Bin launch и постоянная first-native claim.
Новый Native21 и семь физических gain-окон пока не выполнены.
