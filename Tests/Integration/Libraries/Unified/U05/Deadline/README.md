# U05.12. Оценка запаса до заданного срока

[Протокол](Protocol.md) продолжает [U05.11](../Window/README.md). Используются прежние центры, начальные конструкции W и устойчивые изменения задержек. Название T1213 обозначает переход к F = 1,2 на цели 13 при прежнем F = 1,6. Номер цели указывается двумя цифрами. Компонент PulseLib — `Core/NRelayDeadlineLearner.h`. Сборка и все расчёты выполняются на серверах в отдельных каталогах U05-12. Потребуются сохранённые результаты прошлых серий и среда сборки U05.11.

## Что доступно при выборе

Срок передаётся извне. Оценка использует первый разряд в центре или первые разряды в центре и четырёх углах своего квадрата при новом F на старой конструкции с её порогом. Прибавка к сдвигу ограничена 20 тактами. Нулевая прибавка принуждает к самому раннему согласованию. В порядке N среди наиболее быстрых перестроек выбирается требующая наименьшего числа правок. В порядке M приоритет имеют правки.

В `protocol/probes.tsv` записано пять моментов на переход в порядке центр, mm, mp, pm, pp. Молчание обозначено числом 1600. В целочисленной серии таблицу получают из прежних записей до адаптации. В активной серии те же моменты измеряются до первой правки и записываются в собственный `probes.tsv` каждого перехода. Проверка таблицы и предъявленных измерений выполняется отдельно на user-X99.

В каждом переходе непосредственно измеряются три траектории A00, N20 и M20. Все три начинаются с одной и той же W. В `steps.tsv` приводятся наблюдения и правки в формате U05.11. В `choices.tsv` записаны все выборы по сроку, варианту оценки и порядку критериев. На каждую комбинацию создаётся собственный экземпляр ученика. Общие измерения допустимы только при совпадении текущих длин и ориентира. До выбора h используются одинаковые пробы, после выбора проверяется совпадение каждого шага с одной из измеренных траекторий. Если такого представителя нет, серия останавливается. Это экономит повторное моделирование одинаковых записей из состояния покоя. Затраты каждого способа приведены для его отдельного применения.

В `choices.tsv` поля deadline, strategy и order определяют условие. Поле slack задаёт оценку допустимой прибавки, mode указывает первую соответствующую измеренную траекторию. Поле offset содержит выбранный сдвиг, steps — число предъявлений при перестройке, edits — число правок и final — итоговые длины. Одинаковая траектория может соответствовать разным приоритетам. Порядок приоритетов следует читать в поле order.

## Подготовка

Выполнять на каждом сервере из нового каталога U05-12. На M40 разместить в `src` исходники с зависимостями текущей ревизии. На user-X99 установить переменную `here` в путь к каталогу Deadline из Git. В файлах сценариев и протокола требуются переводы строк LF. При переносе рабочего дерева проверить абсолютные пути в конфигурации.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir protocol logs tools work
date -u >protocol/start.utc
```

На M40 выполнить следующие команды.

```bash
mkdir -p logs/tmp runtime/Release
here=src/Tests/Integration/Libraries/Unified/U05/Deadline
cp "$here"/{run.sh,evidence.py} tools/
cp "$here/Protocol.md" protocol/
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-11@U05-12@g' "../U05-11/$f" >"$f"
done
sha256sum ../U05-11/{pre.sha256,work/series11/trace.sha256,U05-11-native.tar.gz} ../U05-09/work/series09/trace.sha256 >protocol/previous.sha256
bash tools/build.sh build01 Test_PulseLib_RelayWindow
bash tools/build.sh build02 Test_PulseLib_RelayDeadline Test_PulseLib_RelayWindow
bash tools/build.sh build03 Test_PulseLib_RelayDeadline
```

Первая сборка подготавливает зависимости. В исходной серии после второй сборки чтение таблицы остановилось до первого предъявления. Каталог `logs/failed01` содержит эту версию и журналы. Перед третьей сборкой введено построчное чтение таблицы с проверкой числа полей. При повторении из Git последняя сборка уже включает исправление.

На user-X99 нужны прежние модули разбора и построения карт. Для сопоставления сохранить их под следующими именами.

```bash
mkdir domain work/series12
cp "$here/Protocol.md" protocol/
cp "$here"/*.py tools/
cp ../U05-11/tools/{audit,stem,measure,grid,growth,equations,sweep,steps,settings,prior_replay,prior_terminal,prior_maps}.py tools/
for f in replay terminal maps centers; do cp ../U05-11/tools/$f.py tools/window_$f.py; done
cp ../U05-11/domain/stem{12,16}.tsv domain/
cp ../U05-11/protocol/bounds.tsv protocol/
sha256sum ../U05-11/{pre.sha256,domain/trace.sha256,work/series11/trace.sha256,U05-11-comparison.tar.gz,work/series11/grid.npz,work/series11/grid.json,work/series11/terminal.json} ../U05-09/{work/series09.sha256,work/series09/grid.npz,work/series09/steps.json} >protocol/previous.sha256
sha256sum tools/{replay,centers,terminal,maps,probes,prior_maps,prior_terminal,prior_replay,window_*}.py >logs/checks01.sha256
sha256sum tools/*.py >logs/analysis.sha256
```

На обоих узлах до извлечения наблюдений зафиксировать протокол и проверить совпадение его суммы. Проверить суммы прежних архивов по реестру.

```bash
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
sha256sum --quiet -c protocol/previous.sha256
```

## Последовательность расчётов

На user-X99 проверить исходные записи и получить пробы.

```bash
(cd ../U05-11/work/series11 && sha256sum --quiet -c trace.sha256)
python3 tools/probes.py
sha256sum protocol/probes.tsv >probes.sha256
```

Передать `protocol/probes.tsv` и `probes.sha256` на M40, сохранив пути. На M40 выполнить целочисленную серию.

```bash
bash tools/run.sh build03 integer 6 >logs/integer.log 2>&1
(cd domain && tar -czf ../work/integers.tgz trace.sha256 T*/steps.tsv T*/choices.tsv)
```

Передать `work/integers.tgz` на user-X99. Там проверить каждую траекторию и каждый выбор независимым перебором допустимых сдвигов. Зафиксировать решения до запуска активных сегментов.

```bash
tar -xkzf work/integers.tgz -C domain
(cd domain && sha256sum --quiet -c trace.sha256)
sha256sum --quiet -c logs/checks01.sha256
python3 tools/replay.py domain >logs/integer_checked.log
sha256sum domain/trace.sha256 domain/replay.json >logs/locked.sha256
date -u >>logs/integer_checked.log
```

При положительном результате передать `logs/integer_checked.log` на M40. На user-X99 выполнить `python3 tools/centers.py >logs/centers.log` для расчёта по всей области центров. На M40 выполнить активную серию и проверку архива.

```bash
bash tools/run.sh build03 active 12 >logs/active.log 2>&1
python3 tools/evidence.py
```

Из каталога `work/series12` перенести на user-X99 перечень `trace.sha256` и указанные в нём файлы с теми же путями. В исходной серии передача выполнялась пятью частями с проверкой каждой части. При единой передаче достаточно одного перечня. На user-X99 выполнить следующие команды.

```bash
(cd work/series12 && sha256sum --quiet -c trace.sha256)
cp work/series12/trace.sha256 work/part01.sha256
sha256sum --quiet -c logs/analysis.sha256
sha256sum --quiet -c logs/locked.sha256
date -u >logs/analysis.utc
for task in replay terminal maps deadlines crosscheck; do
    python3 tools/$task.py work/series12 >logs/$task.log
done
date -u >logs/end.utc
python3 tools/evidence.py
```

## Как читать результаты

В `domain/centers.json` сопоставлены оба порядка выбора на всей области центров. В `work/series12/replay.json` — траектории и затраты на повторный рост. В `terminal.json` даны результаты калибровки и потактовой сверки. Дополнительный файл `shift.tsv` у каждой конструкции содержит по четыре собственных угла с задержкой последнего входного импульса на один такт на линии 12, затем на линии 73. Файл отделён от калибровки. В `grid.npz` оси каждой матрицы заданы номером сценария из `grid.json` и координатами x − 41, y − 81. В `maps.json` приведены показатели при исходном окне и всех трёх областях распознавания.

В `deadlines.csv` одна строка объединяет семь групп одного направления для конкретного срока, выборки, способа оценки и порядка критериев. Поле regular в столбце sample означает исключение использованных при настройке точек. В shift12 и shift73 входят все точки обязательного приёма при соответствующем изменении входа. Молчание (silent), слишком ранний (early) и поздний (late) ответы взаимоисключающие. Поле added считает опоздания там, где A успевал. Поле prevented считает своевременные ответы там, где U того же порядка опаздывал. Поле ok_groups отражает выполнение условия на обязательной области. Дальняя область учитывается отдельно в картах. Число предъявлений total включает пробы оценки, рост и калибровку после смены режима. Это расчёт затрат при независимом применении способа к каждому нейрону.

Сводка `deadlines.json` объединяет только сроки 540…640. Один вход учитывается при каждом сроке. Поле grants сопоставляет разрешение одного дополнительного такта с возможностью задержать все ответы самого раннего варианта на своём квадрате после исключения центра и углов. Показатель характеризует оценку до выбора итогового сдвига. Скрипт `crosscheck.py` независимо пересчитывает основные показатели и проверяет каждую строку таблицы. В `evidence.py` после создания архива каждый файл проверяется по содержимому.
