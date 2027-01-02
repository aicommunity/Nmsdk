# Контроль повторной сборки Developer на Linux

## RU

Внутренняя версия `0.0.0.21` предназначена для проверки согласованности поставки. Исследователь меняет один учебный класс и проверяет, как это изменение проявляется в работе собранной программы. Пакеты извлечены в отдельную рабочую область. Установщик не запускался. Для [предыдущей проверки трёх выпусков Ubuntu](DeveloperTools.md) использовалась другая версия.

### Как воспроизвести результат

Возьмите из одной поставки программу с Developer и комплект DeveloperTools только для чтения. Для этого расчёта нужны три файла Проектировщика с именами классов и описанием свойств. Сценарий сборки проверяет их автоматически. Выберите новые рабочие каталоги вне программы. В примере переменные `program` и `tools` содержат абсолютные пути к каталогу программы и распакованным инструментам. Переменная `work` указывает на существующий личный каталог.

```bash
"$tools/BuildDeveloper" check "$program" "$work/Check01"
"$tools/BuildDeveloper" build "$program" "$work/Control01"
cp -n "$program/Developer/PulseExample/NCoursePulse.h" "$work/NCoursePulse.h"
```

В собственной копии заголовка замените `Output(0, 0) = output;` на `Output(0, 0) = 0.5 * output;`. Сначала предскажите высоту импульса, его начало и длительность. Затем соберите второй вариант и проверьте регистрацию класса.

```bash
"$tools/BuildDeveloper" build "$program" "$work/Half01" "$work/NCoursePulse.h"
"$work/Half01/Run01/RunDeveloper" probe
```

Для каждого варианта выполните расчёт его копии проекта `Run01/Build/Example01` через `Run01/RunDeveloper console` по [инструкции практикума](DeveloperTools.md).

```bash
for mode in Control01 Half01; do
  run="$work/$mode/Run01"
  cp -R "$run/Build/Example01" "$work/$mode/Model01"
  "$run/RunDeveloper" console --config "$work/$mode/Model01/project.ini" \
    --start-calc --calc-time 0.024 --exit-after-calc
done
```

В файле `StatisticLog/Stimulus.Output.txt` сравните номер такта, время в секундах и значение сигнала. В проекте 24 такта с шагом 0,001 с. Нумерация начинается с нуля.

| Такты | Исходный компонент | Изменённый компонент |
|---|---:|---:|
| 2–4, 10–12 и 18–20 | 0,75 | 0,375 |
| Остальные 15 тактов | 0 | 0 |

Множитель действует после определения активного интервала, поэтому изменяется высота импульса. Границы интервалов задаёт прежняя функция. В дополнительной проверке перенос аргумента этой функции на один такт изменил результат на тактах 1, 4, 9, 12, 17 и 20. Эти два изменения позволяют отличить ошибку амплитуды от ошибки синхронизации.

### Что проверено

- Сборка без изменения класса через `Build.cmake` заняла 30,915 с. Проектировщик, консоль и программа проверки реестра побайтно совпали с тремя исходными файлами. В изоляции были доступны 169 файлов Developer, три файла Проектировщика и 1 662 файла инструментов. Исходное дерево сборки и Python внутри среды отсутствовали.
- Вторая сборка через `BuildDeveloper` заняла 31,924 с. Проверка реестра подтвердила 322 класса и 9 648 привязок. В консоли совпали все 24 значения, пять файлов проекта остались неизменными. Графический запуск этого варианта пока не проверен.
- При подготовке комплекта изменился только `BuildDeveloper`. Из 97 уже скопированных библиотек проверяются все 24, перечисленные в описи запуска. Отдельно копируются `fonts.conf` и `THIRD-PARTY-NOTICES.txt`. Сверка всех 26 файлов выполняется до и после переноса. Инструменты сборки остались прежними.

| Объект | SHA-256 |
|---|---|
| Пакет Developer | `e4553a0cb4822b084a8690a9d2269512ff4ab50a3314f15a9b64c182dbcd9432` |
| Архив DeveloperTools | `7b1695903454a2c726781a38278685a78fc33b10756b629bace1b0d693ea909e` |
| Протокол контрольной сборки | `867c25e856a51a49af2943937114f096491f076f7a4d590c1390a8b644000ea7` |
| Протокол уменьшения амплитуды | `897df9ead51caa7d40a174692b0d47b68ab909012758357658333115972fc2b9` |
| Полученный ряд | `66604b468b382593a8859352600afaac4196717fb75abe5b6972ed00f222e550` |

## EN

The Linux Developer trial for `0.0.0.21` used extracted packages on one host. The unmodified Designer, console and registry probe were rebuilt byte for byte with the supplied CMake script. The revised offline wrapper verified the installed runtime before and after the build. With the output multiplier set to 0.5, the console recorded 0.375 on ticks 2–4, 10–12 and 18–20, and zero elsewhere. The five input files were unchanged. Installation, a new graphical run and release acceptance remain separate checks.
