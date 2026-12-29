# U05.07. Раздельная настройка сдвига и длин аксонных путей

[Протокол](Protocol.md) зафиксирован на M40 и user-X99 до предъявлений. Опорная серия — [U05.06](../Iterate/README.md). Для повторения создать на каждом сервере пустой каталог `U05-07` в отдельной рабочей области, рядом с доступными для чтения каталогами `U05-06` и `U05-05`. Указать новую рабочую область в путях сборки. Готовые архивы и прежние результаты сохранять.

## Обозначения и файлы

D обозначает прямое подключение. I — одновременное изменение сдвига и длин по U05.06. Варианты B и C используют `NStagedRelayLearner`. Первый определяет необходимость общего сдвига по опозданию на пути из одного звена, второй сравнивает опоздание с доступным укорочением. В обоих случаях изменение длин и увеличение сдвига происходят на разных шагах. В коде C1213 число 12 соответствует коэффициенту 1,2, а 13 обозначает номер цели.

- В `reference.tsv` записаны времена прихода назначенных импульсов при прямом подключении. Формат `iterations.tsv`, `steps.tsv` и файлов приёмника приведён в [описании U05.06](../Iterate/README.md). Новые расчёты начинаются с D13…D20. Для целей 01…12 используются проверенные записи D, I12 и I16 из U05.06. Сценарий `reuse.sh` копирует 264 файла для 36 моделей и сверяет копии с обоими перечнями контрольных сумм.
- При запуске каждого нового варианта программа проверяет правила изменения сдвига, подтверждение согласования, поведение при пропуске события и соблюдение пределов. `RELAY_PASS` фиксирует завершение записи. При `RELAY_REFUSED` сохранить журналы, `refused.txt` и траекторию. Полная сверка ниже рассчитана на завершившиеся настройки. Допустимость порога и ошибки распознавания учитываются отдельно.
- [Дополнительный расчёт](Domain.md) введён после начала основной серии. В каталоге `domain` сохраняются входные таблицы U05.05, параметры, число предъявлений и правок для каждого возможного обучающего образца. В `work/series07/grid.npz` оси имеют иной смысл. Там каждая пара обозначает проверочный стимул для уже настроенных приёмников.

## M40

Поместить исходники с зависимостями в `src` с переводами строк LF. Использовать окружение U05.06 с Qt 6. Команды выполнять в корне нового каталога.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Stages
cp "$here"/{run.sh,evidence.py,reuse.sh} tools/
cp "$here/Protocol.md" protocol/
sed 's@U05-06@U05-07@g' ../U05-06/tools/build.sh >tools/build.sh
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini; do
    sed 's@U05-06@U05-07@g' "../U05-06/$f" >"$f"
done
sha256sum ../U05-06/{pre.sha256,work/series06/trace.sha256,U05-06-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/build.sh build01 Test_PulseLib_IterativeRelay
bash tools/build.sh build02 Test_PulseLib_StagedRelay Test_PulseLib_IterativeRelay
```

Сверить контрольные суммы протокола с user-X99. Первый этап сборки зависимостей разрешён заранее. Число одновременных заданий в последнем аргументе от 1 до 12.

```bash
bash tools/reuse.sh
bash tools/run.sh build02 series07 12 >logs/series07.log 2>&1
python3 tools/evidence.py
```

## user-X99

До предъявлений создать каталоги `protocol`, `logs`, `tools`, `work` и `domain`. Из Stages подготовить файлы `protocol/Protocol.md`, `tools/*.py`, `tools/reuse.sh` и `domain/Domain.md`. Требуются Python 3.10 или новее, NumPy и SciPy.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
cp ../U05-06/tools/{audit,stem,measure,grid,growth,equations,sweep}.py tools/
date -u >protocol/start.utc
sha256sum ../U05-06/{pre.sha256,work/series06.sha256,U05-06-comparison.tar.gz,work/series06/grid.npz,work/series06/steps.json} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/reuse.sh
cp ../U05-05/work/series05/stem{12,16}.tsv domain/
date -u >domain/start.utc
sha256sum domain/* >logs/domain.sha256
sha256sum tools/*.py >logs/analysis.sha256
python3 tools/domain.py >logs/domain.log
python3 tools/costs.py --domain >logs/formula.log
```

С M40 перенести список `work/series07/trace.sha256` и файлы из него для 104 новых моделей, сохраняя пути относительно `work/series07`. Исключить 36 моделей из `work/part00.sha256`. В исходной серии передача шла девятью частями с проверкой каждой. Ниже дан вариант переноса за один раз.

```bash
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
LC_ALL=C sort work/series07/trace.sha256 >work/series07.sha256
grep -F -x -v -f work/part00.sha256 work/series07.sha256 >work/part01.sha256
(cd work/series07 && sha256sum --quiet -c ../series07.sha256)
date -u >logs/analysis.utc
for task in maps verify steps costs crosscheck; do
    python3 tools/$task.py work/series07 >logs/$task.log
done
python3 tools/domain.py --verify >logs/overlap.log
date -u >logs/end.utc
python3 tools/evidence.py
```

В `verification.json` приведена сверка записей и перенесённых данных. В `steps.json` и `costs.json` приведены траектории и затраты, в `maps.json` и `crosscheck.json` — сопоставления карт и ответов. Молчанию в массивах первых разрядов соответствует 1600. Допуск проверяется отдельно по `grid.json`. В `domain/checked.json` записан результат сравнения расчёта с предъявлениями. Для обеих архивных копий `evidence.py` проверяет состав серии, сверяет контрольные суммы и после упаковки перечитывает каждый файл.
