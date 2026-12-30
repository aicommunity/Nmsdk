# U05.17. Условное изменение путей по пробам возврата

[Протокол](Protocol.md) продолжает [U05.16](../Interval/README.md). На каждом переходе сопоставляем F и JF с двумя условиями запуска поиска G и H. Отдельный компонент `NReturnProbeLearner` в PulseLib использует `NPathAcceptanceLearner` для прямых и обратных шагов. Порог задаётся на основе `NProbeIntervalLearner`. Описание находится в `Docs/UnifiedLearning.ru.md` библиотеки. Цель CMake `Test_PulseLib_ReturnProbe` исключена из обычной сборки.

## Подготовка

Воспроизведение выполняется на M40 и user-X99 в новом каталоге `U05-17` рядом с U05-16. Нужны данные U05.16, а на user-X99 также область задержек U05.07, программы U05.12…U05.16, Python 3.10 или новее, NumPy и SciPy. В командах Bash переменная `here` содержит абсолютный путь к каталогу Return в репозитории с переводами строк LF. На обоих узлах сопоставить суммы предыдущих архивов с реестром StructuralLearning. Выполнить следующие команды.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir protocol logs tools work
date -u >logs/prep.utc
cp "$here/Protocol.md" ../U05-16/protocol/bounds.tsv protocol/
cp "$here/evidence.py" tools/
(cd ../U05-16/work/series16 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256 test.sha256)
```

На M40 в `src` разместить дерево исходников с зависимостями U05.16 и файлами данной ревизии. Перенести конфигурацию и проверить изоляцию каталогов. Собрать зависимости.

```bash
mkdir -p logs/tmp runtime/Release
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-16@U05-17@g' "../U05-16/$f" >"$f"
done
cp "$here/run.sh" tools/
sha256sum ../U05-16/{U05-16-native.tar.gz,pre.sha256,logs/locked.sha256,work/series16/{prepare,design,train,test}.sha256} >logs/previous.sha256
bash tools/build.sh build01 Test_PulseLib_ProbeInterval
```

На user-X99 оставить не менее 32 ГиБ свободными после расчётов. Перед запуском и каждой передачей проверять резерв диска.

```bash
test "$(df -BG --output=avail .|tail -1|tr -dc 0-9)" -ge 38
mkdir work/series17
cp "$here"/*.py tools/
sha256sum ../U05-16/{U05-16-comparison.tar.gz,pre.sha256,logs/locked.sha256,work/series16/{prepare,design,train,test}.sha256} >logs/previous.sha256
sha256sum ../U05-16/work/series16/{train,maps16,transfer16}.json ../U05-16/work/series16/grid16.npz ../U05-{12,13,14,15,16}/tools/*.py ../U05-07/domain/domain.npz >>logs/previous.sha256
sha256sum tools/{check17,maps17,transfer17}.py >logs/source.sha256
sha256sum tools/baseline.py >logs/baseline.sha256
```

До измерений на M40 выполнить `date -u >protocol/frozen.utc` и передать эту запись на второй сервер. На обоих узлах проверить совпадение сумм протокола и границ.

```bash
sha256sum protocol/* >pre.sha256
sha256sum --quiet -c pre.sha256 logs/previous.sha256
sha256sum protocol/{Protocol.md,bounds.tsv}
```

## Выращивание и отбор

На M40 выполнить сборку, самопроверку, выращивание для 20 центров и 40 переходов.

```bash
sha256sum src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/Return/{Protocol.md,test.cpp},Unified/U05/WidthExperiment.h} src/Libraries/Nmsdk-PulseLib/Core/{NReturnProbeLearner.h,NProbeIntervalLearner.h,NPathAcceptanceLearner.h,NIntervalRelayLearner.h,NRelayDeadlineLearner.h,NToleranceThresholdLearner.h} >logs/source.sha256
cmp src/Tests/Integration/Libraries/Unified/U05/Return/Protocol.md protocol/Protocol.md
bash tools/build.sh build02 Test_PulseLib_ReturnProbe
runtime/Release/Test_PulseLib_ReturnProbe --self-test | tee logs/contracts.log
sha256sum tools/{run,build}.sh runtime/Release/{Test_PulseLib_ReturnProbe,NeuroModelerConsole.ini} >logs/active.sha256
bash tools/run.sh prepare 12 >logs/prepare.log 2>&1
bash tools/run.sh train 12 >logs/train.log 2>&1
```

В `work/series17` каталог D содержит исходный рост, W — согласование при данном F, T — переход от противоположного режима. После T две цифры задают десятикратное значение нового F, остальные две — номер центра. Сохранены шаги согласования, потенциалы, исходные и изменённые пути, границы калибровки и пороги. В `scores.tsv` биты в порядке протокола обозначают дополнительные пробы. Поле distinct выделяет первые отличающиеся пары списков фронтов, protect — своевременные ответы R среди них, lost — утраченные ответы данной конструкции. Таблица `reserve.tsv` содержит превышения по пробам от 20mm до 02pp на каждой конструкции. В `interval.tsv` записаны обе границы и порог для вариантов с дальними пробами и без них, как в U05.16. Для всех решений здесь используется вариант с дальними пробами. Для каждой конструкции в `return.tsv` приведены четыре пробы при прежнем режиме без обратного действия разряда. В `arms.tsv` записаны решения F, JF, G и H, в `cost.tsv` — расходы правок, в `gate.tsv` — запуск, неустранённый риск и стоимость предъявлений G и H при раздельном применении. Фактические общие измерения включают все три конструкции и все пробы.

Перенести на user-X99 перечни `prepare.sha256`, `design.sha256`, `train.sha256` и все файлы по ним с сохранением путей относительно `work/series17`. Записать время каждой передачи в `work/prepare.utc`, `work/design.utc`, `work/train.utc`. Проверить исходное выращивание, траектории переходов, записи обучения и решения на user-X99.

```bash
export PYTHONPATH=tools:../U05-16/tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
(cd work/series17 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256)
sha256sum --quiet -c pre.sha256 logs/{previous,source,baseline}.sha256
date -u >logs/train_checked.log
nice -n 8 python3 tools/baseline.py >>logs/train_checked.log 2>&1
nice -n 8 python3 tools/check17.py work/series17 train >>logs/train_checked.log 2>&1
date -u >>logs/train_checked.log
echo RETURN_TRAIN_CHECKED >>logs/train_checked.log
```

Только при успехе перенести `logs/train_checked.log` на M40. На обоих серверах выполнить `sha256sum logs/train_checked.log work/series17/{prepare,design,train}.sha256 >logs/locked.sha256`. Перед контролем сверить суммы полученных файлов на обоих узлах.

## Независимый контроль

На M40 выполнить `bash tools/run.sh test 12 >logs/test.log 2>&1`. При одинаковых путях и совпадающих порогах измерение общее. Файл `test.tsv` содержит рабочие записи, `first.tsv` — первые разряды по всем вариантам. Передать на user-X99 `test.sha256` и файлы по перечню. Сохранить время передачи в `work/test.utc`. Выполнить следующие команды на user-X99.

```bash
export PYTHONPATH=tools:../U05-16/tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
sha256sum --quiet -c pre.sha256 logs/{previous,source,locked,baseline}.sha256
(cd work/series17 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256 test.sha256)
nice -n 8 python3 tools/check17.py work/series17 test >logs/test_checked.log 2>&1
nice -n 8 python3 tools/maps17.py work/series17 --workers 4 >logs/maps.log 2>&1
nice -n 8 python3 tools/transfer17.py >logs/transfer.log 2>&1
```

В `work/series17` отчёты baseline, train и test в формате JSON отражают независимую проверку подготовки, выбора и измерений. При включённом выходе потенциал до первого пересечения порога включительно сопоставляется с расчётом без обратного действия разряда. Для каждого перехода в `grid17.npz` оси соответствуют индексу сценария из `maps17.json`, x − 41 и y − 81. Значение 1600 означает отсутствие ответа. В режиме back на выбранных путях возвращены прежние F и порог K2. При b10, b01, b20, b02 дополнительно задержаны последние импульсы. На той же структуре дважды предъявляются условия 00 и back, вторые предъявления имеют метки w00 и r00. Каждая запись начинается из покоя. Активные угловые трассы повторов проверяются целиком. В архиве карт повторным условиям сопоставлены те же расчётные карты.

В `transfer17.json` раздел primary объединяет новые рабочие сдвиги, previous — прежние, baseline — рабочее 00, back — возврат при 00, return_shifts — возврат со сдвигами. Группы new, old и all разделены. В fresh исключены совпадения пар списков фронтов с любой обучающей записью группы в данном фактическом режиме. В strict для ненулевых сдвигов дополнительно исключены совпадения с 00 в той же точке. Для возврата gate исключает только совпадения с пробами возврата, k2 — также с записями K2. В back исключены координаты самих углов. Для сдвигов gate_strict и k2_strict исключают также совпадения с 00. В vs_JF и vs_F указано число исправленных и новых ошибок по сравнению с JF и F.

## Архивы

На каждом сервере записать ревизии и сверить исходники с Git с учётом перевода строк LF. В `logs/revision.sha256` сохранить суммы и пути к исходникам и сведениям о ревизиях относительно U05-17. На user-X99 создать итоговый перечень `sha256sum work/series17/*.json work/series17/grid17.npz >logs/verified.sha256`. На каждом сервере выполнить `python3 tools/evidence.py`. Проверяются суммы предыдущих материалов, решения и состав четырёх перечней. Первый архив содержит исходные записи M40, второй — результаты независимого пересчёта и таблицы без повторения объёмных записей. Каждая запись архива проверяется при повторном чтении. Размеры и контрольные суммы хранятся в реестре StructuralLearning.
