# U05.10. Повторная настройка при смене задержек

[Основной протокол](Protocol.md) зафиксирован на обоих серверах до новых предъявлений. Опорная серия — [U05.09](../Memory/README.md). [Расчёт на всей области центров](Centers.md) добавлен после начала основной серии. Сценарий `latency.py` дополнительно проверяет, как связаны изменения длин и моментов разряда. Старые рабочие деревья и архивы сохранить. Для повторения использовать новые каталоги `U05-10` рядом с доступными для чтения предыдущими сериями. При переносе потребуется согласовать абсолютные пути в конфигурации сборки.

## Обозначения

В записи T1213 рассматривается цель 13. Исходная обученная конструкция W1613 работает при F = 1,6. В устойчивой серии с первого предъявления устанавливается F = 1,2. В краткой серии при F = 1,2 выполняется первое предъявление, затем восстанавливается 1,6. Надпись T1613 соответствует обратному переходу. Коды B, R, C и P определены в протоколе. Управляющие решения принимает отдельный компонент PulseLib `Core/NRelayRecoveryLearner.h`. Каждое предъявление в активной серии включает новую запись из покоя.

В `steps.tsv` по порядку записаны сценарий, правило, номер предъявления, профиль обратной связи, этап, признак изменения, общая команда, подтверждение, сдвиги до и после шага, прежние длины, приходы, новые длины и состояние. Номер профиля 12 или 16 используется приёмником и журналом. Для обучения передаются времена приходов. Поле команды может быть отрицательным. На пробах и при возврате в нём стоит `NA`. Отсутствие сравнения или подтверждения обозначено −1 в соответствующем поле. Траектории обоих режимов проверяются на совпадение после полного независимого воспроизведения.

Файл `iterations.tsv` содержит все предъявления при настройке. В `before.tsv` записана проверка на новом F до адаптации с прежним порогом. Каталог P хранит результат адаптации, общий для P, R и B. Отдельный каталог C создаётся только при отличии конечной конструкции. Для каждого варианта сохраняются `design.txt`, `paths.tsv`, `threshold.tsv`, `trace.tsv` и `back.tsv`. Пороги записаны в порядке прежний K2, нижняя граница, верхняя граница, новый K2. При отказе в последнем поле стоит 1. В `trace.tsv` записаны 14 калибровочных проб и результаты при рабочих порогах на новом F. В `back.tsv` — реакции тех же путей после восстановления прежнего F без переобучения. Префиксы `f_` и `k_` означают прежний и новый K2 соответственно. Записи по тактам без заголовка имеют те же восемь полей, что в U05.09.

## Подготовка M40

Поместить исходники с зависимостями текущей ревизии в `src`. Требуется среда сборки U05.09 с переводами строк LF. Команды выполнять в корне нового каталога `U05-10`.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Recovery
cp "$here"/{run.sh,evidence.py} tools/
cp "$here/Protocol.md" protocol/
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-09@U05-10@g' "../U05-09/$f" >"$f"
done
sha256sum ../U05-09/{pre.sha256,work/series09/trace.sha256,U05-09-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/build.sh build01 Test_PulseLib_IntervalRelay
bash tools/build.sh build02 Test_PulseLib_RelayRecovery Test_PulseLib_IntervalRelay
```

В исходном запуске первая версия чтения контрольных путей остановилась до предъявлений. После проверки чтения конца файла целевая программа пересобрана как build03. Журнал и первоначальный исходник сохранены в `logs/failed01`, проверка чтения одной цели в `logs/probe01`. При воспроизведении из Git достаточно build02. Запуски обоих режимов используют одни и те же бинарные файлы.

## Подготовка user-X99

Скопировать из Recovery сценарии Python в `tools`, из Memory — `settings.py` и `steps.py`. Поместить `Protocol.md` в `protocol`, `Centers.md` в `domain`. Нужны Python 3.10 или новее, NumPy и SciPy.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p logs work/series10
date -u >protocol/start.utc
cp ../U05-09/tools/{audit,stem,measure,grid,growth,equations,sweep}.py tools/
cp ../U05-09/domain/stem{12,16}.tsv domain/
cp ../U05-09/protocol/bounds.tsv protocol/
sha256sum ../U05-09/{pre.sha256,work/series09.sha256,U05-09-comparison.tar.gz,work/series09/grid.npz,work/series09/steps.json,domain/domain.npz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
sha256sum tools/{steps,settings,replay,terminal,maps}.py >logs/checks01.sha256
sha256sum tools/*.py >logs/analysis.sha256
```

## Последовательность расчётов

Сверить суммы протокола и исходных материалов с реестром. На M40 провести целочисленный повтор. Число одновременных заданий в последнем аргументе от 1 до 12.

```bash
bash tools/run.sh build02 integer 6 >logs/integer.log 2>&1
(cd domain && tar -czf ../work/integers.tgz trace.sha256 T*/steps.tsv)
```

Передать `work/integers.tgz` на user-X99 в `work`. Проверить допуск до запуска активных сегментов.

```bash
tar -xkzf work/integers.tgz -C domain
(cd domain && sha256sum --quiet -c trace.sha256)
python3 tools/replay.py domain >logs/integer_checked.log
date -u >>logs/integer_checked.log
```

При успешной сверке вернуть `logs/integer_checked.log` на M40 и выполнить там следующие команды.

```bash
bash tools/run.sh build02 active 12 >logs/active.log 2>&1
python3 tools/evidence.py
```

Передать на user-X99 перечень `work/series10/trace.sha256` и перечисленные файлы с теми же относительными именами. В исходной серии данные передавались частями 01…08 с проверкой каждой части. Для передачи целиком достаточно одного перечня. На user-X99 завершить проверку.

```bash
(cd work/series10 && sha256sum --quiet -c trace.sha256)
cp work/series10/trace.sha256 work/part01.sha256
date -u >domain/centers.utc
sha256sum domain/{centers.utc,Centers.md} ../U05-07/domain/domain.npz ../U05-09/domain/domain.npz tools/centers.py >logs/centers.sha256
python3 tools/centers.py >logs/centers.log
date -u >logs/analysis.utc
for task in replay terminal maps latency crosscheck; do
    python3 tools/$task.py work/series10 >logs/$task.log
done
date -u >logs/end.utc
python3 tools/evidence.py
```

В `replay.json` поле `rollback_checks` считает проверки после возвратных шагов. В `crosscheck.json` поле `reset_tests` включает также решение перед началом возврата. В `reset_path_comparisons` учтены только сравнения длин при нулевом сдвиге. Числа отражают логические условия модели. В `terminal.json` приведена потактовая проверка и сверка K2. В `grid.npz` на переход сохранены десять карт, включая совпадающие варианты. Порядок задаётся в `grid.json`. Обозначение молчания 1600 требует отдельной проверки допуска. В `maps.json` объединены показатели четырёх нейронов на набор, в `latency.json` сопоставлены записи и карты отдельных нейронов. Сценарий `evidence.py` после записи архива перечитывает все его файлы и сверяет их с исходными данными.
