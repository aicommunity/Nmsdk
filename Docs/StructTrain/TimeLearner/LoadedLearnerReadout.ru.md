# Готовый legacy-граф: размер и привязка измерительных буферов

Текущая приёмка подэтапа loaded graph/readout: завершена адресно. Источник
численных запусков e1b7624749d370631b8f44552e6b99a679a2d2e5,
Pulse92241d3/Rdk1699d365. На каждом worker: MDMatrix10/10, native32/32,
regression21/21 без skipped, production reader16/16. Normal/ASan32 CSV
побайтово равны. Для всех68 case/soma pairs построены1476 PNG;30 выбранных
прямо просмотрены1920x960, full-cache manual review не заявлена.

ASan primary52874374009aaa00d11347b93eff626ca42d93f1:340 файлов,
394220 bytes; outer/member hashes проверены локально после Git retrieval.
Normal primaryc794e3cbf11c920d8fae5bb86dddd6f91bbceb17:336 файлов,
388052 bytes. Baseline/intermediate ошибки сохранены отдельными архивами.
Remote child merges: PulseLibe51c70201e82f994a38cd72e1aa462c059b69b17,
Rdk78e51a9b8760711f44988e6a0131643162c5b55a. Их trees точно совпадают
с проверенными92241d3/1699d365; новая научная реплика не выдумывается.

Подэтап не закрывает полный stage4/11, V2 public readouts, hot XML checkpoint,
остальные profiles/матрицу или всю цель0–12. Warm Reset дефект воспроизведён
и принят отдельно в [warm Reset](HotLearnerReset.ru.md); последующий
[hot XML](HotXmlReset.ru.md) также имеет собственную завершённую приёмку.
Они не входят в объём первоначальной loaded-граф приёмки.
Ниже сохранены последовательные снимки исследования;
старые формулировки «проверяется/ожидается» относятся к своим снимкам.


Подэтап lifecycle/storage, в разработке; в develop пока не принят.
Исходный develop root `044c76d1b1cbe35b2747285ef296ac22afe976ce`, PulseLib
`d1c3df4cd0749e5869b977fb5e69417400ce1112`. Наблюдение продолжает
[исторический контроль](HistoricalAugustColdStart.ru.md), но выполняется на
текущем C++, без изменения исторического de02a380.

## Подтверждённый исходный дефект

На каждом worker source `9f5a344c5abaf6c38a5018d80cf52ff7cf992e9c` выполнил
32 настоящих storage/Environment/UNet XML случая: Classic и Branch, N=1/2/4/6,
2000/20000 Гц, Parameters-only либо Parameters+State. Все32 завершились
ожидаемыми gtest отказами: normal59.200s, ASan352.990s. Это обнаружение дефектов
реализации, не научный FAIL классификации и не ошибка запуска тестового процесса.
Исходный process result с nonzero exit сохранён без переименования в completed.

| Условия | Случаев на worker | Наблюдение |
|---|---:|---|
| Parameters-only, N>1 |12|Перед первым Calculate у загруженного learner остаётся2 строки вместо N+1|
| State либо N=1 |20|Размер верен, но cached soma=0 при ненулевой реакции настоящей сомы|

Перед отказом сохранены полный native XML, фактический граф нейрона,
loaded dimensions и пустая native load diagnostics. Первая source waveform
измеряется до восстановления; вторая проверяет загруженный объект. Тесты
останавливаются перед небезопасной записью за размер матрицы. Преднамеренное
повреждение heap и полнота waveform неудачной baseline пробы не заявляются.

Ранний stateful корпус16 случаев также дал16/16 отказов на каждом worker,
source `c74d05cde5022d0682501f222cebec3b3c2c6d47`. Расширенный корпус заменяет
его как основную матрицу, сохраняя прежние результаты как снимок.

[Normal primary](../../../Reports/StructTrain/TimeLearner/s04-loaded-readout-baseline-normal-a1/README.md),
commit `685e13a8b20b56573393fba7144e79f828763004`:324 файла/53368B xz.
[ASan primary](../../../Reports/StructTrain/TimeLearner/s04-loaded-readout-baseline-asan-a1/README.md),
commit `61b54c7e6ef561287e73110b6e3b318392cf2e1c`:324 файла/58732B xz.
Включены попытки a1–a8; outer и все member SHA256 дополнительно проверены
локально. a1–a3 остановлены до изменения исходников на process guard;
a4–a6 имели ошибки компиляции нового fixture и не выполняли native тесты.
Разрешение системных sd-pam/ssh-agent и текущего transport отделено от
процессов, действительно использующих source/build, с проверкой start ticks.

## Причина и соответствие Rdk

UNet::LoadComponent сначала применяет свойства, затем заменяет детей.
Дочерний объект добавляется в родителя до того, как его LoadComponent задаёт
сохранённое имя. Поэтому AAddComponent не гарантирует окончательные имена ролей.
При N=1 параметры могут остаться равными образу, Ready=true, а Build — no-op.
Этот случай нельзя исправлять самоприсваиваниями или «пробуждающими» Build.

Решение PulseLib `92241d3ded3d3d21e3090c753686d5e7c203f721`:

- BindLegacyGraphRoles разрешает действительные Neuron/DatasetMatrix в
  ABeforeBuild и ABeforeReset, после завершения загрузки графа.
- ABuild и граница Reset подготавливают обе матрицы (N+1)×1 через общий
  LegacyReadout.h. Правильно сформированные значения State не перезаписываются.
- BeforeCalculate диагностирует неверную форму до расчёта детей:
  NativeModelEditFailure=legacy_readout_shape_requires_reset_or_build.
  На тике нет исправляющего resize; прежнее расширение Branch в Calculate удалено.
- Ready Build остаётся no-op и сохраняет диагностику. Следующий Reset либо
  настоящий Build при Ready=false подготавливает workspace и снимает именно
  его собственную ошибку. Физический граф при этом не реконструируется.
- Native-owned V2 и recognition сохраняют свои отдельные ранние ветви.

Здесь не меняются алгоритмы L/Ns/Rs, CapturedPerInput, допуски, storage-профили,
частота, порядок scheduler или bool-контракты lifecycle. Нет вложенного Calculate.
Реальное следствие для измерений и legacy Output требует runtime-приёмки;
идентичность parent-полей сама по себе не подтверждает private bindings.

## Контроль исправления и текущие ограничения

Fixture Test_PulseLib_LoadedLearnerReadout.cpp создаёт штатный граф и dataset,
затем до первого Calculate снимает Need. В Source устанавливаются неодинаковые
индивидуальные параметры: Soma1.ExcChannel.C=1.23nF и первый ExcSynapse.R=91MOhm.
И neuron, и learner сохраняются в режиме готового графа0; полного XML достаточно,
ручной overlay из отдельных parent-полей не применяется.

Сохраняются полные source/loaded model readbacks. C++ проверяет их validity,
совпадение neuron links/числа узлов, индивидуальные C/R, размеры до первого тика,
отсутствие native load errors, настоящий генератор и все сомы Classic либо
общую сому Branch. Поэлементная сверка всей проекции параметров/связей/частот
остаётся отдельной задачей reader. Сохраняется каждый native отсчёт100ms;
source/loaded waveform сравнивается с абсолютным допуском1e-12. Это допуск
roundtrip проверки, не новый допуск обучения. Branch строки1..N остаются его
историей пиков и не выдаются за отдельные физические сомы.

После waveform тест повреждает форму output-state, требует явной диагностики
и отсутствия resize на Calculate/no-op Build, затем проверяет Reset с сохранением
индивидуальных C/R. Это отдельная динамическая операция, не возврат в untrained.

Первая версия исправления fcec291/9e7b8b0 не учитывала N=1 no-op Build.
Исправленный fixture source `19d9b9cd4d3ca4ea33e6f2f0f73f6cbf048be0e9`
дал normal24/32; оставшиеся8 отказов — N=1 обеих топологий. Новая версия
с привязкой на Reset проверяется source
`f49e904139c491077fe2c957474c5b1fa9a687a6`. Неудачные промежуточные результаты
должны сохраняться отдельно от итоговой приёмки, включая ошибочное ожидание
восстановления через no-op Build в первом fixture.

Пока открыты полная normal/ASan приёмка последней версии, адресная регрессия,
независимый анализ CSV/полного графа и временные рисунки всех объявленных проб.
После этого нужны отдельные проверки hot State перед первым тиком после Reset,
остальных физических профилей, Copy/reuse и всей исходной матрицы. Результаты
этого короткого characterization не являются selectivity Test или сертификатом
сходимости. Полный этап4 и цель0–12 не закрыты.

## Дополнительная проверка числовой матрицы Rdk

Версия f49e904 на normal выполнила32/32 основных и21/21 регрессионных тестов,
без skipped. Независимый reader source
`e1b7624749d370631b8f44552e6b99a679a2d2e5` прошёл16/16 проверок на этих реальных
данных: полная проекция графа/параметров/связей/частот и все68 пар case/soma,
а также повреждения чисел, часов, полноты, импульсов, графа и схемы.
Это проверка измерений normal-корпуса; общая приёмка пока не разрешена.

На ASan та же версия остановилась при Reset в случае Classic N=2:
общий MDMatrix::Resize читал несуществующие старые строки при переходе1×2→3×1
без новой аллокации. Ошибка относится к Rdk, а не к математике learner.
Числовые значения могли выглядеть правильными: позже Assign заполнял матрицу.

Прямой production MDMatrix тест source
`fc3f10691820f392c17d524fcf0f5f0e4e62fb3b` независимо подтвердил причину:
normal10/10, исходный ASan остановился на минимальном переходе формы.
Исправление владельца Rdk `1699d365b9e02af4cf0a6327297328e8d3bd04ea`
копирует только min(oldRows,newRows) исходных строк и использует корректные
индексы для пустого/обратного переноса. Обхода через Clear/повторный Build
в learner не добавлено.

Повторные прямые проверки дали10/10 на normal и10/10 на ASan, source
`e1b7624749d370631b8f44552e6b99a679a2d2e5`. Проверяются четыре числовых типа,
968 переходов fresh/reserved, нулевые формы, скалярный Assign и no-op запросы.
Полная сборка зависимых компонентов и повторные32+21 native проверки идут
в отдельных runtime a4 на обоих workers. Их процессы, источники и runtime
до завершения не обновляются. Сжатая публикация этих промежуточных/итоговых
артефактов и временные рисунки остаются обязательными незавершёнными действиями.

## Повторная проверка a4: текущий подтверждённый срез

Источник всех новых native запусков — root
`e1b7624749d370631b8f44552e6b99a679a2d2e5`, PulseLib
`92241d3ded3d3d21e3090c753686d5e7c203f721`, Rdk
`1699d365b9e02af4cf0a6327297328e8d3bd04ea`.
На Elder завершены production MDMatrix10/10, serialized learner32/32 и
regression21/21, без skipped. Production reader16/16 проверил все32 conditions
и68 case/soma pairs, включая полную проекцию параметров/графа/связей/частот.
Все32 roundtrip.csv a3 и a4 побайтово равны; equivalence record сохранён.

Сжатая primary-публикация commit
`c794e3cbf11c920d8fae5bb86dddd6f91bbceb17`:
`Reports/StructTrain/TimeLearner/s04-loaded-readout-current-normal-a1`.
Проверены внешний SHA256 и каждый из336 членов архива (388052 bytes).
Промежуточные ошибки a1/a2/a3 и исходные ASan stacks сохранены отдельно в
matrix-diagnostics-normal/asan-a1, а не заменены успешной попыткой.

На M40 a4 завершил MDMatrix10/10 и native32/32; регрессия ещё выполняется.
Состояние проверено по живому supervisor739700/start_ticks261493480 и текущему
stdout дочернего теста. ASan whole-run acceptance пока не заявлена.

Первый renderer завершился до создания отчёта: системный python3 не имел
Matplotlib. Следующая попытка использует существующее изолированное окружение
plot-venv-a1 (Matplotlib3.9.4), PID762923/start_ticks261647938. Полный cache:
`/media/user/Data/TimeLearnerRefactor/reports-loaded-readout-normal-a3`.
Это графики source/loaded characterization с фактическими входными импульсами,
а не классификационный Test; результаты обучения и LT events не выдумываются.
Завершение render, визуальная проверка выбранных изображений, их компактная
публикация и итоговая совместная приёмка остаются открытыми. Общие stages4/11
и цель0–12 не завершены; hot State/reset, остальные profiles и полная матрица
требуют отдельных проверок.

Temporal evidence завершён адресно: автоматическая проверка всех1476 PNG
для32 условий/68 case-soma pairs;30 выбранных оригиналов1920x960 прямо
просмотрены. Полный cache остаётся на M40. Первые20kHz zoom001 являются
pre-stimulus окнами: отдельно добавлены8 stimulus/peak tiles по фактическим
CSV timestamps. Визуальный review не подменяет numerical comparison и
не является ручным просмотром полного cache. Compact evidence:
`Reports/StructTrain/TimeLearner/s04-loaded-readout-visual-a1`.
ASan regression всё ещё ожидается; совместная приёмка остаётся открытой.

Дополнительная межсерверная сверка завершившейся native части a4:
все32 полных CSV normal/ASan побайтово одинаковы (maximum numeric difference0).
Normal primary для сверки получен на M40 через Git commit
c794e3cbf11c920d8fae5bb86dddd6f91bbceb17 с проверкой archive/member SHA256.
Это даёт основание применять уже опубликованные графики к обоим native
корпусам. Самостоятельной случайной репликой либо завершённой ASan regression
это совпадение не является. Crossworker receipt будет включён в текущую ASan
primary-публикацию после фактического завершения21 regression и16 reader tests.
