# U05.06. Итеративное согласование аксонных задержек

[Протокол и цели](Protocol.md) зафиксированы на M40 и user-X99 до предъявлений. Опорная серия — [U05.05](../Stem/README.md). Оставить данные U05.05 на обоих серверах доступными для чтения. Для повторения создать отдельные рабочие деревья с именем `U05-06` рядом с каталогами `U05-05`. Перенести пути к новой рабочей области в конфигурацию сборки. Существующие архивы и каталоги результатов не перезаписывать.

## Как читать записи

Первые цифры 12 и 16 в кодах R, I и P обозначают коэффициент обратной связи, последние две цифры — цель. D — прямое подключение. R использует однократную поправку U05.05. В I и P после каждого предъявления меняется не более одного звена каждого пути. В P работают шесть отдельных активных сегментов. Их сигналы потактово сравниваются с первым сегментом на той же линии до записи двух общих столбцов.

- `reference.tsv` в D содержит шесть измеренных моментов начала назначенных событий на контактах. Измерение выполнено при калибровке на собственной демонстрации.
- `alignment.tsv`, `adapt.tsv` в R сохраняют прежний формат. В I и P `iterations.tsv` содержит полные подпороговые записи с именами iter01, iter02 и далее. В `steps.tsv` на шаг приводятся номер, исходный сдвиг, новый сдвиг, признак завершения, шесть исходных длин, шесть измеренных моментов и шесть новых длин. Все длины в звеньях, время в тактах.
- `threshold.tsv` содержит перенесённый порог D, нижнюю и верхнюю границы интервала и собственный порог K2. Единица в последней графе означает отказ при выборе порога. Прочие файлы итогового приёмника имеют формат U05.05. Нулевой код выполнения программы подтверждает завершение записи, качество распознавания оценивается по картам.
- `RELAY_REFUSED` означает остановку настройки путей. Последующая проверка полноты рассчитана на фактически полученную серию с завершившейся настройкой всех путей. При отказах в другой серии нужно сохранить исходные журналы и учитывать причины отдельно.

## M40

Работать в новом каталоге `U05-06`. В `src` поместить исходники с зависимостями этой ревизии. Для сборки нужны среда U05.05, Qt 6 и генератор Unix Makefiles. Сохранить переводы строк LF. Сборку зависимостей можно начать до фиксации протокола.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Iterate
cp "$here"/{run.sh,evidence.py,replay.sh,build_replay.py} tools/
cp "$here/Protocol.md" protocol/
sed 's@U05-05@U05-06@g' ../U05-05/tools/build.sh >tools/build.sh
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini; do
    sed 's@U05-05@U05-06@g' "../U05-05/$f" >"$f"
done
sha256sum ../U05-05/{pre.sha256,work/series05/trace.sha256,U05-05-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/build.sh build01 Test_PulseLib_ActiveStem
bash tools/build.sh build02 Test_PulseLib_IterativeRelay Test_PulseLib_ActiveStem
```

Сверить контрольные суммы протокола на обоих серверах. Затем выполнить основную серию. Число одновременных заданий в последнем аргументе допускается от 1 до 12.

```bash
bash tools/run.sh build02 series06 12 >logs/series06.log 2>&1
```

Для дополнительной проверки взяты все 42 точки, найденные после расчёта дальней области D на первом новом наборе. Координаты в `replay.cpp` относятся к этой карте. Сценарий использует готовые объекты сборки и запускает повторные предъявления для D, I12 и I16 с собственным K2. Они не входят в обучение и первичную оценку.

```bash
bash tools/replay.sh >logs/replay.log 2>&1
python3 tools/evidence.py
```

## user-X99

До предъявлений скопировать из Iterate протокол в `protocol`, сценарии Python кроме `build_replay.py` в `tools`. Дополнить их модулями [Stem](../Stem), [equations.py](../equations.py) и [sweep.py](../Threshold/sweep.py) из U05.05. Требуются Python 3.10 или новее, NumPy и SciPy. В рабочей области нужны новые каталоги `logs` и `work`.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
cp ../U05-05/tools/{audit,stem,measure,grid,growth,equations,sweep,alignment}.py tools/
date -u >protocol/start.utc
sha256sum ../U05-05/{pre.sha256,work/series05.sha256,U05-05-comparison.tar.gz,work/series05/grid.npz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
```

Перенести с M40 файлы по списку `work/series06/trace.sha256`, сохранив пути относительно `work/series06`, а также сам список. Аналогично перенести файлы по списку `work/replay/replay.sha256` и сам список относительно `work/replay`. В исходной серии данные передавались частями 00…07. При передаче за один раз достаточно части 00. Для чистого повторения сводки выполнить команды по порядку.

```bash
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
LC_ALL=C sort work/series06/trace.sha256 >work/series06.sha256
cp work/series06.sha256 work/part00.sha256
(cd work/series06 && sha256sum --quiet -c ../series06.sha256)
(cd work/replay && sha256sum --quiet -c replay.sha256)
date -u >logs/analysis.utc
sha256sum tools/*.py >logs/analysis.sha256
python3 tools/pairs.py >logs/pairs.log
for t in maps verify steps bounds prediction crosscheck; do
    python3 tools/$t.py work/series06 >logs/$t.log
done
python3 tools/replay.py >logs/replay.log
date -u >logs/end.utc
python3 tools/evidence.py
```

Сценарий `verify.py` проверяет рост исходных дендритов, потенциалы и ответы. `steps.py` независимо восстанавливает все движения по записям. `bounds.py` и `prediction.py` проверяют полученные при последующем разборе оценки времени и числа правок. В `grid.npz` записаны времена первых разрядов по обоим порогам, 1600 означает отсутствие разряда. Состояние допуска хранится отдельно в `grid.json`. Сводные файлы — `work/series06/crosscheck.json`, `maps.json`, `steps.json` и `work/replay.json`. При создании архива проверяются состав, контрольные суммы прошлой и текущей серий и содержимое каждого упакованного файла.
