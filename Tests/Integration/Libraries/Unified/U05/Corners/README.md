# U05.04. Обучение порога по границам временного допуска

В [протоколе](Protocol.md) заданы циклы и критерии. [Компонент PulseLib](../../../../../../Libraries/Nmsdk-PulseLib/Docs/UnifiedLearning.ru.md) принимает дополнительные положительные предъявления с допустимыми сдвигами. Обозначение V20nn сохраняет профиль [U05.03](../Width/README.md), две последние цифры задают номер цели. Стенд [test.cpp](test.cpp) и предыдущая серия используют [общую процедуру измерения](../WidthExperiment.h).

## Повтор на M40

Рабочий каталог U05-04 разместить рядом с U05-03. В новом `src` требуется дерево текущей ревизии со всеми подмодулями. Условия сборки описаны в [U03](../../U03/README.md). На обоих серверах до первого предъявления сохранить протокол и его контрольную сумму. Исходные данные U05-03 используются только для чтения. Первичная сборка зависимостей может выполняться заранее.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
here=src/Tests/Integration/Libraries/Unified/U05/Corners
date -u >protocol/start.utc
cp "$here/Protocol.md" protocol/
cp "$here"/{run.sh,regression.sh,evidence.py} tools/
sed 's@U05-03@U05-04@g' ../U05-03/tools/build.sh >tools/build.sh
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini; do
    sed 's@U05-03@U05-04@g' "../U05-03/$f" >"$f"
done
sha256sum ../U05-03/{pre.sha256,work/series03/trace.sha256,U05-03-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
bash tools/build.sh build01 Test_PulseLib_ResponseWidth
bash tools/build.sh build02 Test_PulseLib_ToleranceThreshold Test_PulseLib_ResponseWidth
bash tools/regression.sh
bash tools/run.sh build02 series04 8 V20{01..24}
python3 tools/evidence.py
```

[Проверка прежнего стенда](regression.sh) выполняется в отдельном каталоге `work/regression02`. Для A01 и V2005 сравниваются все семь файлов с записями U05.03. Каталоги программы и журналов предъявлений должны быть раздельными. В основной серии для V2001–V2008 дополнительно сравниваются пробы роста, геометрия, восстановление и ответы K1. Запускать стенды только на серверах.

[Сценарий серии](run.sh) сохраняет в `work/series04` семь файлов данных на модель. В `threshold.tsv` записаны три последовательные тройки чисел для K1, K2, K3. В каждой тройке указаны нижняя граница, верхняя граница и порог. Вместо отклонённого решения ставится 1. В `trace.tsv` названия без префикса означают измерение при подавленном разряде. Префиксы `k1_`, `k2_`, `k3_` относятся к фактическим разрядам. Углы записываются как `corner5_mp`, где для цели 05 знак m обозначает сдвиг на −20 тактов, p на +20, сначала для x, затем для y.

## Независимая сверка на user-X99

В новом каталоге U05-04 до испытаний подготовить протокол. Переменная `here` указывает на копию этой папки в дереве исходных текстов. При передаче отдельных файлов сохранить такое же размещение сценариев в `tools`.

```bash
set -euo pipefail
mkdir -p protocol tools logs work/series04
date -u >protocol/start.utc
cp "$here/Protocol.md" protocol/
cp "$here"/{grid,audit,growth,measure,margin,crosscheck,evidence}.py "$here/../equations.py" "$here/../Threshold/sweep.py" tools/
sha256sum ../U05-03/{pre.sha256,work/series03.sha256,U05-03-comparison.tar.gz,work/series03/grid.npz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
```

Передать между серверами файлы `*.tsv` и `design.txt` всех 24 нейронов с сохранением каталогов. Контрольные суммы из M40 `work/series04/trace.sha256` разделить на три списка по восемь нейронов, пути отсчитывать от `work/series04`. На принимающей стороне проверить каждый список. Для воспроизведения из архива ниже показано разделение готового списка командой split. Если три списка уже переданы, пропустить эту команду.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
LC_ALL=C sort -k2 work/series04/trace.sha256 | split -a 2 --numeric-suffixes=1 -l 56 --additional-suffix=.sha256 - work/part
cat work/part0[123].sha256 | LC_ALL=C sort >work/series04.sha256
test "$(wc -l <work/series04.sha256)" = 168
(cd work/series04 && sha256sum --quiet -c ../series04.sha256)
date -u >logs/analysis.utc
sha256sum tools/*.py >logs/analysis.sha256
for step in growth audit measure grid margin crosscheck; do
    python3 "tools/$step.py" work/series04 >"logs/$step.log" 2>&1
done
date -u >logs/end.utc
python3 tools/evidence.py
```

[Проверка роста](growth.py) восстанавливает измерения и последовательность изменений. [Проверка по уравнениям](audit.py) пересчитывает потенциалы, обе границы, пороги и первые разряды. [Анализ измерений](measure.py) проверяет входы и объединяет выходы потактово. [Полная сетка](grid.py) сохраняет массивы `grid.npz` с индексами (номер правила от нуля, x−41, y−81). Такт 1600 означает молчание или отказ, состояние допуска хранится отдельно. Файл `grid-errors.tsv` содержит координаты ошибок. [Численные запасы](margin.py) вычисляются при неизменных порогах. [Сопоставление](crosscheck.py) разделяет использованные при обучении и остальные точки, проверяет полноту и сводит результаты. [Упаковка](evidence.py) читает созданные архивы и сверяет содержимое каждого файла с контрольной суммой.

## Дополнительный анализ после испытаний

[Сценарий](diagnostics.py) читает файлы `grid.npz`, `grid.json` и `margin.json` архива сравнения. На user-X99 выполнить `python3 "$here/diagnostics.py" work/series04`. Выводятся числа пар в каждой области, число реакций в промежутке 20 < d < 60 для трёх правил, изменения K2 относительно K1 и наименьшие численные запасы. В конце перечислены сдвиги, дающие слабейший пик на собственном квадрате. Это описание сохранённых карт, не входящее в критерий приёмки. Новые пороги по ним не вычисляются.
