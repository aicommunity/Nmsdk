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

## Наблюдавшееся закрытие326 и запуск331

Исходный326 действительно завершился по timeout за3600.1086446с:
returncode1460,all_processes_closed=true,creation_filetime134411246752229688,
exit_filetime134411282753576637. Это остановка worker по пределу,не
естественный положительный0. descendants_terminated=false сохраняется
отдельно; ни Native,ни compiler не запускались. Итоговый bundle proof
и index не появились. FileNotFoundError в owner — последующая попытка
прочитать отсутствующий proof,а не первичная причина timeout.
Source transport tests14/14 сохранены отдельным журналом; это не14
новых native-contract checks330. ЧастичныйR26 не менялся и не удалялся.

После проверки закрытия опубликованы Root82d3d59d69e0dd59f4b81cc4d45fd2b0c29feb74
и Bin169973267a708d8f8dadbf4342b26207749177e0. Новый entry14227B,
SHA2567e76913907aa0e7a96377060d27471e6902e6732ab775ff872091f3f6229aa70,
прошёл parser check на .15. Зарегистрирован отдельный Task
AX234-Portable-Readiness331-n15-01 с новым4ч OwnedWorker.
Пять технических файлов закрытого326 включены в
Attempts/portable-bundle-timeout-326; raw/partial SDK остаются вне Git.

## Закрытие331 по лимиту

Попытка331 также достигла своего неизменённого лимита14400с: Job
73c7f00c-6640-4328-baa5-88dbdc5b7b4d, PID7176,
creation134411283288671478/exit134411427291286872,
wall14400,0802203с, timeout/1460, all_processes_closed=true,
descendants_terminated=false. Это не естественный успешный код0.
Owner отрицателен; FileNotFoundError отсутствующего verification — вторичная
ошибка оформления после timeout. Индекса и ZIP в326-02 нет. Native21 не начат.

R31 не меняется. Функциональные файлы и восемь независимых Git stores
уже были созданы; восемь временных packs присутствуют. Attestation
source-projection.json ещё не сформирован. Это допускает новую ограниченную
проверку закрытой копии как входа, но не её автоматическую приёмку.
Следующий способ должен избежать повторного полного копирования и измерить
затраты инвентаризации, сохранив полный состав, hashes, объём и ограничения.
Прежняя R26 и исходные отрицательные результаты326/331 сохраняются.
Квитанции: Attempts/portable-bundle-timeout-331. Все14 исходных тестов331
прошли, но это не доказывает готовности полного пакета.