# U05.16. Выбор порога с сохранением превышений

[Протокол](Protocol.md) продолжает [U05.15](../Reserve/README.md). На каждом переходе измеряются три конструкции. Одни и те же записи используются для сравнения девяти правил выбора. Отдельный компонент `NProbeIntervalLearner` в PulseLib определяет интервал порога. Итеративные правки и обратный ход выполняет `NPathAcceptanceLearner`. Описание находится в `Docs/UnifiedLearning.ru.md` библиотеки. Цель CMake `Test_PulseLib_ProbeInterval` исключена из обычной сборки.

## Подготовка

Воспроизведение выполняется на M40 и user-X99 в новом каталоге `U05-16` рядом с U05-15. Нужны данные U05.15, а на user-X99 также область задержек U05.07, программы U05.12…U05.15, Python 3.10 или новее, NumPy и SciPy. В командах Bash переменная `here` содержит абсолютный путь к каталогу Interval в репозитории с переводами строк LF. На обоих узлах сопоставить суммы предыдущих архивов с реестром StructuralLearning. Выполнить следующие команды.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir protocol logs tools work
date -u >logs/prep.utc
cp "$here/Protocol.md" ../U05-15/protocol/bounds.tsv protocol/
cp "$here/evidence.py" tools/
(cd ../U05-15/work/series15 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256 test.sha256)
```

На M40 в `src` разместить дерево исходников с зависимостями U05.15 и файлами данной ревизии. Перенести конфигурацию и проверить изоляцию каталогов. Собрать зависимости.

```bash
mkdir -p logs/tmp runtime/Release
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-15@U05-16@g' "../U05-15/$f" >"$f"
done
cp "$here/run.sh" tools/
sha256sum ../U05-15/{U05-15-native.tar.gz,pre.sha256,logs/locked.sha256,work/series15/{prepare,design,train,test}.sha256} >logs/previous.sha256
bash tools/build.sh build01 Test_PulseLib_ProbeReserve
```

На user-X99 оставить не менее 32 ГиБ свободными после расчётов. Перед запуском и каждой передачей проверять резерв диска.

```bash
test "$(df -BG --output=avail .|tail -1|tr -dc 0-9)" -ge 38
mkdir work/series16
cp "$here"/*.py tools/
sha256sum ../U05-15/{U05-15-comparison.tar.gz,pre.sha256,logs/locked.sha256,work/series15/{prepare,design,train,test}.sha256} >logs/previous.sha256
sha256sum ../U05-15/work/series15/{train,maps15,transfer15,diagnostics15}.json ../U05-15/work/series15/grid15.npz ../U05-{12,13,14,15}/tools/*.py ../U05-07/domain/domain.npz >>logs/previous.sha256
sha256sum tools/{check16,maps16,transfer16}.py >logs/source.sha256
sha256sum tools/baseline.py >logs/baseline.sha256
```

До измерений на M40 выполнить `date -u >protocol/frozen.utc` и передать эту запись на второй сервер. На обоих узлах проверить совпадение сумм протокола и границ.

```bash
sha256sum protocol/* >pre.sha256
sha256sum --quiet -c pre.sha256 logs/previous.sha256
sha256sum protocol/{Protocol.md,bounds.tsv}
```

## Выращивание и отбор

На M40 выполнить сборку, самопроверку, выращивание для 16 центров и 32 переходов.

```bash
sha256sum src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/Interval/{Protocol.md,test.cpp},Unified/U05/WidthExperiment.h} src/Libraries/Nmsdk-PulseLib/Core/{NProbeIntervalLearner.h,NProbeReserveLearner.h,NPathAcceptanceLearner.h,NIntervalRelayLearner.h,NRelayDeadlineLearner.h,NToleranceThresholdLearner.h} >logs/source.sha256
cmp src/Tests/Integration/Libraries/Unified/U05/Interval/Protocol.md protocol/Protocol.md
bash tools/build.sh build02 Test_PulseLib_ProbeInterval
runtime/Release/Test_PulseLib_ProbeInterval --self-test | tee logs/contracts.log
sha256sum tools/{run,build}.sh runtime/Release/{Test_PulseLib_ProbeInterval,NeuroModelerConsole.ini} >logs/active.sha256
bash tools/run.sh prepare 12 >logs/prepare.log 2>&1
bash tools/run.sh train 12 >logs/train.log 2>&1
```

В `work/series16` каталог D содержит исходный рост, W — согласование при данном F, T — переход от противоположного режима. После T две цифры задают десятикратное значение нового F, остальные две — номер центра. Сохранены шаги согласования, потенциалы, исходные и изменённые пути, границы калибровки и пороги. В `scores.tsv` биты в порядке протокола обозначают дополнительные пробы. Поле distinct выделяет первые отличающиеся пары списков фронтов, protect — своевременные ответы R среди них, lost — утраченные ответы данной конструкции. Таблица `reserve.tsv` содержит превышения по пробам от 20mm до 02pp на каждой конструкции. В `arms.tsv` записаны решения, в `cost.tsv` — расходы по каждому правилу. В `interval.tsv` записаны границы, допустимость и порог для правил T и F на каждой конструкции. При самостоятельном запуске R использует 22 предъявления, JM — 66, JG, JN, JP и JT — по 90. T использует 30, F добавляет к ним n дальних проб, JF требует 3(30 + n) предъявлений. При сравнении всех вариантов общие измерения выполняются однократно.

Перенести на user-X99 перечни `prepare.sha256`, `design.sha256`, `train.sha256` и все файлы по ним с сохранением путей относительно `work/series16`. Записать время каждой передачи в `work/prepare.utc`, `work/design.utc`, `work/train.utc`. Проверить исходное выращивание, траектории переходов, записи обучения и решения на user-X99.

```bash
export PYTHONPATH=tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
(cd work/series16 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256)
sha256sum --quiet -c pre.sha256 logs/{previous,source,baseline}.sha256
date -u >logs/train_checked.log
nice -n 8 python3 tools/baseline.py >>logs/train_checked.log 2>&1
nice -n 8 python3 tools/check16.py work/series16 train >>logs/train_checked.log 2>&1
date -u >>logs/train_checked.log
echo INTERVAL_TRAIN_CHECKED >>logs/train_checked.log
```

Только при успехе перенести `logs/train_checked.log` на M40. На обоих серверах выполнить `sha256sum logs/train_checked.log work/series16/{prepare,design,train}.sha256 >logs/locked.sha256`. Перед контролем сверить суммы полученных файлов на обоих узлах.

## Независимый контроль

На M40 выполнить `bash tools/run.sh test 12 >logs/test.log 2>&1`. При одинаковых путях и совпадающих порогах измерение общее. Файл `test.tsv` содержит рабочие записи, `first.tsv` — первые разряды по всем вариантам. Передать на user-X99 `test.sha256` и файлы по перечню. Сохранить время передачи в `work/test.utc`. Выполнить следующие команды на user-X99.

```bash
export PYTHONPATH=tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
sha256sum --quiet -c pre.sha256 logs/{previous,source,locked,baseline}.sha256
(cd work/series16 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256 test.sha256)
nice -n 8 python3 tools/check16.py work/series16 test >logs/test_checked.log 2>&1
nice -n 8 python3 tools/maps16.py work/series16 --workers 4 >logs/maps.log 2>&1
nice -n 8 python3 tools/transfer16.py >logs/transfer.log 2>&1
```

В `work/series16` отчёты baseline, train и test в формате JSON отражают независимую проверку подготовки, выбора и измерений. При включённом выходе потенциал до первого пересечения порога включительно сопоставляется с расчётом без обратного действия разряда. Для каждого перехода в `grid16.npz` оси соответствуют индексу сценария из `maps16.json`, x − 41 и y − 81. Значение 1600 означает отсутствие ответа. В режиме back на выбранных путях возвращены прежние F и порог K2. В `transfer16.json` раздел primary объединяет шесть новых сдвигов, previous — пять прежних, baseline содержит 00. Разделены новые (new) и прежняя (old) группы. В fresh исключены совпадения пар списков фронтов с калибровочными, дополнительными или дальними записями группы или с пятью условиями разработки при тех же координатах. В strict дополнительно исключены совпадения с девятью прежними контрольными условиями в той же точке. Значения vs_R, vs_T, vs_F и vs_JT позволяют различать исправленные и вновь возникшие ошибки. Для 00 в far_unseen отдельно проверено молчание вне объединения дальних обучающих координат группы.

## Архивы

На каждом сервере записать ревизии и сверить исходники с Git с учётом перевода строк LF. В `logs/revision.sha256` сохранить суммы и пути к исходникам и сведениям о ревизиях относительно U05-16. На user-X99 создать итоговый перечень `sha256sum work/series16/*.json work/series16/grid16.npz >logs/verified.sha256`. На каждом сервере выполнить `python3 tools/evidence.py`. Проверяются суммы предыдущих материалов, решения и состав четырёх перечней. Первый архив содержит исходные записи M40, второй — результаты независимого пересчёта и таблицы без повторения объёмных записей. Каждая запись архива проверяется при повторном чтении. Размеры и контрольные суммы хранятся в реестре StructuralLearning.
