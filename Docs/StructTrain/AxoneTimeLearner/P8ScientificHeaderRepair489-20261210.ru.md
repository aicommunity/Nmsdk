# Исправление зависимости общего заголовка научного P8

Первый compiler487 вернул2 на отсутствующей декларации
AxoneArborReadoutResult в AxoneP8ScientificFiles.h. Остальные перечисленные
ошибки JointJson следуют из неё. В новый общий header добавлен прямой
include AxoneArborReadout.h. Старый source scope487 и его результаты
остаются неизменными. Успешные новые OBJ/EXE487 отсутствуют; evaluation TU
первой попыткой ещё не компилировалась. Принятые94 объекта442 не повторяются.

Новая489 — отдельная публикация, source directory, Job и output. Контроллер
можно заранее поставить в очередь: он не вызывает compiler до проверки
настоящего полного закрытия предыдущего Job. Проверяются pid17376,
creation FILETIME134413679027799105, GUID14f56f34-67b9-4b57-b965-7cd216454435,
согласие request/owned-process/result, exit FILETIME и all_processes_closed.
Неизвестное закрытие или просрочка ожидания запрещают новую компиляцию.
Отсутствие PID и возраст процесса не являются положительным свидетельством.

После закрытия отдельно проверяются исходный negative verification,
returncode2, точные SHA143-байтового compile result и16966-байтового журнала,
неизменность семи исходных файлов487, отсутствие успешных object/EXE records.
Эти сведения сохраняются в новом previous487-closed-negative.json. Отказ487
не повышается до успеха; процессы старой/чужих задач489 не завершает.

Далее компилируются обе TU, включающие изменённый общий header: это
исправленная после compiler error TrainCal и прежде не начатая Evaluation.
Перенос94 старых objects,647 исходных файлов,96 link objects и три новых
ID сохраняются. Ресурсы6ГиБ/16/7200с включают ожидание; предельное ожидание
старого closure3600с. Actual resource admission повторно выполняется перед
новым compiler. Замороженные SDK, cache и compiler helpers не меняются.

489 пока не скомпилирована и не квалифицирована. Тела тестов, модели,
Train/Cal/Test и P7 этим заданием не выполняются. После успешного codegen
обязательны отдельная проверка runtime, Native конструктора, реальный
scientific admission/claim/resources, исполнение и независимый reader.
Все остальные сценарии P8, полная P7 и финальные требования остаются.

В эту дочернюю ветку через no-ff включены только исходная квалификация488,
её16/16 tests, девять source configs и server Git transport proof. Она не
объявляет новый C++ проверенным. До самостоятельной приёмки исправления
этот код не объединяется с принятой рабочей базой484.

## Закрытие487 и фактическое начало489

Оригинальный487 завершился process_error/return1 при validity=valid,
all_processes_closed=true, descendants_terminated=false; wall926.058438с.
Его worker17376 имеет creation FILETIME134413679027799105 и exit
FILETIME134413688288293007. Отрицательный proof1291B/SHA256
32adb4ee08262a29b7518bed85d4f4ef1b59ec5724e51a686019564d796280c8
сохраняет compile2, без новой OBJ/EXE. Это ошибка исходника, не научный
отрицательный исход обучения. Старые источники и результат не менялись.

Source182ed352f7e3bf4a6764ad2e2c42d67e11a8364e /
Bin29ca9beb27b641f6f082021fe075a08cf4035f94 опубликованы, source packet
прошёл isolated verification, server AST2 и registrar ValidateOnly.
AX489-P8-Scientific-Header-Repair-n15-01 зарегистрирован один раз.
489 проверил точный closed negative487 и сохранил1038-байтовый
previous487-closed-negative.json до compiler.

На9:53:08.1233540UTC worker4832/FT134413696924842209 подтверждён живым
через настоящий .NET process handle. Оба новых compile вернули0; сохранены
две OBJ records:808B/SHAa16e97869b1ee875e800f9e365370347dd53cfbd0f68acc46fa6fe0504720ae3
и811B/SHA415ed49e06beff85d79eec3ed50b96f14f55cb29c7532667162e510872ee19c3.
Линковка и целый build Job на этом срезе ещё не приняты. Успешные объекты
не перекомпилировать ради исправления последующих метаданных.

28 компактных первичных файлов456233B (исходный отказ487 и текущий срез489)
с manifest сохранены в
[пакете свидетельств](Attempts/p8-negative487-and489-activation/manifest.json).
SCP SHA/размеры проверены; бинарные OBJ/EXE и исходный compiler environment
в Git не включены. Это не фактическое Train/Cal/Test и не приёмка runtime.
