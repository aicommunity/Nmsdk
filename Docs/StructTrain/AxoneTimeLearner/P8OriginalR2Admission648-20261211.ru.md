# P8: проверка исходных допусков R2, этап648

11.12.2026. На .15 выполнена ограниченная проверка модуля p8_original_r2_admission.py на двух действительных конфигах647 (seq/roundrobin). Производитель Root6558cdb4d016f92c0849961343a6a2b06f7000fb, Bin61fde046c23a3f576a8d8ce7ba220d64f55d7744.

Прочитаны точные Git-конфиги и исходные admissions647. Успешный путь принят; 17 отрицательных контролей отвергнуты: лимиты времени/памяти, пул/объём резерва, физический key, расписание, узел, уже употреблённый claim, retry/Test, reader context, producer, изменённые байты, дублирование/неполнота пары.

Owned Job Local\AxoneWorker-fd67d355-0feb-4ab0-b6fb-0287f9078850 закрылся естественно: code0, all_processes_closed=true, validity=valid, 1.239с; FILETIME134414942269184398→134414942281410224. Native/claims/reservations не создавались. Raw proof/owner: Attempts/p8-admission648; внешняя копия .15 E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-original-R2-admission648-qualification-01.

Это проверка входной границы, не полный допуск production dispatcher. До запуска обязательны проверка неизменного runtime, актуального allocation и ticket bytes, receiver/context646, actual owned aggregate и ресурсные guards; создание/квалификация диспетчера остаётся следующим шагом. Резервы647 не повторять. Предыдущие Native не изменены. Полные P8/P7 и цель остаются открытыми.