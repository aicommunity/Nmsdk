# U05. Рост дендритов, контактов и аксонных путей при заданной топологии

[Условия опыта до первого запуска](Protocol.md) и [описание алгоритма](../../../../../Libraries/Nmsdk-PulseLib/Docs/UnifiedLearning.ru.md). Вызов отдельной цели Test_PulseLib_FixedTopology выполняется явно. Все сборки, предъявления и вычисления проводятся на исследовательских серверах. Прежние серии используются только для чтения.

## Повтор на M40

В каталоге nmsdk-uni-20261229 создать U05-repeat01. В него поместить полное дерево этой ревизии со всеми подмодулями в src. Проверить соответствие версий. Используются [окружение U03](../U03/README.md) и пути [U04](../U04/README.md). При повторе на том же сервере из нового каталога выполнить следующие команды.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
here=src/Tests/Integration/Libraries/Unified/U05
cp "$here/Protocol.md" protocol/
cp "$here/run.sh" tools/
sed 's/U03/U05/g' src/Tests/Integration/Libraries/Unified/U03/build.sh >tools/build.sh
sed "s@/U04/@/$(basename "$PWD")/@g" ../U04/protocol/config.json >protocol/config.json
sed "s@/U04/@/$(basename "$PWD")/@g" ../U04/runtime/Release/NeuroModelerConsole.ini >runtime/Release/NeuroModelerConsole.ini
sha256sum ../U04/work/series03/trace.sha256 ../U04/pre.sha256 >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
bash tools/build.sh build01 Test_PulseLib_FixedTopology
bash tools/run.sh build01 series01 9 H01 S01 A01 D01 R01 F01 I01 H02 S02 A02 D02 R02 F02 I02 H03 S03 A03 D03 R03 F03 I03 H04 S04 A04 D04 R04 F04 I04
```

В исходной серии использована build03. До неё отдельно собирались зависимости и ядро PulseLib. Номер сборки при повторе определяется новым журналом. Для каждого нейрона запускается отдельный процесс. В имени каталога номер примера начинается с 01. Во внутреннем сообщении U05_PASS индекс начинается с нуля. Коды завершения процессов и всей серии должны быть нулевыми.

В каждом каталоге `growth.tsv` описывает состояние каждого пути до и после пробы. Файл `probes.tsv` хранит отсчёты при настройке. Итоговые пути в `paths.tsv` заданы адресом, требуемой задержкой, длиной дендрита, числом контактов и числом звеньев аксонной ветви. Файлы `design.txt` и `threshold.tsv` сохраняют структуру и границы калибровки вместе с порогом. В `trace.tsv` записаны входы, потенциал пороговой зоны, выход и потенциалы сегментов тела. Префикс fire обозначает опыты с рабочим порогом. В `cold.tsv` — повтор собственного примера без разряда на заново собранном нейроне в том же процессе.

## Сверка на user-X99

В новом каталоге рядом с U04 создать tools и work/series01. Передать в tools программы Python из этого каталога. Из work/series01 на M40 перенести 196 файлов по списку trace.sha256 с сохранением относительных путей и сам список под именем work/series01.sha256. Для сверки требуются результаты U04 в ../U04/work/series03, включая m01…m04 с расширениями .tsv и .threshold. Использованы Python 3.10.12, NumPy 2.2.6 и SciPy 1.15.3. Выполнить один раз в новом каталоге.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
(cd ../U04/work/series03 && sha256sum --quiet -c trace.sha256)
(cd work/series01 && sha256sum --quiet -c ../series01.sha256)
python3 tools/equations.py work/series01
python3 tools/growth.py work/series01
python3 tools/measure.py work/series01
python3 tools/describe.py work/series01
```

1. [equations.py](equations.py) проверяет потенциалы до разряда. Для A и H отдельно вычисляет вариант с одним звеном на каждом пути. Уравнивание задержек рассматривается только до первого пересечения порога.
2. [growth.py](growth.py) воспроизводит потенциалы проб по фактической геометрии, проверяет изменения путей, выбор измеренных состояний, восстановление и соответствие F записям U04.
3. [measure.py](measure.py) проверяет стимулы и калибровку, считает фактические ответы и потактовое ИЛИ. Сопоставление с неизменным порогом F ограничено первым пересечением.
4. [describe.py](describe.py) используется только после открытия результатов. Он сопоставляет S и R, измеряет ширину на половине высоты и границы разделения по уже известным отрицательным и прочим положительным примерам. Никакой новый порог отсюда в опыт не передаётся.

Для исходной series01 требуются семь полных групп в summary.json, пустой incomplete_groups, ok в summary.json и equations.json, 364 проверки до разряда, 196 проб, 840 предъявлений и 28 восстановлений. [evidence.py](evidence.py) предназначен для упаковки только исходной пары каталогов U05. Он проверяет зафиксированные контрольные суммы, состав серии и содержимое каждого архивного файла. При повторе следует сопоставить результаты с исходными, не перезаписывая архивы.
