# U05.14. Приём правки при фиксированной топологии

[Протокол](Protocol.md) продолжает [U05.13](../Adaptive/README.md). На каждом переходе сначала заново подбирается порог R. Две последующие единичные правки в каждом направлении оцениваются по запасу M и по запасу с сохранением ответов G. Измерения общие, решения принимаются отдельно. Ухудшение на первом шаге допускается. Отдельный компонент `NPathAcceptanceLearner` в PulseLib хранит лучший допустимый вариант и возвращает исследуемые пути к нему по одному шагу. Описание находится в `Docs/UnifiedLearning.ru.md` библиотеки. Цель CMake `Test_PulseLib_PathAcceptance` исключена из обычной сборки.

## Подготовка

Воспроизведение выполняется на M40 и user-X99 в новом каталоге `U05-14` рядом с сохранёнными сериями. Требуются прежние измерения U05.09 и U05.13. На user-X99 используются также область задержек U05.07, программы U05.12 и U05.13, Python 3.10 или новее, NumPy и SciPy. В командах Bash переменная `here` содержит абсолютный путь к данному каталогу Acceptance с переводами строк LF. На обоих серверах проверить суммы предыдущих архивов по реестру StructuralLearning и выполнить следующие команды.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir protocol logs tools work
date -u >logs/prep.utc
cp "$here/Protocol.md" ../U05-09/protocol/bounds.tsv protocol/
cp "$here/evidence.py" tools/
(cd ../U05-13/work/series13 && sha256sum --quiet -c train.sha256 test.sha256)
```

На M40 в `src` разместить дерево исходников с зависимостями U05.13 и файлами данной ревизии. Перенести конфигурацию, убедиться в изоляции каталогов, собрать зависимости.

```bash
mkdir -p logs/tmp runtime/Release
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-13@U05-14@g' "../U05-13/$f" >"$f"
done
cp "$here/run.sh" tools/
sha256sum ../U05-13/{U05-13-native.tar.gz,pre.sha256,work/series13/{train,test}.sha256} ../U05-09/work/series09/trace.sha256 >logs/previous.sha256
(cd ../U05-09/work/series09 && sha256sum --quiet -c trace.sha256)
bash tools/build.sh build01 Test_PulseLib_JointMargin
```

На user-X99 подготовить рабочее место для отдельной сверки. Оставить не менее 32 ГиБ свободными после расчётов.

```bash
test "$(df -BG --output=avail .|tail -1|tr -dc 0-9)" -ge 38
mkdir work/series14
cp "$here"/*.py tools/
sha256sum ../U05-13/{U05-13-comparison.tar.gz,pre.sha256,work/series13/{train.sha256,test.sha256,train.json,grid13.npz,maps13.json}} ../U05-09/work/series09.sha256 ../U05-{12,13}/tools/*.py ../U05-07/domain/domain.npz >logs/previous.sha256
(cd ../U05-09/work/series09 && sha256sum --quiet -c ../series09.sha256)
sha256sum tools/{check14,maps14,transfer14}.py >logs/source.sha256
sha256sum tools/baseline.py >logs/baseline.sha256
```

До измерений на обоих серверах сохранить время фиксации протокола и проверить совпадение сумм протокола и границ.

```bash
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum --quiet -c pre.sha256 logs/previous.sha256
sha256sum protocol/{Protocol.md,bounds.tsv}
```

## Выращивание и отбор

На M40 выполнить сборку, самопроверку, выращивание для восьми новых центров, затем переходы для всех шестнадцати. В исходной серии первая попытка подготовки прервана из-за отключённой регистрации времён на контактах. Материалы сохранены в `logs/failed01`. После включения регистрации выполнена сборка build03 и подготовка начата заново. Первая попытка контроля остановилась при чтении таблицы решений до измерений. После добавления явного разбора полей и его самопроверки выполнена сборка build04. Обучение и контрольные суммы принятых решений сохранены. Журналы этой остановки, прежний исходный текст и исполняемый файл сохранены в `logs/failed02`. Здесь для всех этапов используется окончательный исходный текст.

```bash
sha256sum src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/Acceptance/{Protocol.md,test.cpp},Unified/U05/WidthExperiment.h} src/Libraries/Nmsdk-PulseLib/Core/{NPathAcceptanceLearner.h,NIntervalRelayLearner.h,NRelayDeadlineLearner.h,NToleranceThresholdLearner.h} >logs/source.sha256
bash tools/build.sh build04 Test_PulseLib_PathAcceptance
runtime/Release/Test_PulseLib_PathAcceptance --self-test | tee logs/contracts.log
sha256sum tools/{run,build}.sh runtime/Release/{Test_PulseLib_PathAcceptance,NeuroModelerConsole.ini} >logs/active.sha256
bash tools/run.sh prepare 12 >logs/prepare.log 2>&1
(cd work/series14 && sha256sum D*/design.txt W*/design.txt >design.sha256)
bash tools/run.sh train 12 >logs/train.log 2>&1
```

В `work/series14` каталог D содержит исходный рост, W — согласование при данном F, T — переход от противоположного режима. В имени T первые две цифры задают десятикратное значение нового F. Остальные цифры задают номер центра. Сохранены шаги согласования и записи потенциалов, исходные и изменённые пути, границы калибровки и пороги. В `scores.tsv` биты в порядке протокола обозначают дополнительные пробы. Поле distinct выделяет первые отличающиеся пары списков фронтов, protect — своевременные ответы R среди них, lost — утраченные ответы данной конструкции. В `arms.tsv` указаны окончательные решения, в `cost.tsv` — расходы по каждому варианту. Выбор M не использует масок. Правила сравниваются при общем предельном бюджете. Для самостоятельного запуска стоимость различна.

Перенести на user-X99 три перечня `prepare.sha256`, `design.sha256`, `train.sha256` и все файлы по ним с сохранением путей относительно `work/series14`. Записать время каждой передачи в `work/prepare.utc`, `work/design.utc`, `work/train.utc`. На user-X99 проверить исходное выращивание, траектории переходов, записи обучения и решения.

```bash
export PYTHONPATH=tools:../U05-13/tools:../U05-12/tools
(cd work/series14 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256)
sha256sum --quiet -c pre.sha256 logs/{previous,source,baseline}.sha256
date -u >logs/train_checked.log
nice -n 8 python3 tools/baseline.py >>logs/train_checked.log 2>&1
nice -n 8 python3 tools/check14.py work/series14 train >>logs/train_checked.log 2>&1
date -u >>logs/train_checked.log
echo ACCEPTANCE_TRAIN_CHECKED >>logs/train_checked.log
```

Только при успехе перенести `logs/train_checked.log` на M40. На обоих серверах выполнить `sha256sum logs/train_checked.log work/series14/{prepare,design,train}.sha256 >logs/locked.sha256`. Перед контролем сверить суммы полученных файлов на обоих узлах.

## Независимый контроль

На M40 выполнить `bash tools/run.sh test 12 >logs/test.log 2>&1`. При одинаковых путях и совпадающих порогах измерение общее. Файл `test.tsv` хранит измеренные записи, `first.tsv` — первые разряды по всем вариантам. Передать на user-X99 `test.sha256` и файлы по перечню. Сохранить время передачи в `work/test.utc`. Выполнить следующие команды на user-X99.

```bash
export PYTHONPATH=tools:../U05-13/tools:../U05-12/tools
sha256sum --quiet -c pre.sha256 logs/{previous,source,locked,baseline}.sha256
(cd work/series14 && sha256sum --quiet -c prepare.sha256 design.sha256 train.sha256 test.sha256)
nice -n 8 python3 tools/check14.py work/series14 test >logs/test_checked.log 2>&1
nice -n 8 python3 tools/maps14.py work/series14 --workers 4 >logs/maps.log 2>&1
nice -n 8 python3 tools/transfer14.py >logs/transfer.log 2>&1
sha256sum work/series14/*.json work/series14/grid14.npz >logs/verified.sha256
```

В `work/series14` отчёты baseline, train и test в формате JSON отражают независимую проверку подготовки, выбора и измерений. Для потенциала при включённом выходе сверяется участок до первого пересечения порога включительно. Для каждого перехода в `grid14.npz` оси соответствуют сценарию из `maps14.json`, x − 41 и y − 81. Значение 1600 означает отсутствие ответа. Код 30 обозначает задержку последнего импульса на три такта на линии 12, 03 — на линии 73. Аналогично читаются 21 и 12. В режиме back на выбранных путях возвращены прежние F и порог K2. В `transfer14.json` раздел held содержит только четыре отложенных изменения. В fresh исключено объединение совпадений по фронтам с обучающими и приёмными записями группы и с пятью условиями разработки при тех же координатах.

## Архивы

На каждом сервере записать ревизии и сверить исходники с Git с учётом перевода строк LF. Сохранить `logs/revision.sha256` с путями к исходникам и сведениям о ревизиях относительно U05-14. Выполнить `python3 tools/evidence.py`. Проверяются суммы предыдущих материалов, решения и состав всех четырёх перечней. Первый архив содержит исходные записи M40, второй — результаты независимого пересчёта и таблицы без повторения объёмных записей. Каждая запись архива проверяется при повторном чтении. Размеры и контрольные суммы хранятся в реестре StructuralLearning.
