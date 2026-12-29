# U05.05. Проверка общего активного участка аксона

[Протокол и цели](Protocol.md) зафиксированы до предъявлений. Опорная серия — [U05.04](../Corners/README.md). Используются два серверных каталога `U05-05` рядом с `U05-04`. Все команды ниже предназначены только для серверов, для нового воспроизведения нужны отдельные рабочие деревья и доступ к предыдущей серии. Текущие архивы и каталоги результатов не перезаписывать. В файлах протокола и сценариев сохранять переводы строк LF.

## M40

В `src` поместить исходники этой ревизии со всеми необходимыми подмодулями. Проверить пути к исходникам, сборке, зависимостям и каталогу Release в конфигурации. Условия сборки те же, что в U05.04, генератор Unix Makefiles, Qt 6. Зависимости можно подготовить до фиксации протокола.

```bash
set -euo pipefail
mkdir -p protocol tools logs/tmp work runtime/Release
date -u >protocol/start.utc
here=src/Tests/Integration/Libraries/Unified/U05/Stem
cp "$here"/{run.sh,evidence.py,matched.sh,build_extra.py} tools/
cp "$here/Protocol.md" protocol/
sed 's@U05-04@U05-05@g' ../U05-04/tools/build.sh >tools/build.sh
for f in protocol/config.json runtime/Release/NeuroModelerConsole.ini; do
    sed 's@U05-04@U05-05@g' "../U05-04/$f" >"$f"
done
sha256sum ../U05-04/{pre.sha256,work/series04/trace.sha256,U05-04-native.tar.gz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
bash tools/build.sh build01 Test_PulseLib_ToleranceThreshold
bash tools/build.sh build02 Test_PulseLib_ActiveStem Test_PulseLib_ToleranceThreshold
bash tools/run.sh build02 series05 10
```

Перед последней командой сверить контрольную сумму протокола с user-X99. Первые две задачи проверяют передачу через сегмент. Затем выращиваются D01…D16 и проверяются восемь ранее изученных структур. Остальные схемы читают замороженную геометрию D. Числа 12 и 16 в кодах S и R указывают на коэффициент обратной связи, последние две цифры обозначают цель.

В `threshold.tsv` записаны порог из D, нижняя и верхняя границы допустимого интервала и собственный порог K2. Единица в последней графе означает отказ от допуска. `STEM_PASS` фиксирует успешное выполнение протокола программы. Пригодность конкретного нейрона для распознавания определяется отдельно. В `alignment.tsv` записаны признак принятия поправки, общая добавка и шесть измеренных задержек. Если компенсация невозможна, основная программа сохраняет отказ. Итоговый архив этой конкретной серии требует успешной компенсации во всех 32 случаях.

### Дополнительные предъявления

После обнаружения совпадений фронтов и ошибок D проверяются две пары сигналов и все 17 дальних ответов D на первом новом наборе. Координаты в `replay.cpp` относятся только к этой карте. Сравнение при повторном K2 исключает недопущенные модели. Записи D в двух повторах должны совпасть побайтно.

```bash
python3 tools/build_extra.py pairs >logs/pairs.log 2>&1
(cd work/pairs/run && sha256sum pairs.tsv >pairs.sha256)
python3 tools/build_extra.py replay >logs/replay02.log 2>&1
(cd work/replay/run && sha256sum D*.tsv >replay.sha256)
bash tools/matched.sh >logs/matched.log 2>&1
python3 tools/evidence.py
```

## user-X99

До предъявлений скопировать из Stem протокол в `protocol`, сценарии Python кроме `build_extra.py` в `tools`. Добавить в `tools` файлы [equations.py](../equations.py) и [sweep.py](../Threshold/sweep.py). Нужны Python 3 и NumPy. Каталоги `logs` и `work` должны быть новыми.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
date -u >protocol/start.utc
sha256sum ../U05-04/{pre.sha256,work/series04.sha256,U05-04-comparison.tar.gz,work/series04/grid.npz} >protocol/previous.sha256
date -u >protocol/frozen.utc
sha256sum protocol/* >pre.sha256
sha256sum protocol/Protocol.md
```

Перенести с M40 файлы по списку `work/series05/trace.sha256`, сохранив пути относительно `work/series05`, а также сам список. В исходной серии данные передавались по мере их появления частями 00…10. Для повтора одной передачей достаточно части 00. Для дополнительных проверок перенести `pairs.tsv` и `pairs.sha256` из `work/pairs/run` в `work`, содержимое `work/replay/run` в `work/replay`, а `work/matched/run` в `work/matched`.

```bash
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
LC_ALL=C sort work/series05/trace.sha256 >work/series05.sha256
cp work/series05.sha256 work/part00.sha256
(cd work/series05 && sha256sum --quiet -c ../series05.sha256)
date -u >logs/analysis.utc
sha256sum tools/*.py >logs/analysis.sha256
for step in stem growth audit grid alignment measure crosscheck; do
    python3 "tools/$step.py" work/series05 >"logs/$step.log"
done
date -u >logs/end.utc
for step in pairs replay matched; do
    python3 "tools/$step.py" >"logs/$step.log"
done
date -u >logs/posthoc.utc
python3 tools/evidence.py
```

Итоговые таблицы — `work/series05/crosscheck.json`, `summary.json`, `alignment.json` и `stem.json`. В `grid.npz` записан первый разряд каждого приёмника для двух порогов, 1600 обозначает отсутствие разряда. Состояние допуска хранится в `grid.json`. Карта даёт времена первых пересечений. Повторные разряды проверяются только на предъявлениях в PulseLib. Файлы `work/{pairs,replay,matched}.json` описывают дополнительные проверки. В обоих архивах есть `contents.sha256`. После упаковки программа повторно читает каждый файл архива и сверяет его с оригиналом.
