# U05.09. Один общий двоичный ответ и память диапазона

[Протокол](Protocol.md) зафиксирован до новых предъявлений на M40 и user-X99. Исходная серия — [U05.08](../Overlap/README.md). Для воспроизведения нужны новые рабочие каталоги `U05-09` рядом с неизменёнными копиями предыдущих серий. Сохранить готовые архивы и прежние рабочие деревья. При размещении копий в другом каталоге перенести пути в конфигурации сборки.

## Записи и сигналы

Серверы копируют 60 контрольных моделей D, Q12 и Q16 для целей 01–20. На M40 строятся новые D и Q для целей 21–28 и W для всех 28 целей. Всего 140 моделей с учётом коэффициентов. В коде Q1213 число 12 соответствует коэффициенту 1,2, последние две цифры обозначают цель 13. Описание основной геометрии и записей см. в [U05.06](../Iterate/README.md). Длины измеряются в звеньях, время в тактах.

Для каждой настройки `signals.tsv` содержит номер предъявления и общее сообщение. Для Q это максимальная двоичная разрядность запроса. Для W при ненулевой нижней границе передаётся признак достижения удвоенной нижней границы, затем признак наличия ошибки. Файл `memory.tsv` у W содержит номер шага и пару границ до и после шага. Значение −1 означает утрату события. В `steps.tsv` записаны номер предъявления, сдвиги до и после шага, признак подтверждения, исходные длины шага, измеренные приходы и новые длины. Каждая из трёх последних групп содержит шесть значений.

Сопоставление с `NActiveStemLearner::Fit` выполняется после завершения настройки по сохранённой первой демонстрации. В журнале `FIT_MATCH` подтверждает совпадение конструкции и сдвига. `RELAY_PASS` фиксирует завершение записи. При `RELAY_REFUSED` сохранить журналы, `refused.txt` и доступную часть траектории. Полный контроль архивов рассчитан на данную серию с завершившимися настройками. Допуск K2 и результаты распознавания учитываются отдельно.

## Предварительная калибровка на user-X99

Создать `protocol`, `logs`, `tools`, `work` и `domain`. Из Memory скопировать в `tools` сценарий `reuse.sh` и файлы Python, за исключением `build_vectors.py`. Поместить `Protocol.md` в `protocol`. Нужны Python 3.10 или новее, NumPy и SciPy.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -ge 42
cp ../U05-08/tools/{audit,stem,measure,grid,growth,equations,sweep}.py tools/
cp ../U05-08/domain/stem{12,16}.tsv domain/
date -u >protocol/start.utc
sha256sum ../U05-08/{pre.sha256,work/series08.sha256,U05-08-comparison.tar.gz,work/series08/grid.npz,work/series08/steps.json,domain/domain.npz} ../U05-07/domain/domain.npz >protocol/previous.sha256
python3 tools/calibrate.py
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/{Protocol.md,bounds.tsv}
```

Перенести `bounds.tsv` и `calibration.json` на M40 в новый каталог `protocol` до фиксации контрольных сумм M40. При воспроизведении на обоих серверах проверить ревизии и контрольные суммы прежних данных по реестру.

## M40

В новый каталог `src` поместить исходники с зависимостями данной ревизии и переводами строк LF. Нужна среда сборки U05.08. Команды выполнять в корне нового каталога `U05-09`. Сборку зависимостей разрешается начать до фиксации протокола.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Memory
cp "$here"/{run.sh,evidence.py,reuse.sh,build_vectors.py} tools/
cp "$here/Protocol.md" protocol/
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-08@U05-09@g' "../U05-08/$f" >"$f"
done
sha256sum ../U05-08/{pre.sha256,work/series08/trace.sha256,U05-08-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/{Protocol.md,bounds.tsv}
bash tools/build.sh build01 Test_PulseLib_OverlappingRelay
bash tools/build.sh build02 Test_PulseLib_IntervalRelay Test_PulseLib_OverlappingRelay
```

Сверить суммы протокола на двух серверах. Число одновременных заданий в последнем аргументе от 1 до 12. Для целочисленного повтора нужны первые измерения всех моделей Q.

```bash
bash tools/reuse.sh
bash tools/run.sh build02 series09 12 >logs/series09.log 2>&1
sha256sum src/Libraries/Nmsdk-PulseLib/Core/N{GuardedInterval,Interval,Overlapping}RelayLearner.h "$here/synthetic.cpp" tools/build_vectors.py >logs/control.sha256
python3 tools/build_vectors.py >logs/synthetic-build.log 2>&1
(cd work/synthetic && runtime/Test_PulseLib_MemorySynthetic >run.log 2>&1 && sha256sum inputs.tsv synthetic.tsv >synthetic.sha256)
python3 tools/evidence.py
```

Для `synthetic.cpp` используются флаги и объекты второй сборки. В `inputs.tsv` записаны границы и исходные длины. В `synthetic.tsv` для каждого шага сохранены случай, режим W или G, номер предъявления, задержки, фаза, признак изменения, основной сигнал, новый сдвиг, длины и состояние. Значение −1 означает утрату события в поле задержки, отсутствие проверки или ответа в соответствующем поле обмена. Режим G проверяет повторяемость и возвращает исходную геометрию перед повторной настройкой. Эти записи получены без расчёта потенциала.

## Независимая проверка на user-X99

```bash
bash tools/reuse.sh
sha256sum tools/*.py >logs/analysis.sha256
python3 tools/domain.py --run >logs/domain.log
sha256sum tools/domain.py domain/domain.* domain/stem*.tsv >logs/domain.sha256
```

Перенести с M40 в `domain` из `work/synthetic` файлы `inputs.tsv`, `synthetic.tsv` и `synthetic.sha256`. Передать также перечень `work/series09/trace.sha256` и перечисленные в нём файлы новых моделей D, Q и W с сохранением путей относительно `work/series09`. Перенесённые ранее контроли остаются в части 00. В исходной серии данные передавались частями 01…07, каждая с проверкой сумм. Ниже дан вариант переноса за один раз.

```bash
(cd domain && sha256sum --quiet -c synthetic.sha256)
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
LC_ALL=C sort work/series09/trace.sha256 >work/series09.sha256
grep -F -x -v -f work/part00.sha256 work/series09.sha256 >work/part01.sha256
(cd work/series09 && sha256sum --quiet -c ../series09.sha256)
date -u >logs/analysis.utc
python3 tools/stress.py >logs/stress.log
for task in maps verify steps exchange crosscheck; do
    python3 tools/$task.py work/series09 >logs/$task.log
done
python3 tools/domain.py --verify >logs/overlap.log
date -u >logs/end.utc
python3 tools/evidence.py
```

Число заявленных общих ответов не включает кодирование отказов и стоимость согласования завершения возврата. В режиме Q отдельно используется проверка совпадения всех назначенных приходов. Сценарий `exchange.py` после окончания обучения считает также случаи, в которых штатный нулевой ответ W заранее следует из границ. Этот подсчёт не изменяет выполненный обмен.

Траектории, парные затраты и сводки хранятся в `steps.json`, `exchange.json`, `crosscheck.json`, сопоставление карт — в `maps.json`, проверка записей — в `verification.json`. Молчание в `grid.npz` обозначено 1600, допуск хранится отдельно в `grid.json`. В каталоге `domain` сохранены результаты расчёта по данным U05.07 и U05.08, сверка с 56 траекториями W основной серии и независимое воспроизведение 140 целочисленных серий. При формировании архивов проверяются контрольные суммы прежних и новых данных, каждый упакованный файл перечитывается.
