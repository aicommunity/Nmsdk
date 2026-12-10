# Продолжение P8 после отказа регистрации закрытия reader200

Исходный484 остаётся complete=false. Все четыре Native25/50/100/200 и их
архивы сохраняются; они не запускаются повторно. Readers25/50/100 также
переиспользуются по действительным natural-closed результатам. Для200
нужны проверка закрытия старого Job и отдельный reader сохранённого Native.
Единственный новый Native относится к ещё не начатому пакету480.

## Контракт Windows и управляющий адаптер

В _Windows.pids замороженного SDK успешный ответ с present<assigned сразу
отклоняется как incomplete_windows_job_membership. Microsoft для
[JOBOBJECT_BASIC_PROCESS_ID_LIST](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_process_id_list)
предписывает увеличить буфер при неполном списке. Подготовлен отдельный
bounded_windows_job_membership: размеры16/64/256, до четырёх раундов и
одной секунды ожидания. Возвращается только полный список present==assigned;
исчерпание попыток и другие ошибки не заменяются пустым массивом.

Адаптер назначается только экземпляру api нового outer OwnedWorker.
Файлы SDK686, класс _Windows и backend реального Native не меняются.
Два адресных контрактных контроля проверяют увеличение буфера при
неполном успешном ответе и отказ при исчерпании попыток; дополнительно
должен закрыться настоящий инертный Python Job без Native/модели.

## Старое неизвестное закрытие

Из Interactive Task User проверяются точные request/identity/result
старого12036/FT134413625849542662/Job37570f60 и kill-on-close без breakaway.
Проверяется единственный подходящий пользовательский сеанс и одинаковый
registrar с LogonType3. Затем открывается только указанное имя Job:
требуется kernel-empty либо ERROR_FILE_NOT_FOUND в этом контексте.
Иная ошибка или оставшиеся процессы запрещают продолжение.

Сессионная область Local документирована в
[Kernel object namespaces](https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces).
Срок существования Job и kill-on-close описаны в
[Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects).
Новый протокол свидетельствует только о закрытии после исходного terminal
result. Он не меняет invalid_or_incomplete старого owner на natural success
и не устанавливает недоказанную причину неполного Win32 ответа.

## Сохранение и продолжение

Новый owner — p8-native485-owner-01. Четыре исходных case JSON копируются
побайтово туда; исходный namespace484 не дополняется и не переписывается.
Все четыре Native архива повторно проверяются, по трём принятым readers
проверяются исходные Job/entry/arguments и связанные файлы. Reader200
исполняется отдельно только по старому Native, в namespace reading-02.

Перед единственным новым Native480 проверяется отсутствие прежних output,
claim и job. Используются неизменённые функции484 и тот же принятый runtime.
Сохраняются source/protocol485 и его адаптер вместе с новым Native архивом.
Чтение480 и шесть отрицательных контролей по копиям actual данных завершают
совместную матрицу400 панелей/1920 запросов. Источник сигнала, библиотечная
физика и входы не меняются; это по-прежнему инженерная проверка декодера,
не научное обучение нескольких получателей.

Пределы остаются прежними: reader2ГиБ/16/1800с, новый case4ГиБ/32/8400с,
внутренний Native2ГиБ/16/300с, seal2ГиБ/16/1800с. Инспектор1ГиБ/8/180с,
его инертная проба256МиБ/4/30с. Все действия только .15; тяжёлые данные .15E.
Компиляция, повтор Native4, старые27/6 и P7 не выполняются.

На момент объявления485 ещё не квалифицирован и не запущен. После него
остаются весь scientific case manifest/реальные Train/Cal/Test/сценарии P8,
интеграция, чистое воспроизведение и научный отчёт. P7 остаётся отложенным.

## Фактическая приёмка продолжения485

Source440ca6077010bbbe1132982754bc41671a0eb37c /
Bin7936d2b1aaa4bcdfa9d8c894f131b3ce6b618a4c опубликованы и доставлены
конечными Git packs; isolated verification, server AST2 и registrar
ValidateOnly приняты. AX485-P8-Retained-Native-Continuation-n15-01
зарегистрирован один раз.

Инспекция1292/FT134413638614881469 прошла natural0/allclosed. В единственном
User Interactive сеансе1 старый Job37570f60 уже отсутствовал: Kernel closure
named_job_destroyed_in_interactive_task_session. Ни один процесс не завершался.
Все четыре Native архива повторно проверены. Proof1590 байт / SHA256
f697c1063a365cf704cd4cd42b5e18271b0553724dc6985eb85d58e9d8668406.
Два query contract controls и настоящий inert Job13556 прошли; новая
instance-only логика не меняла native backend или замороженные SDK.

Отдельный reader200-02 worker11548/FT134413638704679657 закрылся
natural0/valid/allclosed; его80/384 результат1250 байт имеет тот же SHA256
092760c3291392dd80f010b127e43089fa1a82d359f442308e0144bcce5728fa,
что и содержательная часть прежнего reader. Прежний invalid owner остаётся
неизменным; закрытие после terminal и новый natural owner записаны отдельно.

Единственный новый Native480 worker6884/FT134413638774828826,
Job Local\AxoneWorker-56755a4e-10a0-476c-a2ff-618c335f34cf завершился0/valid/
allclosed. Его данные запечатаны и quantity settled. Отдельный reader17144/
FT134413639094102680 прошёл80/384. Native25/50/100/200 и три принятых
reader25/50/100 не исполнялись повторно.

Шесть отрицательных контролей по копиям actual Native25 пройдены: ISI bit,
tick, receiver target, primary projection, cold ordinal, missing completion.
Каждый отклонён соответствующей проверкой reader. Original decoded bytes
не изменились; Model/Native не повторялись. Worker2980/
FT134413639168289382 закрылся0/valid/allclosed, proof2708 байт / SHA256
d6c2d1ab1d57008b5dc34a40da701480c35127d1904dcf693a98777a2bfdc511.

Итоговый owner complete=true/finished=true/reader_qualification_complete=true:
все400 панелей/1920 запросов приняты;13180 байт / SHA256
a595e059cd6b2a605dfe79f48da5e8f987d242a895ec4e80dad3eed29aee55f7.
129 компактных первичных файлов138912 байт и manifest переданы с .15,
SHA/размеры проверены, сохранены в
[пакете приёмки](Attempts/p8-historical-native-mapping485-accepted/manifest.json).
Тяжёлые decoded JSONL/изменённые отрицательные копии остаются .15E вне Git.

Это завершает инженерную стыковку всех исторических входов с decoder и
независимым reader, включая пять длительностей и1/2/4/8/16 получателей.
Научная нейронная модель не создавалась, реальный Cal/freeze не заявлен.
Все научные сценарии P8, scientific case manifest/исполнитель Train/Cal/Test,
интеграция, чистое воспроизведение и отчёт остаются открытыми.
