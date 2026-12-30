# U05.13. Последовательные пробы и запас потенциала

[Протокол](Protocol.md) продолжает [U05.12](../Deadline/README.md). Первая часть повторно использует измеренные траектории. Во второй части заново запускается модель PulseLib с двумя активными сегментами. Выбор конструкций и порогов полностью заканчивается до предъявления трёх новых изменений входа.

## Компоненты и программы

В PulseLib добавлены два отдельных компонента, описанные в `Docs/UnifiedLearning.ru.md`. Цели CMake исключены из обычной сборки. Обе программы вызываются на сервере.

| Файл | Назначение |
|---|---|
| `queries.cpp` | Проверка NRelayProbeLearner, запросы первого разряда по одному и воспроизведение роста по фактическим измерениям |
| `check_queries.py` | Независимый перебор допустимых сдвигов, проверка всех префиксов, затрат, карт групп и возврата режима |
| `bounds.py` | Дополнительная оценка нижней границы числа запросов после проверки решений |
| `margin.cpp` | Измерения на активной модели, настройка порога, пошаговый поиск NJointMarginLearner, отдельный запуск контроля |
| `check_margin.py` | Проверка каждого входа, активных сегментов, потенциала, порогов, выбора, возврата правок и рабочих ответов |
| `maps13.py` | Карты первых разрядов на полной сетке для трёх вариантов и семи условий |
| `compare.py` | Повторный подсчёт ошибок по массивам, прямое построение масок квадратов, сверка углов, пиков и парных различий |
| `transfer.py` | Дополнительная проверка различимости после активного сегмента по фактическим временам положительных фронтов |
| `evidence.py` | Проверка комплектности и перечитывание каждого файла в архиве |

## Подготовка

Выполнять на M40 и user-X99 в новом каталоге `U05-13` рядом с каталогами прежних серий. Воспроизведение требует файлов U05.09 и U05.12 в исходном расположении. Для сравнения нужны Python 3.10 или новее, NumPy и SciPy. Все примеры ниже используют Bash. На обоих серверах задать `here` как абсолютный путь к данному каталогу Adaptive из репозитория. Переводы строк исходников — LF.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir protocol logs tools work
date -u >logs/prep.utc
cp "$here/Protocol.md" protocol/
cp "$here/evidence.py" tools/
```

На M40 в `src` разместить дерево исходников с зависимостями предыдущего запуска и файлами данной ревизии. В исходной серии зависимости предварительно собраны целью RelayDeadline. Воспользоваться прежней конфигурацией с отдельными каталогами исходников, сборки и запуска. Проверить пути в ней.

```bash
mkdir -p logs/tmp runtime/Release
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-12@U05-13@g' "../U05-12/$f" >"$f"
done
cp "$here/run.sh" tools/
sha256sum ../U05-12/{U05-12-native.tar.gz,pre.sha256,work/series12/trace.sha256} ../U05-09/work/series09/trace.sha256 >logs/previous.sha256
(cd ../U05-09/work/series09 && sha256sum --quiet -c trace.sha256)
bash tools/build.sh build01 Test_PulseLib_RelayDeadline
```

На user-X99 оставить не менее 32 ГиБ свободными сверх ожидаемого расхода с запасом. Используются уравнения, процедуры чтения и конфигурация наборов из U05.12. Рабочие выходы создаются в U05-13.

```bash
test "$(df -BG --output=avail .|tail -1|tr -dc 0-9)" -ge 38
mkdir work/series13
cp "$here"/*.py tools/
sha256sum ../U05-12/{U05-12-comparison.tar.gz,pre.sha256,work/series12/trace.sha256,work/series12/deadlines.csv,work/series12/maps.json,work/series12/grid.npz} ../U05-12/tools/*.py ../U05-09/work/series09.sha256 >logs/previous.sha256
(cd ../U05-09/work/series09 && sha256sum --quiet -c ../series09.sha256)
sha256sum tools/{check_margin,check_queries,maps13}.py >logs/source.sha256
sha256sum tools/{evidence,compare}.py >logs/checks.sha256
```

На обоих узлах до начала расчётов сопоставить суммы прежних архивов с реестром, зафиксировать протокол и проверить совпадение его суммы.

```bash
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
sha256sum --quiet -c pre.sha256 logs/previous.sha256
(cd ../U05-12/work/series12 && sha256sum --quiet -c trace.sha256)
```

## Выбор числа проб

На M40 выполнить обе проверки компонентов и запустить последовательный опрос.

```bash
sha256sum src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/Adaptive/{Protocol.md,margin.cpp,queries.cpp},Unified/U05/WidthExperiment.h} src/Libraries/Nmsdk-PulseLib/Core/{NJointMarginLearner.h,NRelayProbeLearner.h,NRelayDeadlineLearner.h,NToleranceThresholdLearner.h} >logs/source.sha256
bash tools/build.sh build02 Test_PulseLib_RelayProbe Test_PulseLib_JointMargin
for target in RelayProbe JointMargin;do runtime/Release/Test_PulseLib_$target --self-test; done | tee logs/contracts.log
sha256sum --quiet -c pre.sha256 logs/source.sha256 logs/previous.sha256
sha256sum tools/{run,build}.sh runtime/Release/{Test_PulseLib_RelayProbe,Test_PulseLib_JointMargin,NeuroModelerConsole.ini} >logs/active.sha256
date -u >logs/queries.start
runtime/Release/Test_PulseLib_RelayProbe ../U05-09/work/series09 ../U05-12/work/series12 work/queries.tsv >logs/queries.log 2>&1 || { cat logs/queries.log;exit 1; }
sha256sum work/queries.tsv >work/queries.sha256
wc -l work/queries.tsv
date -u >logs/queries.end;cat logs/queries.log
```

На user-X99 перенести `work/queries.tsv` и `work/queries.sha256`, затем выполнить следующие команды.

```bash
sha256sum --quiet -c pre.sha256 logs/source.sha256 logs/previous.sha256 work/queries.sha256
test "$(df -BG --output=avail .|tail -1|tr -dc 0-9)" -ge 38
date -u > logs/queries.start
nice -n 8 python3 tools/check_queries.py work/queries.tsv work/check_queries.json >logs/queries.log 2>&1 || { tail -14 logs/queries.log;exit 1; }
date -u >logs/queries.end
tail -c 850 logs/queries.log
sha256sum tools/bounds.py work/check_queries.json >logs/post.sha256
python3 tools/bounds.py | tee logs/bounds.log
```

В `queries.tsv` поле n показывает число запросов, slack — верхнюю границу при остановке, h — выбранный сдвиг. Поле repr указывает измеренную траекторию. В `check_queries.json` раздел range объединяет 101 срок от 540 до 640, wide соответствует такту 1020. В коде PN буква P означает оценку без отступа, G — с отступом два такта. Вторая буква N или M задаёт первоочередное сокращение числа основных предъявлений или правок. Показатель full_total учитывает пять проб в каждом случае. Показатель gate_total исключает запросы при совпадении решений до опроса. Показатель total учитывает также досрочную остановку.

Дополнительная оценка в `bounds.json` сделана после проверки решений. Когда окончательный сдвиг больше минимального, для точного совпадения при произвольном ещё неизвестном ответе нужны все пять проб. Любая непрочитанная проба могла дать молчание. Если исходный выбор зависел от запаса, а окончательный сдвиг минимален, нужна хотя бы одна проба. Оценка допускает, что решающая проба могла оказаться первой. Порядок предъявлений при обучении оставлен прежним.

## Выбор порога и структуры

На M40 выполнить `bash tools/run.sh train 12 >logs/train.log 2>&1`. При выполнении этой части используются входы U05.12. Из `work/series13` перенести на user-X99 перечень `train.sha256` и все указанные в нём файлы с теми же путями. В данной серии передача шла пятью частями с дополнительными перечнями. Достаточна и одна полная передача. На user-X99 проверить все измерения и выборы до предъявления контроля.

```bash
export PYTHONPATH=../U05-12/tools
(cd work/series13 && sha256sum --quiet -c train.sha256)
sha256sum --quiet -c logs/source.sha256 logs/post.sha256
date -u >logs/train_checked.log
nice -n 8 python3 tools/check_margin.py work/series13 train >>logs/train_checked.log 2>&1
date -u >>logs/train_checked.log
echo MARGIN_TRAIN_CHECKED >>logs/train_checked.log
```

Только при успешной проверке перенести `logs/train_checked.log` на M40. На обоих узлах выполнить `sha256sum logs/train_checked.log work/series13/train.sha256 >logs/locked.sha256` и убедиться в совпадении контрольных сумм `logs/locked.sha256`.

В каталоге каждого перехода `arms.tsv` задаёт номер выбранной конструкции и порог. K — исходный A00 с K2, R — те же пути после расширенной калибровки, J — совместная перестройка с той же расширенной калибровкой. В `steps.tsv` поле best хранит решение с учётом текущей оценки, edits — число правок до её получения. Последняя строка `last.tsv` указывает выбранный шаг и все правки с учётом возврата. Значение −1 в первом поле означает отказ от всех конструкций. Тогда восстановлены начальные длины, рабочий порог кодируется единицей. Записи в каталогах S00…S05 сделаны из состояния покоя с отключёнными разрядами. Каждая строка задаёт имя входа, такт, два исходных уровня, два выхода активных сегментов, потенциал и выход нейрона.

## Проверка переноса

На M40 выполнить `bash tools/run.sh test 12 >logs/test.log 2>&1`. Сохранить исходные перечни и все выборы. Передать на user-X99 `work/series13/test.sha256` с файлами по перечню. На user-X99 выполнить следующие команды.

```bash
export PYTHONPATH=../U05-12/tools
sha256sum --quiet -c logs/locked.sha256 logs/source.sha256 logs/checks.sha256
(cd work/series13 && sha256sum --quiet -c train.sha256 test.sha256)
nice -n 8 python3 tools/check_margin.py work/series13 test >logs/test_checked.log 2>&1
nice -n 8 python3 tools/maps13.py work/series13 --workers 4 >logs/maps.log 2>&1
nice -n 8 python3 tools/compare.py >logs/compare.log 2>&1
nice -n 8 python3 tools/transfer.py >logs/transfer.log 2>&1
```

Код 02 обозначает задержку третьего импульса на два такта только на линии 73. Аналогично читаются 00, 10, 01, 20 и 11. В режиме back восстановлены прежние F и порог при выбранных путях. Поле tick в `first.tsv` относится к отдельному нейрону на своём угле. Значение 1600 означает отсутствие разряда. Для `grid13.npz` оси одного перехода соответствуют списку scenarios из `maps13.json`, x − 41 и y − 81. В `compare.json` поле corrected учитывает обязательные ответы, восстановленные относительно R, introduced — новые нарушения. Счётчики earlier и delayed относятся к входам, на которых обе схемы успели в окно.

Файлы `train.json`, `test.json` и `maps13.json` содержат отдельные данные для каждого перехода и сводки. При проверке потенциала по уравнениям без обратного действия выходного разряда сравнение выполняется до первого пересечения порога включительно. Логика выхода проверяется по измеренному потенциалу во всей записи. Пики в контрольных таблицах получены расчётом без обратного действия выхода.

### Дополнительная проверка различимости

После фиксации конструкций выявлено совпадение моментов начала последнего выходного импульса при разных задержках входа. Программа `transfer.py` сопоставляет полные списки положительных фронтов обеих линий. Результат в `work/transfer.json` относится к отдельным сочетаниям входа, группы и режима. Поле matched_training учитывает совпадение с любой из 22 записей любого из четырёх нейронов своей группы. Даже для исходного K применено это расширенное множество. Поле same_at_xy учитывает совпадение с одним из условий 00, 10, 01 при тех же x и y, включая точки, отсутствовавшие при калибровке. Поле fresh исключает объединение обоих видов совпадений. Подсчёт повторяет контроль с более строгим условием различимости. Результаты для всех исходно назначенных входов сохраняются. Дополнительное разбиение не участвовало в обучении.

## Архивы

На каждом сервере сохранить использованные исходники и сведения о ревизиях. В `logs/revision.sha256` перечислить их пути и SHA-256 относительно U05-13. В исходной серии сверялось содержимое исходных файлов с Git после приведения переводов строк к LF. После проверки итогов выполнить `python3 tools/evidence.py`. Содержимое архивов `U05-13-native.tar.gz` и `U05-13-comparison.tar.gz` проверяется повторным чтением, их размеры и суммы внесены в реестр StructuralLearning. Полные исходные записи активной модели включены в первый архив, результаты независимого пересчёта — во второй.
