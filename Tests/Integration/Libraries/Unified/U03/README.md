# U03. Проверка многовходовых временных паттернов

[Протокол](Protocol.md) задаёт состав контроля и допуски до расчётов. [Описание компонента](../../../../../Libraries/Nmsdk-PulseLib/Docs/UnifiedLearning.ru.md) определяет соглашения о времени и адресах. Сборка и все расчёты выполняются только на исследовательских серверах. Цель CMake `Test_PulseLib_Unified` собирается по явному запросу.

## Условия повторения

В каталоге `nmsdk-uni-20261229` на M40, user-X99 и Elder-1 использовать **новое** имя опыта, например `U03-repeat01`. Существующие U01, U02 и U03 оставить без изменений. Все дальнейшие команды исполнять в новом каталоге конкретного сервера. Для каждой команды проверять код завершения. Применять Python 3.12 без оптимизации. Записать версии модулей, контрольные суммы входов, журнал и код возврата каждого запуска.

```bash
set -euo pipefail
mkdir U03-repeat01
cd U03-repeat01
mkdir -p protocol logs/tmp tools work summary
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ulimit -c 0
(cd ../U02 && sha256sum --quiet -c frozen.sha256)
```

Сверить суммы самих списков frozen.sha256 с протоколом. На M40 нужна копия данного состояния Nmsdk со всеми зафиксированными подмодулями в `src`, включая Bin. В исходной проверке использованы пакеты U01 с заменой файлов регистрации, новых файлов компонента, CMakeLists.txt каталога Tests/Integration/Libraries и этого каталога U03. Не переносить добавленные вручную цели из дерева U01. На двух остальных узлах достаточно файлов, указанных ниже.

## Однолинейные пачки, подготовка на user-X99

Скопировать [packets.py](packets.py) в tools. Входные файлы групп и пачек берутся из ../U02/work. Выполнить `python3 tools/packets.py prepare`. Передать на M40 только `work/packet-input.txt` в одноимённый файл нового опыта. Эталон `work/packet-ref.json` оставить на user-X99. Контрольная сумма передаваемого файла SHA-256 равна `dba5de0afe07bd48aa508eb9e5436a25058bdab6108f922bd9bdd0fa36abe209`.

## Сборка и проверки на M40

Используются зависимости и параметры компиляции U01, в том числе локальные каталоги Qt и GoogleTest. Изменить только пути опыта. Для сборки требуется более 50 ГиБ свободного места.

```bash
mkdir -p runtime/Release
cp src/Tests/Integration/Libraries/Unified/U03/{iris.py,build.sh} tools/
sed "s@/U01/@/$(basename "$PWD")/@g" ../U01/protocol/config.json >protocol/config.json
sed "s@/U01/@/$(basename "$PWD")/@g" ../U01/runtime/Release/NeuroModelerConsole.ini >runtime/Release/NeuroModelerConsole.ini
bash tools/build.sh build01 Test_PulseLib_Unified
export QT_QPA_PLATFORM=offscreen
exe="$PWD/runtime/Release/Test_PulseLib_Unified"
python3 tools/iris.py prepare
python3 tools/iris.py run iris01 "$exe"
mkdir work/general01 work/packet01
(cd work/general01 && TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture" "$exe" general >run.log 2>&1)
(cd work/packet01 && TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture" "$exe" packet ../packet-input.txt packet-out.txt >run.log 2>&1)
```

В отчёте `work/iris01/report.json` требуется ok=true и 39 наблюдений без изменения входов. В `work/general01/run.log` проверить запись 24 фронтов, два прохода по 10 240 отсчётов, четыре обнаружения без ложных ответов в каждом проходе, отдельное смещение на 37 тактов и отклонение прерванного предъявления. При повторном показе стенд явно устанавливает номер строки источника. Сброс времени сам по себе его не возвращает.

Передать `work/packet01/packet-out.txt` с M40 в `work/packet-out.txt` на user-X99. Там выполнить `python3 tools/packets.py verify`. В `summary/packet.json` проверить ok=true, 96 настроек, 330 проб, 89 порогов, 7 отказов и 3 738 совпадений первого ответа или молчания. Сравнение проводится с решениями U02. Отдельная серия с известной целью не включена.

## Независимый контроль на Elder-1

Положить в tools файлы [oracle.cpp](oracle.cpp) и [MultiInputPattern.h](../../../../../Libraries/Nmsdk-PulseLib/Core/MultiInputPattern.h). Проверить все двоичные записи на двух линиях за восемь тактов для трёх заданных последовательностей фронтов.

```bash
g++ -std=c++17 -O2 -Wall -Wextra -pedantic tools/oracle.cpp -o work/oracle
work/oracle | tee logs/oracle01.log
```

Ожидаемая строка — `records=65536 steps=524288 hits=13568 differences=0`.

## Первая серия 29 декабря 2026 года

На M40 окончательная сборка build07 проверена в iris04, general04 и packet04. Выход packet04 побайтно совпал с переданным ранее packet02. На user-X99 результат сравнения находится в summary/packet.json. На Elder-1 сохранён logs/oracle01/result.txt. Сценарий [evidence.py](evidence.py) предназначен для однократной упаковки **именно этой серии** с проверкой исходных контрольных сумм и членов архива. Для повторов с другими именами и путями его не запускать. Технические отказы ранних прогонов сохранены вместе с успешными проверками.
