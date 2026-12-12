# Статус плана NeuroModeler

| Этап | Статус | Доказательство и оставшаяся работа |
|---:|---|---|
| 1 | Выполнен для установленных источников | [Repository-Coverage.csv](../Branch-History/Repository-Coverage.csv) и [Recovery.csv](../Branch-History/Recovery.csv). Шесть исторических указателей оставались недоступны на момент проверки |
| 2 | Частично | [File-History.csv](../Branch-History/File-History.csv) и [Alternative-Fixes.csv](../Branch-History/Alternative-Fixes.csv). Индексация шире ручного разбора. Семантический просмотр всех переходов и эквивалентность произвольных переносов не подтверждены |
| 3 | Выполнены доказанные правки, открыты исторические параметры | [Regression-Results.csv](../Branch-History/Regression-Results.csv) и [Configuration-Decisions.csv](../Branch-History/Configuration-Decisions.csv). [486 записей](../Branch-History/Dependent-Values.csv) сверены с полным запуском и историческими установщиками. Локаль января не установлена |
| 4 | Предварительная карта | [Пять публикаций](Publications/Publications.csv) и [уравнения](Equations/README-RU.md). Издательский текст N03 и полный набор первичных параметров некоторых опытов 2015 года остаются открыты |
| 5 | Проведена первичная инвентаризация | [Model-Variants.csv](Native-PulseLib/Model-Variants.csv) и [Sources.csv](MATLAB/Sources.csv). Параллельные версии и дополнительные семейства ещё не везде проверены численно |
| 6 | Частично | [Parameter-Lifecycle.csv](Parameters/Parameter-Lifecycle.csv), [Applied-Grid.csv](Parameters/Applied-Grid.csv). Полные снимки до регистрации прототипа и для каждого поля всех вариантов отсутствуют |
| 7 | Реализован и проверен для исследованных конфигураций | [Настройки NArticleNeuron](Reference-Neuron/README-RU.md). Ограничения топологии и наблюдений описаны там же |
| 8 | Реализован пакетный расчёт | [Сценарии MATLAB и описание входов](MATLAB/README-RU.md), [проверка настроек и выходов](MATLAB/Direct/README-RU.md) |
| 9 | Проверены основные звенья | [Стационарные тесты](Results/Stationary.csv), [внутренние ряды](Results/Internal/Repeat.csv) и [регрессии](../Branch-History/Regression-Results.csv). Отдельные элементы исторических моделей остаются открыты |
| 10 | Выполнено сопоставление 36 опытов с MATLAB | [Сравнение с ode45 и ode4](Convergence/MATLAB2022.csv), [согласованный старт](Results/ZeroStart/Comparison.csv). [Поэтапная проверка звеньев PulseLib](Midpoint-RU.md) дала 36 из 36 в сопоставлении с ode45 на трёх шагах |
| 11 | Частично | [Опыты 2015 года](Legacy-Networks-RU.md), [прямые расчёты](MATLAB/Direct/README-RU.md). Рис. 6 согласуется с N01. Открыты точные условия ряда частот для рис. 7а, трактовка рис. 7б и калибровка рис. 9–10 |
| 12 | Все выбранные схемы запущены в MATLAB | [N01](Results/N01/Comparison.csv) и [N02–N05](MATLAB/Direct/Legacy-Comparison.csv). [Частота и пространственная суммация N02](N02-RU.md) проверены во всех трёх реализациях. Эквивалентность остальных специальных семейств N02 с C++ ещё не установлена |
| 13 | Установлены основные причины для 2022 года | [Discrepancy-Causes.csv](Results/Discrepancy-Causes.csv). Часть строк отражает гипотезу, которую следует проверять на отдельных звеньях. Исторические серии не закрыты |
| 14 | Частично | Проверены [независимые компоненты CSNM](Results/Midpoint/Comparison.csv), отдельный режим сетки 2022 года и включаемое отсечение проводимости по работе 2015 года. Для [N02 и N03](Inertia-RU.md) добавлена настраиваемая инерция. На 32 кГц согласованы 36/36 N02 и 6/6 N03 при уточнённом допуске |
| 15 | Проверены десять проектов | [Сохранение CSNMMethods](Results/Midpoint/SaveCycles.csv), [Сохранение N02](Results/N02-dendrites/SaveCycles.csv), [проверка в штатной сборке](Results/N02-dendrites/Release.csv), [Интерфейс](Screenshots/), [проект N01](Results/N01/SaveCycles.csv), [сохранение и связи](Results/ZeroStart/SaveCycles.csv), [контроль 36 прежних рядов](Results/Legacy-Networks/Original2022.csv) |
| 16 | Подготовлен предварительный отчёт | [Результаты](README-RU.md), [порядок сборки и упаковки](Build-and-Package-RU.md) |
| 17 | Прямые расчёты выполнены | [44 основные серии](MATLAB/Direct/Series.csv), [четыре уточнения допуска N02](MATLAB/Direct/N02-Solver.csv), [три уточнения N03](MATLAB/Direct/N03-Solver.csv), [фактические решатели](MATLAB/Direct/Solver.csv), [численные сигналы](MATLAB/Direct/Signal-Repeat.csv) |
| 18 | Карта уточнена по трём реализациям | [Соответствия](Compatibility.csv), [ограничения](MATLAB/Direct/README-RU.md). Полное закрытие зависит от оставшихся исторических и научных вопросов по этапам 1–6 и 11–14 |

Исходные ряды и расчёты Python используются для контрольного сравнения. Ни один ряд Python не считается результатом MATLAB.
