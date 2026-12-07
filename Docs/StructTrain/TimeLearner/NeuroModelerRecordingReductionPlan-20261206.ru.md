# Сокращение объёма записей NeuroModeler

Постановка06.12.2026: после консолидации TimeLearner на Data4 сократить
хранение и запись данных, сохранив воспроизводимость и возможность заново
проверять выводы. Это отдельная техническая доработка, не изменение физики,
математической цели обучения или критериев научного результата.

## Основания и измеренные границы

Полная интервальная опись исследовательских каталогов Data4 содержит
15 115 827 entries, ошибок обхода0. До текущей дедупликации и публикации
новых пакетов она учитывала3 701 484 983 078 логических байт файлов.
Это не окончательный размер после консолидации и не объём уникальных
первичных данных. Ссылки на inode, рабочие копии, сборки и кэши учитываются
отдельно при итоговой оценке.

| Категория | Логический объём исходной описи | Ограничение интерпретации |
|---|---:|---|
| `.log` | 1 161 714 788 527 байт | Не включает glog с числовым последним суффиксом |
| `.json` | 525 145 560 802 байта;8 279 522 файла | Здесь и модели, и управляющие записи, и производные копии |
| `.xml` | 275 458 290 625 байт | Нельзя целиком объявить динамическими записями |
| `.csv` | 79 578 050 968 байт | Разные схемы и роли наблюдений |
| `.txt` | 78 337 939 957 байт | Требуется классификация содержимого |

Реальный полный исторический Branch case `W04_BR480_N0_PSIoff_20261016T145214Z_1363354_3839e416_work`:
23 890 333 651 исходный байт,16 файлов,15 уникальных содержимых;
742 002 096 байт XZ. Сжатие примерно32,2 раза. Все исходные bytes
проверены конвертором, затем весь case восстановлен штатным production
reader из объектов центрального архива Data4:16/16 member digests совпали.
Заново рассчитывать модель для этой проверки не требовалось.

Отдельно восстановлен комплект рабочих документов:19 210 файлов,
3 353 397 031 исходный байт; проверены167 DOCX, ZIP integrity,
`word/document.xml` и имеющиеся `word/comments.xml`. Исходные документы
и комментарии не редактировались. Это проверка транспортного формата,
а не новая проверка научной валидности опытов.

Коэффициент32,2 нельзя автоматически распространять на все файлы:
PNG, существующие XZ, Git packs и разные виды модели сжимаются иначе.

Проверка07.12 охватывает5 623 опубликованных непустых деревьев шести
исполнителей:878 658 098 777 логических исходных байт представлены
56 708 369 052 байтами уникальных XZ, около15,49 раза. В этот корпус
входят также код, рабочие копии и уже сжатые файлы; это измерение всего
перенесённого корпуса, не коэффициент будущего binary trace writer.
Логические исходные копии не объявляются уникальными, а разность этих
двух сумм — физически освобождённым местом: часть исходников сохранена.
Текущая физическая ведомость, каталоги и квитанции восстановления приведены
[отдельно](Data4ConsolidationFinal-20261207.ru.md). Существующий конвертор
уже решает хранение старых bytes; сокращение объёма в момент расчёта
требует последующих этапов R1–R4 ниже.

## Подтверждённые места формирования данных

Проверять исходную реализацию на согласованной принятой базе TimeLearner:
Root `a95fc8dd454430f11aa8b19dce7ff80911bbca24`, PulseLib
`48bfa11879afeca5c9381e77efbeb2d5236b606b`, Rdk
`33e9b664306b49ad93d2fd7886c249f1026407fa`, Rdk-BasicLib
`2927cad5a7456b301217b7abb228f12c9a359ea9`.

1. PulseLib `Core/NNeuronTimeLearnerBranch.cpp`,
   `AppendTrainingDynamicsSample`: подробная строка на каждом разрешённом
   тике, `precision(17)`, возможен полный `component_state`, открытие
   `ofstream` в append для каждого вызова. В этой версии defaults:
   `DynamicsLogEvery=1`, `DynamicsLogComponentState=true`; запись также
   обусловлена EnableDebug/IterationActive/Head. Не приписывать этот
   конкретный подробный writer всему Classic без отдельной проверки.
2. Classic `Core/NNeuronTimeLearner.cpp`: audit и многочисленные
   специализированные PostTune/debug writers с отдельными файлами.
   Их нужно включить в инвентаризацию sinks и политик записи.
3. Root `App/NeuroModelerConsole/TimeLearnerProbeEvidenceWriter.h`:
   строковый CSV на каждый sample с фактическим временем, stimulus и
   произвольным числом каналов; форматирование double с precision17.
   Полнота наблюдения приходит отдельным событием и не равна EOF файла.
4. Rdk-BasicLib `Core/UStatistic.h/.cpp`, `UStatisticMatrix<double>` /
   `UStatisticDoubleMatrix`: текстовые строки/столбцы, flush/close/reopen
   при сохранении samples. Существующий SaveMode0/1 выбирает раскладку
   текста, а не двоичный формат. AverageMode — отдельная семантика.
5. PulseLib `Core/TimeLearner/ModelArchive.cpp`: сериализация модели,
   native XML, identity, storage и caches. Большую модель исследовать по
   фактическим повторениям; размер JSON сам по себе не доказывает,
   какой из этих слоёв является главной причиной.
6. Rdk `Core/Application/UApplication.cpp`, SaveProject/History.xml —
   история сохранений проекта. Не смешивать её с покадровой trace-записью.
   Rdk-BasicLib `Core/UFileIO.cpp` BinFlag также не является готовым
   форматом числовых временных рядов.

## Этап R0. Немедленная экономия существующих результатов

Уже реализован `Scripts/StructTrain/TimeLearner/tree_primary_bundle.py`.
Он использует существующий production wire `compact_native_primary/schema2`:
XZ/LZMA2 с dictionary8МиБ, полные контрольные суммы, ссылки на совпадающее
содержимое внутри контейнера. Нет прореживания, изменения точности,
усреднения или повторного научного расчёта.

```text
collect explicit closed source roots
capture complete regular-file/link namespace
hash original file bytes
build compressed container with exact content references
stream-verify every expanded member
verify unchanged source namespace and bytes
publish container and inventories to Data4
restore through production reader and compare member hashes
register original path -> package/member mapping
only then retire a redundant copy or derived restoration cache
```

CLI:

```text
python -B -m Scripts.StructTrain.TimeLearner.tree_primary_bundle roots.json output
python -B -m Scripts.StructTrain.TimeLearner.tree_primary_bundle --allow-internal-file-aliases roots.json output
python -B -m Scripts.StructTrain.TimeLearner.tree_primary_bundle --restore output/result.json restored
```

`roots.json` — явное соответствие label -> absolute source directory.
Внешние/directory links, reparse/special files не пропускать молча.
Сохранённые внутренние file aliases можно отдельно восстановить с
`--restore-links`; абсолютные старые targets переводятся внутрь нового
дерева. Полные исходные bytes, CRLF, NaN/Inf, числовые лексемы и timestamps
внутри файлов остаются доступными. Старые Git commits не менять.

Дополнительно: exact-hash дедупликация закрытых неизменяемых копий с
сохранением имён, атомарным linking и журналом. Общие inode read-only;
для будущего редактирования нужна независимая материализация. Одинаковый
размер, sampled hash и детерминированность алгоритма не заменяют полный SHA.

Приёмка R0: Classic/Branch и исторический большой case восстанавливаются
production reader; повреждение контейнера/индекса, пропуск member,
неподдержанный link дают явный отказ. Происхождение сохраняет hash исходных
bytes, независимо от hash нового контейнера. Уже реализованный конвертор
не объявлять реализованным новым двоичным writer NeuroModeler.

## Этап R1. Единая политика и ограничение состава записи

Компоненты: оба learner, ProbeEvidenceWriter, TrainingJob/TransportJob,
UStatistic, конфиги нового runner и RunManifest.

- Сначала составить конечный список фактически действующих sinks:
  файл, владелец, триггер записи, схема, потребители, измеренный поток байт.
- Разделить ModelSpec/storage, обученное состояние, события контроллера,
  полную временную trace и подробный component snapshot. Не повторять
  неизменяемые параметры структуры в каждой строке физической динамики.
- Полные параметры хранить один раз на model revision; edits и события —
  при фактическом изменении. Не убирать start/end snapshots, необходимые
  действующим аудиторам физики, reset и переноса.
- Обязательная trace для визуального/численного анализа: фактическое
  время, все необходимые Soma.SumPotential, фактические input/LT events,
  LT decision/output/threshold, validity и интервалы наблюдения.
  Число каналов не ограничивать четырьмя. Это не добавляет LTMembrane.
- Подробный покадровый component state включать адресной диагностической
  политикой с явным byte/time budget. Отсутствие такой диагностики не
  должно запрещать сохранение обязательных исходных наблюдений.
- Старые конфиги сохраняют legacy-политику. Новая политика явно записана
  в manifest; параметры no-op не выдавать за действующее ограничение.
- Не применять усреднение, обрезание хвостов, смену dt и прореживание
  как скрытый способ уменьшить данные.

Приёмка R1: фиксированный model-time/candidate budget даёт ту же
последовательность решений, событий, peaks и классификацию. Отдельно
измерить wall time: меньшие IO-издержки могут изменить исход поиска,
ограниченного wall budget; такой эффект не выдавать за изменение физики.

## Этап R2. Буферизованный chunk writer без смены математики

Сначала выделить общий trace-sink интерфейс на подходящем существующем
уровне Rdk/BasicLib. Learner не должен зависеть от Console. Legacy text
sink и новый sink используют одни capture points; расчёт детей и scheduler
не меняются. Точные места общей регистрации согласовать с существующим
Rdk file/service API до введения нового singleton или глобального объекта.

Предлагаемые новые файлы: общий TraceSink/TraceSchema в Rdk либо существующем
слое IO, `UStatisticTraceSink` в Rdk-BasicLib, адаптер ProbeEvidenceWriter
в Console и `TraceSink`-адаптеры TimeLearner. Не дублировать writer отдельно
в Classic, Branch и Console. Build/Calculate/Reset продолжают возвращать
true; ошибки записи передаются отдельным recording status/diagnostic.

Новый `RecordingFormat` отделён от прежнего SaveMode. Первая версия:
поток ограниченных chunks, числовые значения IEEE754 binary64, явный
endianness, длины и schema version. Использовать проверенный lossless codec;
сначала допустим имеющийся XZ/LZMA2. Наличие Python lzma не доказывает
доступность C++ dependency: Linux/Windows dependency и CMake проверить
отдельно, без смены библиотек живого runtime.

```text
begin run -> write schema/channel dictionary/model revision
on native sample -> append actual time and values to bounded buffer
on actual input/spike/edit -> append typed event with actual timestamp
when byte/row bound reached -> encode chunk, checksum, write, index
on closed observation -> flush and record complete/censored + reason
on controlled run close -> flush final chunk and write terminal status
```

Начальные инженерные ограничения для проверки: около1МиБ несжатых данных
на chunk, не более8МиБ дополнительного буфера одного sink помимо codec;
общий предел памяти всех sinks объявлен в job. Эти значения не являются
физическими допусками и уточняются измерением больших channel arrays.
Первая реализация синхронная, с ограниченной памятью и без очереди,
которая может бесконтрольно расти при медленном SMB.

Header содержит имена/единицы каналов, rest convention, source/model
identity и schema. Chunk содержит seqno, trial/revision, row count,
payload length, codec и checksum. Периодическое время можно заменить
tick/f только после доказанного побитового равенства фактическим timestamps;
иначе хранить исходные double timestamps. Сохранять NaN/Inf и signed zero.
Разности double с последующим сложением не считать lossless-кодированием.

Reset физической пробы не обнуляет ID всего запуска и не перезаписывает
старый файл. BeginRun/BeginTrial/EndObservation имеют явных владельцев.
Build не уничтожает обученную структуру; file IO не вызывает Calculate
дочернего компонента. Ошибка IO приводит к recording_invalid и штатной
контролируемой остановке/отказу публикации; файл с EOF не становится complete.

Приёмка R2: truncated/missing/reordered chunks, bad checksum, I/O failure,
полный диск, cancellation, повторный Reset, произвольная размерность,
2000/20000Гц, Classic/Branch, все состояния complete/censored. Частичный
корректный префикс допускает диагностическое чтение с явным статусом;
положительный научный verdict по неполному окну запрещён.

## Этап R3. Потребители, модели и накопление мелких файлов

Python: один iterator/chunk reader, затем адаптеры observation/schema,
строгий scorer и waveform/report builders. Не писать отдельный парсер
нового wire в каждом анализаторе. CSV export остаётся явным адаптером
совместимости с сохранением времени, размерности, validity и меток.

Модели: `ModelArchive.cpp` и Python state/transport/export readers должны
хранить неизменяемый профиль и идентичные frozen before/after состояния
по одному hash с refs. Сначала измерить повторение native XML, identity,
private images и caches; затем факторизовать подтверждённые повторения.
Проверять roundtrip несимметричной/heterogeneous модели, связи, отдельные
синапсы, обученные Rs/C, LTZone и storage physics. Не сокращать модель до
вектора длин или parent defaults.

Миллионы малых файлов управляющих результатов: закрытый пакет с индексом
логических путей, status и checksums. Индивидуальные task manifests и
необходимые текущие указатели остаются малыми; производные отчёты — кэшем.
Уникальные исходные observations и scientific/provenance статусы сохраняются.

Приёмка R3: один и тот же корпус, прочитанный из legacy и нового контейнера,
даёт идентичные необходимые ряды, spike events, counters, FP/FN/TP/TN,
валидность и графики с читаемым масштабом. Допуск обучения относится к
максимуму закреплённого импульса; оценку распознавания не подменять им.

## Этап R4. Миграция и конечные проверки

1. Поддержать legacy readers и raw-byte архив R0. Не переинтерпретировать
   неизвестный текстовый диалект как универсальный CSV/XML.
2. Новый columnar/binary конвертор разбирать только известную схему;
   на NaN/Inf, повреждённых токенах, дублирующихся ID, неизвестных единицах
   и censored data сохранять исходную семантику либо явно отказывать.
3. Числовой новый контейнер не заменяет оригинальные лексемы для provenance:
   исходные bytes остаются в R0-архиве. Новый wire имеет собственный hash.
4. На полных реальных Classic/Branch/историческом корпусах проверить весь
   путь: producer/converter -> Data4 -> restore/reader -> scorer -> plots.
5. A/B измерить samples/sec, CPU, peak RSS, write/read bytes, размер,
   recovery и число файлов. Объявить достигнутые коэффициенты отдельно
   по видам данных. Заранее не обещать32 раза для всех категорий.
6. Включать новый writer по умолчанию только после этих проверок;
   текущие runtime, исторические модели и Git commits не переписывать.

Конечный результат этой доработки — bounded recording, восстановимые
данные и одинаковая научная интерпретация; улучшение разделимости
нейронной модели не является условием её приёмки.
