# U05.18–U05.20. Фиксированный набор адресных путей

[Протокол и сводка прежних серий](Protocol.md) · [перенос](Transfer.md) · [вклад механизмов и ограничения](Conclusion.md)

Использовать отдельные каталоги на M40 и user-X99 с прежними условиями [U03](../../U03/README.md). На рабочем компьютере ничего запускать не требуется. На M40 нужна сборка текущего дерева с PulseLib 48ff888e86, на user-X99 использованы Python 3.10.12, NumPy 2.2.6 и SciPy 1.15.3. Сырые записи и контрольные суммы хранятся на серверах. Повторять в новых каталогах, не перезаписывая исходные наборы. Установить LC_ALL=C.UTF-8, PYTHONDONTWRITEBYTECODE=1, OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1. Создать tools, logs/tmp, protocol, work, на M40 также runtime/Release. Передать туда исходники этого каталога в tools, на user-X99 добавить [equations.py](../equations.py).

## Подготовка

В полном дереве src на M40 использованы параметры protocol/config.json, runtime/Release/NeuroModelerConsole.ini и tools/build.sh из U05-17 с заменой имени каталога на U05-18. Исходная сборка Test_PulseLib_Unified прошла под номером build01. В пробной сборке build02 чтение строки перехватывал оператор потокового ввода. Явное обращение к std::operator>> в build03 устранило ошибку до открытия данных. В новом каталоге выполнить сборку обеих целей.

```bash
bash tools/build.sh build01 Test_PulseLib_Unified Test_PulseLib_Scope
```

Отдельно выполнить на user-X99 подготовку и пробную серию. Указано начальное число исходной генерации. Для независимого повторения исключить этот аргумент и сохранить новое число и контрольные суммы. Все методы фиксируются до открытия результатов.

```bash
python3 tools/cases.py protocol/data 85937653297222198645048249601001572684815236283105700068944274863757958964510
python3 tools/score.py dev 4
python3 tools/score.py tune 8
python3 tools/pilot.py
```

Воспроизведение Iris и G/H выполняется по U03 на прежних данных U02 в отдельном каталоге history/check с Test_PulseLib_Unified. Два самостоятельных архива history-native.tar.gz и history-packet.tar.gz включают журналы и команды.

## Перенос и исключение операций

Для каждой серии по очереди задать g=transfer, затем g=removal. На user-X99 выполнить следующие команды.

```bash
/usr/bin/time -v -o logs/$g.time nice -n 8 python3 tools/score.py "$g" 16 >logs/$g.txt
sha256sum work/$g/* >logs/$g.sha256
python3 tools/report.py "$g"
python3 tools/validate.py prepare "$g"
python3 tools/boundary.py "$g" prepare
```

Только для removal выполнить также `python3 tools/insert.py calculate` и `python3 tools/insert.py prepare`. Передать на M40 входные файлы .txt с сохранением путей work/native-$g, work/edges-$g и для второй серии work/insert-removal. На M40 выполнить обычную и дополнительные проверки. Для пробной серии требуется только prepare и verify через validate.py и запуск native.sh с аргументом dev.

```bash
bash tools/native.sh "$g" 10
sed 's@work/native-@work/edges-@' tools/native.sh >tools/edges.sh
bash tools/edges.sh "$g" 3
if test "$g" = removal; then
    sed 's@work/native-@work/insert-@' tools/native.sh >tools/insert.sh
    bash tools/insert.sh removal 2
fi
```

Вернуть на user-X99 по тем же относительным путям final.txt, steps.txt, trace.tsv, timing.log в подкаталогах каждой записи. Затем выполнить сверку.

```bash
set -eo pipefail
python3 tools/validate.py verify "$g" | tee logs/verified-$g.txt
python3 tools/boundary.py "$g" verify | tee logs/edges-$g.txt
if test "$g" = removal; then
    python3 tools/insert.py verify | tee logs/insert.txt
    python3 tools/contribution.py
fi
```

Проверки в Python используют assert, оптимизацию интерпретатора не включать. В work/transfer и work/removal файлы семейств 001…160 содержат исходные и все промежуточные состояния, причины остановок, границы порогов, первые ответы, запасы и расходы. В work/transfer.json и work/removal.json ключи K0, K1, K2 описывают калибровку, n — счётчики, exposures — знаменатели после допуска. Вектор costs содержит число предъявлений, число структурных проб, число испытанных состояний, затем последовательно итоговые количества, максимумы, добавления и удаления по тройкам «сегменты дендритов, контакты, звенья передачи». Для B и C проверяется восстановление. Электрическая модель до первого разряда общая для всех вариантов. Сценарий contribution.py учитывает семь пар, коррекцию Холма и границы, вычисленные по уже сохранённым максимумам. Первичные результаты не зависят от позднего описательного анализа.

[evidence.py](evidence.py) предназначен для упаковки исходной пары каталогов U05-18 с сохранёнными pre.sha256, next.sha256, build.sha256, журналами сборок и сверок. В архивах U05-18-20-native.tar.gz и U05-18-20-comparison.tar.gz для проверки служит contents.sha256. Распаковывать каждый архив отдельно.
