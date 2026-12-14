# Отдельный исполнитель и первая полная сборка P7

448 является веткой источников исполнения P7. В её Root явно записаны
шесть library links принятого SDK686, включая Pulse a4ea9b14. Разработанный
Pulse e9d93b80 остаётся в ветках P8/447; его рабочая копия и история
не переключаются. Эта запись старой compiled версии нужна для согласованного
исполнителя P7 и не является откатом разработанной аксонной модели.
При финальной интеграции сохраняется принятая версия компонентов P8.

## Создание копии на .15

Новый C:\Projects\nmsdk-axone-sdks\<producerRoot8> содержит собственные
Git stores всех восьми репозиториев. Для Root выбираются Scripts и обычные
root files; для Bin — исходные аксонные конфиги и root files. Все tree objects
передаются заранее, даже для исключённых sparse каталогов; посторонние Docs
не извлекаются. Шесть полных module snapshots читаются из SDK686 в новые
конечные packs и распаковываются в отдельные каталоги. Старые SDK, refs,
alternates и рабочие файлы не меняются. Git metadata не ссылается на старые
stores и не имеет remotes; shallow boundary фиксирует только локальную копию.

Сохраняются настоящая source_closure,полная namespace и SHA256 рабочих
файлов. Политика LF относится к новой копии; побайтное равенство с прежними
CRLF рабочими файлами не заявляется. Git heads и чистота проверяются явно.
Лимиты: OwnJob2GiB/16process/7200с,2GiB working source и2GiB временных
module packs; до копирования измеряются Git sizes всех восьми scope.
Свободно минимум7GiB наC и66GiB наE перед началом; после отдельных
module snapshots сохраняются минимум2GiB наC и64GiB наE.
Compiler/models запрещены. Это копия исходников исполнения,не новая сборка SDK.

## Первый full bound build

До compiler новый build-full-p7448.py проверяет accepted446/447,те же79
dependency records и9 compiler helpers,full execution prefix,реальную
копию с новым Root/Bin иsixlinks686. Полные35602 data bytes/Git OIDs,
closed436/434/432 иactual310 handoff читаются прежними квалифицированными
функциями. Исторический original411 остаётся неизменённым исходником.

Вызов материализации заменён явно на принятый447 с точными измерениями446:
218Tests373/1031P6/35642P7. ПапкаC:\Projects\axp7-<Bin12>-01 содержит
тот же полный корпус для будущих .15/.14/.8; source не более512MiB,
combined source/build не более1GiB. Прежние compiler/link/environment/
auxiliary lifecycle настройки сохраняются. Новая TU/EXE создаются один раз,
затем требуется listing16740+11 без выполнения test bodies.

Сервер подтвердил отсутствие всех original first411 source/owner/job/build/
admission namespaces перед подготовкой448. Поэтому используются именно
эти ещё не исполненные пространства,ожидаемые принятым artifact reader412.
Новый entry имеет имя448,producer Root/Bin фиксируются в descriptor.
Положительные роли называются436/434/432; старым410/375 успех не присваивается.

SDK owner/proof нельзя заранее включить SHA в тот же Bin: возникла бы
циклическая зависимость Root/Bin. Поэтому их поздняя привязка требует
естественного закрытия,той же пары producer Root/Bin,настоящего Job identity,
совпадения полной рабочей inventory и source closure. Все полученные refs
сохраняются до compiler и проверяются после. Отказ после готового codegen
сохраняет build result и не разрешает повтор компиляции.

Actual448 ещё не зарегистрирован. После SDK и первой сборки обязательны
artifact/runtime admission,control1+10,peer admission ивсе16740 scientificP7
с независимым чтением. P8 scientific matrix,independent444,интеграция,
чистая воспроизводимость и научный отчёт остаются в полном плане.

## SDK448-01 сохранён отрицательным до compiler

SourceRoot5a90c103/Bin06cd6518; все4 selected source scopes и9984 SDK tree/
root-file metadata objects приняты isolated receivers. DescriptorSDK6690B/
SHAe98bd95b6695a4c35a0f80ab23758ff68b7b0ea60b3044ee9357cc8042a1b675;
передача23файлов31056167B завершилась0;10 Python AST на.15.
TaskAX448-Prepare-P7-Execution-SDK-n15-01 зарегистрирован один раз,
worker13936/creation134413107712035350/exit134413107803324124,
process_error1/valid/allclosed/noforce9.1431607с. Полный source plan измерен
до записи: восемь snapshot scopes укладываются в2GiB. Root checkout создан,
Bin не начат, библиотеки/compiler/models не запускались и не менялись.

Причина: стандартный Git checkout создаёт пустой каталог root-level
сабмодуля Bin, тогда как independent_repo требовал полного отсутствия.
В02 разрешена только пустая настоящая директория внутри нового SDK,
который в начале worker обязан отсутствовать. Непустые и alias-каталоги
по-прежнему отвергаются. Original target5a90c103,owners/proofs остаются
неизменными;14compact receipts в Attempts/negative-p7-sdk448-evidence-01.

Новая source epoch02 использует отдельные SDK source/owner/job/output
и подготовленный first411-source-02. First411-owner/job/build/admission
по-прежнему ещё не исполнялись. Протоколыv2 не присваивают01 успеха и
не повторяют compiler или модель. Actual02 ещё не зарегистрирован.
## SDK448-02 отрицателен; полный cone ancestor set для03

Task02 завершён до compiler:worker2836/creation134413113402068945/
exit134413113624902603,process_error1/valid/allclosed/noforce22.304661с.
Root и выбранныйBin scope извлечены,но строгийstatus показал34 удалённых
файла в родительском Configs/SpikeSamples/StructTrain. Cone checkout требует
эти обычные parent files наряду с root files. Исходный пакет содержал все
6773+3211 tree/root objects,но не ancestor blobs,поэтому прежняя изолированная
проверка этого дополнительного набора была недостаточна. УспехSDK02 не заявлен.
Четырнадцать compact receipts в Attempts/negative-p7-sdk448-evidence-02.
ИсходныеRoot320446d6/owner/proof остаются неизменными.

03 включает обычные blob-файлы каждого родителя sparse scope в transport,
полностью проверяет их тип/наличие/digest в isolated receiver до передачи
и учитывает размеры в source plan. Новые SDK/source/owner/job/output03;
first411-source03 подготовлен отдельно,first owner/job/build ещё не запускались.
Рабочая чистота не ослабляется;посторонние каталоги,параметры,модели и
compiler принятых сборок не меняются. Actual03 пока не зарегистрирован.