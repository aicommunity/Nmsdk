# Потоковое чтение плотных научных трасс P8

Фактическая квалификация496:5404/FT134413756407140592→134413756432669433,
Jobcf458cb6-2cc4-433f-a0ba-5e2b7663f253, natural0/valid/allclosed/noforce
2.5660875с. Proof1126байт SHA74f9a966ff50750427cc7479df0fa94f916a68c7ea25f1b867c25932f4d76f07.
Все30001 ticks/450015 scalar полей настоящего train0 прочитаны;
source ticks11/428/469/511 и по4 terminal events каждого пути совпали
с сохранёнными native observations. Typed tree/receiver identities приняты,
независимый audit_axone_probe подтвердил valid_observation=true/trace_checked=true.
Все6 искажений отвергнуты,13raw11390байт технических records сохранены в
Attempts/p8-dense496-accepted. Первичные JSON/QCF/CSV в Git не включены.
Это принимает чтение этого реального окна; целый Train/Cal, Cal full-frame
comparison, другие размеры и scientific P8 этим не принимаются.
Исторический source-статус ниже сохранён для хронологии.

Подготовлен отдельный квалификатор реального замкнутого train0 из495.
Он работает в собственном Job2ГиБ/16процессов/1800с, до64МиБ новых выходов,
не запускает модель и не меняет первичные файлы. Проверяются все450015
значений, source/terminal events, typed model images и прежний независимый
audit_axone_probe по lossless soma projection. Полные отрицательные
наблюдения читаются диагностически через прежний probe_diagnostics,
без превращения их в положительные измерения. Шесть искажений настоящего
вывода проверяют roster/source ticks/stored SHA/raw SHA/truncation/event peak.
Квалификатор ещё не исполнялся. Это не проверка всего Train/Cal, не Cal
native-frame comparison и не квалификация всех размеров1..16.

Source496 добавляет независимый reader формата нового DenseWindow:
tick/time/source и по12 столбцов на каждого из1..16 получателей M4.
Сохраняются отдельные terminal4, soma4, LT input, receiver output,
LT-zone output и LT potential. Все величины потенциала — условные единицы.

Reader полностью исчерпывает AXQCF001 через прежний FramedArtifactReader:
проверяются каждый frame, stored/raw SHA и размеры, конечная строка,
ровно30001 последовательный tick при20000Гц, общий clock и все конечные
числа. Четыре фактических source onsets сопоставляются с исходными тиками.
Все terminal/receiver/LT-zone output events независимо восстанавливаются,
включая число волн, peak и right censoring. Отсутствие нужных терминальных
событий само по себе не отвергает полную трассу: это может быть валидным
отрицательным физическим результатом. Оно не подменяется положительным
packet preservation или классификацией.

При передаче сохранённых native frames каждого получателя сравниваются
все их soma/source/time/LT-output/LT-potential значения. Для managed Train
может быть записан отдельный lossless CSV projection time/stimulus/soma4
для прежнего независимого audit_axone_probe; полная all-recipient QCF остаётся
первичным источником. Локальный feedback поток и journal пока требуют
отдельного reader. Этот модуль не проверяет целиком Train/Cal протокол,
порядок изменений, экспорт, freeze, native ownership или scientific acceptance.

Исходник496 ещё не прошёл AST и квалификацию на настоящих данных.
Следующий шаг — проверить его на замкнутом реальном Train окне495 и
искажениях настоящего вывода, не повторяя модель. Общая495 пока работает:
проверенный Native4892/FT134413740863653511/JobTimeLearner-032222ab…
был жив11:13:29UTC, source-own17904/FT134413740624010379/Job6cf81661… .
Сохранены train0/train1 записи и начат train2; ни одно только наличие файла
не объявляется независимой научной приёмкой. Общий TrainCal/Test ещё не принят.
P7 остаётся отложенным; полная цель не меняется.
