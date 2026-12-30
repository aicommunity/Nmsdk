# U05.11. Выбор сдвига при ограниченном времени реакции

[Протокол](Protocol.md) опирается на [U05.10](../Recovery/README.md). Начальные состояния W, профили проведения, опорные времена D и группа из четырёх нейронов на набор сохранены. Рассматривается устойчивая смена режима. В T1213 указаны конечный коэффициент 1,2 и номер цели 13, прежний коэффициент равен 1,6. Порядок переходов, единицы измерения и схема испытаний описаны в протоколе. Все расчёты и сборки проводить на серверах в отдельных каталогах U05-11 рядом с доступными для чтения предыдущими сериями.

## Устройство серии

Компонент `Core/NRelayWindowLearner.h` в PulseLib получает времена приходов и выбирает один ориентир после двух устойчивых проб. У A00 сдвиг минимален. Для E01 и E20 минимизируется число изменений длин, для T01 и T20 — число предъявлений. Суффикс задаёт допустимую прибавку к минимальному сдвигу в тактах. При нулевой прибавке критерии совпадают. Во всех пяти сериях повторены сами предъявления и правки. Отдельная калибровка K2 и проверка конечных состояний выполняются один раз на каждую различную полученную конструкцию при заданном переходе.

В `steps.tsv` записаны вид перехода, правило, номер предъявления, профиль обратной связи, этап, признак изменения, сообщение выбора h, подтверждение, сдвиги до и после шага, длины до шага, приходы, длины после шага и состояние. Отсутствие сигнала обозначено NA, отсутствие сравнения или подтверждения — −1. Метке steady_E01_03 соответствует третье предъявление E01. Содержимое `iterations.tsv`, `before.tsv`, `design.txt`, `paths.tsv`, `threshold.tsv`, `trace.tsv` и `back.tsv` соответствует [U05.10](../Recovery/README.md). Прежний K2 относится к начальной W. Вариант k2 использует калибровку после адаптации на новом режиме также при возврате к прежнему F.

## Подготовка M40

Разместить исходники с зависимостями текущей ревизии в `src`. Сохранить LF в сценариях и протоколе. При сравнении исходников с Git привести переводы строк к LF. Нужна среда сборки U05.10. При переносе рабочего дерева согласовать абсолютные пути в конфигурации и протоколе запуска. Для контрольных сумм входных данных требуются ранее сохранённые архивы. Команды выполнять из нового каталога U05-11.

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Window
cp "$here"/{run.sh,evidence.py} tools/
cp "$here/Protocol.md" protocol/
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini tools/build.sh; do
    sed 's@U05-10@U05-11@g' "../U05-10/$f" >"$f"
done
sha256sum ../U05-10/{pre.sha256,work/series10/trace.sha256,U05-10-native.tar.gz} ../U05-09/work/series09/trace.sha256 >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
bash tools/build.sh build01 Test_PulseLib_RelayRecovery
bash tools/build.sh build02 Test_PulseLib_RelayWindow Test_PulseLib_RelayRecovery
```

Первая сборка подготавливает зависимости. В исходной серии её начали с исходниками U05.10, цель RelayWindow добавили к моменту второй сборки. Обе серии предъявлений используют бинарный файл второй сборки. Программа включается явно и не входит в стандартный запуск тестов.

## Подготовка user-X99

В новом каталоге U05-11 переменной `here` задать путь к этому каталогу исходников Window. Восстановление импульсов, расчёт потенциалов, сканирование и чтение предыдущих наблюдений используют проверенные модули из U05.10. Копии `prior_*.py` соответствуют неизменённым модулям [Recovery](../Recovery/).

```bash
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p protocol tools logs domain work/series11
date -u >protocol/start.utc
cp "$here/Protocol.md" protocol/
cp "$here"/*.py tools/
cp ../U05-10/tools/{audit,stem,measure,grid,growth,equations,sweep,steps,settings}.py tools/
for f in replay terminal maps; do cp ../U05-10/tools/$f.py tools/prior_$f.py; done
cp ../U05-10/domain/stem{12,16}.tsv domain/
cp ../U05-10/protocol/bounds.tsv protocol/
sha256sum ../U05-10/{pre.sha256,domain/trace.sha256,domain/centers.npz,work/series10/trace.sha256,U05-10-comparison.tar.gz,work/series10/grid.npz,work/series10/grid.json} ../U05-09/{work/series09.sha256,work/series09/grid.npz,work/series09/steps.json,domain/domain.npz} ../U05-07/domain/domain.npz >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
sha256sum tools/{replay,centers,terminal,maps,prior_maps,prior_terminal,prior_replay}.py >logs/checks01.sha256
sha256sum tools/*.py >logs/analysis.sha256
```

## Последовательность проверки

Сверить SHA-256 протокола на двух узлах и суммы прежних архивов с реестром. Затем на M40 выполнить целочисленную серию.

```bash
bash tools/run.sh build02 integer 6 >logs/integer.log 2>&1
(cd domain && tar -czf ../work/integers.tgz trace.sha256 T*/steps.tsv)
```

Передать `work/integers.tgz` в `work` на user-X99. Там проверить каждую правку и для сравнения независимо перебрать все допустимые сдвиги.

```bash
tar -xkzf work/integers.tgz -C domain
(cd domain && sha256sum --quiet -c trace.sha256)
sha256sum --quiet -c logs/checks01.sha256
python3 tools/replay.py domain >logs/integer_checked.log
date -u >>logs/integer_checked.log
```

При положительном результате вернуть `logs/integer_checked.log` на M40 и выполнить команды ниже. Параллельно на user-X99 разрешён дополнительный расчёт по всем центрам командой `python3 tools/centers.py >logs/centers.log`.

```bash
bash tools/run.sh build02 active 12 >logs/active.log 2>&1
python3 tools/evidence.py
```

Передать с M40 на user-X99 из `work/series11` перечень `trace.sha256` и перечисленные файлы с теми же относительными именами. В исходном запуске передача шла пятью частями с проверкой каждой. При передаче целиком достаточно одного перечня. На user-X99 выполнить команды ниже после завершения расчёта по центрам.

```bash
(cd work/series11 && sha256sum --quiet -c trace.sha256)
cp work/series11/trace.sha256 work/part01.sha256
date -u >logs/reserve.utc
sha256sum tools/reserve.py domain/centers.npz >logs/reserve.sha256
python3 tools/reserve.py >logs/reserve.log
sha256sum --quiet -c logs/reserve.sha256
date -u >logs/analysis.utc
for task in replay terminal maps crosscheck; do
    python3 tools/$task.py work/series11 >logs/$task.log
done
date -u >logs/end.utc
python3 tools/evidence.py
```

Сценарий `reserve.py` добавлен после целочисленного сравнения. Он объясняет наблюдаемое совпадение результатов при запасе в один и двадцать тактов, используя исходные задержки. В исходной серии его контрольная сумма сохранена отдельно после формирования `logs/analysis.sha256`. Это дополнительный анализ. Для воспроизведения основного сравнения он не требуется.

## Как читать результаты

В `domain/replay.json` и `work/series11/replay.json` приведены решения для каждого предъявления, итоговые затраты и сверка с A00. В `domain/centers.json` и `centers.npz` записано отдельное сравнение на всей области центров. В `terminal.json` поле aliases указывает первый каталог с совпадающими длинами и сдвигом. Показатель translated_records относится к парам прямых записей с одинаковыми порогами. В `grid.npz` первый индекс каждой матрицы соответствует перечню scenarios в `grid.json`. Координаты сетки заданы индексами x − 41, y − 81. Значение 1600 обозначает отсутствие разряда или отказ калибровки, поэтому проверять также поле admitted. В cells входят совпавшие варианты, в unique_cells каждый набор длин учтён один раз для каждого сочетания режима и способа задания порога.

В `maps.json` индивидуальные разряды сопоставлены с A00 для той же пары режима и порога. Групповой ответ определяется первым разрядом любого из четырёх нейронов. Поля left_misses и right_misses упорядочены по поправке −1, 0, +1 к соответствующей границе каждой группы. При этой диагностике меняют критерий регистрации ответа, пороги сохранены. В `crosscheck.json` приведены затраты на обмен для указанной в сценарии схемы передачи сообщений. Архивы на серверах содержат упорядоченные перечни с SHA-256. После упаковки каждый файл архива перечитывается и проверяется.
