# U05.08. Совмещение общего сдвига и изменения аксонных путей

[Основной протокол](Protocol.md) зафиксирован на M40 и user-X99 до предъявлений. Опорная серия — [U05.07](../Stages/README.md). [Проверка объёма сообщения](Channel.md) добавлена отдельно после начала серии. Воспроизведение проводить на серверах в новых каталогах `U05-08` рядом с доступными для чтения предыдущими сериями. Сохранить готовые архивы и прежние рабочие деревья. При размещении копий в другом каталоге перенести пути в конфигурации сборки.

## Записи и сигналы

Серверы копируют одни и те же 100 контрольных моделей D, I и C из U05.07. Новые записи A, M и Q соответствуют политикам `EarlyGrowth`, `MaxDeficit` и `DeficitBand` компонента `NOverlappingRelayLearner`. В коде Q1213 число 12 соответствует коэффициенту 1,2, последние две цифры обозначают цель 13. Описание основной геометрии и записей см. в [U05.06](../Iterate/README.md). Длины измеряются в звеньях, время в тактах.

Для каждой настройки `signals.tsv` содержит номер предъявления и общее сообщение. В A передаётся наличие запроса, в M — максимальная потребность в сдвиге, в Q — максимум числа двоичных разрядов локальных запросов. Значение −1 означает утрату события. В `steps.tsv` записаны номер предъявления, сдвиги до и после шага, признак подтверждения, исходные длины шага, измеренные приходы и новые длины. Каждая из трёх последних групп содержит шесть значений.

Сопоставление с `NActiveStemLearner::Fit` выполняется после завершения настройки по сохранённой первой демонстрации. В журнале `FIT_MATCH` подтверждает совпадение конструкции и сдвига. `RELAY_PASS` фиксирует завершение записи. При `RELAY_REFUSED` сохранить журналы, `refused.txt` и доступную часть траектории. Полный контроль архивов рассчитан на данную серию с завершившимися настройками. Допуск K2 и результаты распознавания учитываются отдельно.

## M40

В новый каталог `src` поместить исходники с зависимостями данной ревизии и переводами строк LF. Нужна среда сборки U05.07. Команды выполнять в корне нового каталога `U05-08`. Сборку зависимостей разрешается начать до фиксации протокола.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Overlap
cp "$here"/{run.sh,evidence.py,reuse.sh,build_vectors.py} tools/
cp "$here/Protocol.md" protocol/
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-07@U05-08@g' "../U05-07/$f" >"$f"
done
sha256sum ../U05-07/{pre.sha256,work/series07/trace.sha256,U05-07-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/build.sh build01 Test_PulseLib_StagedRelay
bash tools/build.sh build02 Test_PulseLib_OverlappingRelay Test_PulseLib_StagedRelay
```

Сверить суммы протокола на двух серверах. Число одновременных заданий в последнем аргументе от 1 до 12. Независимую проверку компонента на целочисленных данных можно выполнять одновременно с основной серией.

```bash
bash tools/reuse.sh
bash tools/run.sh build02 series08 12 >logs/series08.log 2>&1
python3 tools/build_vectors.py >logs/synthetic-build.log 2>&1
(cd work/synthetic && runtime/Test_PulseLib_OverlapSynthetic >stdout.log 2>stderr.log && sha256sum synthetic.tsv >synthetic.sha256)
python3 tools/evidence.py
```

Для `synthetic.cpp` используются флаги и объекты второй сборки. Измерений приёмника в этой проверке нет. Перед записью проверяются бюджет и сохранение последней предъявленной структуры при отказе. В `synthetic.tsv` приведены 10 816 комбинаций двух путей и восемь примеров с семью путями для каждого из трёх правил. Поле history задаёт последовательность строк с разделителем `;`. В строке через запятую записаны сдвиг перед правкой, сообщение и текущие длины.

## user-X99

В рабочем каталоге создать папки `protocol`, `logs`, `tools`, `work` и `domain`. Из Overlap скопировать в `tools` сценарий `reuse.sh` и файлы Python, за исключением `build_vectors.py`. Поместить `Protocol.md` в `protocol`, `Channel.md` в `domain`. Нужны Python 3.10 или новее, NumPy и SciPy.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -ge 42
cp ../U05-07/tools/{audit,stem,measure,grid,growth,equations,sweep}.py tools/
date -u >protocol/start.utc
sha256sum ../U05-07/{pre.sha256,work/series07.sha256,U05-07-comparison.tar.gz,work/series07/grid.npz,work/series07/steps.json,domain/domain.npz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/reuse.sh
sha256sum tools/*.py >logs/analysis.sha256
sha256sum ../U05-07/domain/domain.npz tools/domain.py tools/settings.py >logs/domain.sha256
date -u >logs/domain.utc
python3 tools/domain.py --run >logs/domain.log
date -u >domain/channel.utc
sha256sum domain/{Channel.md,channel.utc} >logs/channel.sha256
python3 tools/channel.py >logs/channel.log
```

Перенести с M40 в `domain` файлы `work/synthetic/synthetic.tsv` и `work/synthetic/synthetic.sha256`. Передать также перечень `work/series08/trace.sha256` и перечисленные в нём файлы новых моделей A, M и Q с сохранением путей относительно `work/series08`. Перенесённые ранее контроли остаются в части 00. В исходной серии данные передавались частями 01…10, каждая с проверкой сумм. Ниже дан вариант переноса за один раз.

```bash
(cd domain && sha256sum --quiet -c synthetic.sha256)
python3 tools/domain.py --vectors >logs/vectors.log
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
LC_ALL=C sort work/series08/trace.sha256 >work/series08.sha256
grep -F -x -v -f work/part00.sha256 work/series08.sha256 >work/part01.sha256
(cd work/series08 && sha256sum --quiet -c ../series08.sha256)
date -u >logs/analysis.utc
for task in maps verify steps costs crosscheck; do
    python3 tools/$task.py work/series08 >logs/$task.log
done
python3 tools/domain.py --verify >logs/overlap.log
date -u >logs/end.utc
python3 tools/evidence.py
```

Траектории, парные затраты и сводки хранятся в `steps.json`, `costs.json`, `crosscheck.json`, сопоставление карт — в `maps.json`, проверка записей — в `verification.json`. Молчание в `grid.npz` обозначено 1600, допуск хранится отдельно в `grid.json`. В каталоге `domain` сохранены результаты расчёта по данным U05.07, сверка с 200 траекториями основной серии, сопоставление целочисленных примеров и отдельная проверка объёма сообщения. При формировании архивов проверяются контрольные суммы прежних и новых данных, каждый упакованный файл перечитывается.
