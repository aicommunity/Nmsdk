# U01. Проверка подачи импульсов до обучения

Проверка идёт через реальные классы PulseLib. Программа `probe.cpp` относится к измерительной части интеграционных испытаний. Новые обучающие компоненты размещаются в PulseLib. Условия заданы в [протоколе](Protocol.md) и [дополнении](Addendum.md).

## Состав измерений

- `cases.py` читает задержки Iris и контрольный паттерн R03. Полный список случаев создаётся один раз до запуска.
- `probe.cpp` запускает отдельный экземпляр NModel на каждый случай. В матричном варианте на каждый столбец приходится свой генератор и отдельный синапс. В двух контрольных предъявлениях Iris используются генераторы NNeuronLearner с выключенным обучением.
- `run.py` задаёт ограничение размера файлов и каталогов, проверяет свободное место перед каждым случаем и записывает параметры запуска. Вызывать на M40 в пределах отдельной рабочей папки. Для каждой серии нужно свободное имя, например `series05`.
- `verify.py` сравнивает пары прогонов, матрицы интервалов, зарегистрированные сигналы и заданные такты. В графе `levels_changed_vs_nominal` подсчитаны различающиеся отсчёты, в `measured_edges` — фронты. У двух соприкасающихся импульсов высокие уровни совпадают с номинальными при потере одного фронта.
- `audit.py` сопоставляет серии, проверяет коды завершения, такт остановки, положение в очереди событий, фактическое чтение сигнала и динамику синапса. Два последних прогона должны содержать файлы `*.read.csv`.
- `review.py` выполняет отдельную проверку первоначального архива на Elder-1. По измеренному состоянию синапса восстанавливается воздействие в каждом такте. Скрипт проверяет именно имена четырёх исходных серий.

## Повторение на сервере

Исходный каталог на M40 — `/media/user/Data/nmsdk-uni-20261229/U01`. Все действия выполнять в **новом** каталоге на том же разделе. Нужны Python 3.12, GCC 13, Qt 6.4.2, CMake 3.28, зависимости из `protocol/config.json` и исходные пакеты `packages`. Протокол защищён списком сумм. Не заменять в нём пути исходного опыта.

Следующий пример создаёт отдельную папку, восстанавливает пакеты с теми же ревизиями и собирает только необходимую диагностическую программу. Фрагмент CMake добавляется в копию дерева на сервере. Объекты прежних сборок не используются.

```bash
set -euo pipefail
A=/media/user/Data/nmsdk-uni-20261229/U01
test "$(hostname)" = M40
test "$(df -BG --output=avail "$A" | tail -1 | tr -dc '0-9')" -gt 50
D=$(mktemp -d /media/user/Data/nmsdk-uni-20261229/replay-U01-XXXXXXXX)
cd "$D"
mkdir -p protocol src/Bin/Configs logs/tmp raw
cp -r "$A/tools" "$A/packages" .
cp "$A"/protocol/{iris_delays.txt,waves51.csv,example.py,packages.sha256,commits.txt} protocol/
sha256sum -c --quiet protocol/packages.sha256
for file in packages/*.tgz; do tar -xzmf "$file" -C src; done
python3 -B tools/cases.py src/Tests/Integration/Data/LearnerModes/patterns.csv
cmp protocol/cases.json "$A/protocol/cases.json"
sed "s|$A|$D|g" "$A/protocol/config.json" > protocol/config.json
sha256sum protocol/{cases.json,iris_delays.txt,waves51.csv,example.py,commits.txt,config.json,packages.sha256} \
  tools/{Protocol.md,cases.py} src/Tests/Integration/Data/LearnerModes/patterns.csv \
  src/Libraries/Nmsdk-PulseLib/Core/{NDatasetBase.cpp,NDatasetMatrix.cpp,NPulseGenerator.cpp,NNeuronLearner.cpp} > protocol/frozen.sha256
bash tools/build.sh > logs/build.log 2>&1
for n in series05 series06; do python3 -B tools/run.py "$n" > "logs/$n.log"; done
python3 -B tools/verify.py series05 series06 comparison03
python3 -B tools/audit.py series05 series06 > logs/audit03.json
```

Восстановление исходного опыта отличается от повторения. Первые две серии записаны программой из `logs/attempt02/probe.cpp`, последующие две включают контроль чтения синапсом. Для новых повторений берётся последняя версия. Для проверки архива на Elder-1 выполнить `python3 -B review.py U01-evidence.tar.gz` в папке `/home/user/nmsdk-uni-20261229/U01`.

## Результат и границы

При подаче образцов подряд нулевой момент следующего образца может сместиться на один такт. На одной линии два импульса шириной 20 тактов различимы при наличии низкого уровня между ними. Для Iris № 51 передача задержек в секундах даёт иной фронт калибровочного входа, чем контрольный генератор. Сопоставление методов вести по фактически поданным импульсам. Проверка относится к регистрации сигналов, качество обучения в ней не оценивается.
