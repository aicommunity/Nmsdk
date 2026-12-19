# Каталог нейронных экспериментов

## Научные статьи

Аннотации составлены для лаборатории. Привязка к рисунку указывает на предмет сравнения. Полнота воспроизведения зависит от конкретной конфигурации.

### Сегментная спайковая модель нейрона CSNM

Мембрана клетки представлена связанными участками. Это позволяет менять строение тела и дендритов, сохраняя принцип расчёта каждого участка. На примерах отдельных импульсов авторы показывают, как расположение синапса и размер клетки влияют на амплитуду и время ответа.

Бахшиев А. В., Демчева А. А. Сегментная спайковая модель нейрона CSNM // Известия вузов. Прикладная нелинейная динамика. 2022. Т. 30, вып. 3. С. 299–310. DOI 10.18500/0869-6632-2022-30-3-299-310.

[Публикация](https://doi.org/10.18500/0869-6632-2022-30-3-299-310)

- Рис. 5 · [Восстановление потенциала после разряда в моделях IaF и CSNM](https://neuromodeler.ru/index.php?Itemid=676&id=72&lang=ru&option=com_content&view=article) · Fig5, IaFComparison, IaFMidpoint
- Рис. 6 · [Размер тела нейрона, длина дендрита и амплитуда ответа](https://neuromodeler.ru/index.php?Itemid=676&id=106&lang=ru&option=com_content&view=article) · Fig6_S1, Fig6_S2, Fig6_S3, Fig6_S4, SingleComparison
- Рис. 7 · [Пространственная суммация синаптических воздействий](https://neuromodeler.ru/index.php?Itemid=676&id=74&lang=ru&option=com_content&view=article) · Fig7_K1, Fig7_K6
- Рис. 8 · [Длина дендрита и задержка первого разряда](https://neuromodeler.ru/index.php?Itemid=676&id=73&lang=ru&option=com_content&view=article) · Fig8_S1, Fig8_S2, CSNMMethods
- Дополнение · [Усиление входа и пресинаптическое торможение](https://neuromodeler.ru/index.php?Itemid=676&id=107&lang=ru&option=com_content&view=article) · Fig5

### Воспроизведение реакций естественных нейронов как результат моделирования структурно-функциональных свойств мембраны и организации синаптического аппарата

В работе рассмотрено, как из взаимодействия однотипных участков мембраны возникают разные режимы импульсной активности. Изменяя размер клетки, расположение входов и связи между клетками, можно проследить переход от одиночного ответа к пачкам, ритмическим разрядам и устойчивым состояниям.

Бахшиев А. В., Романов С. П. Воспроизведение реакций естественных нейронов как результат моделирования структурно-функциональных свойств мембраны и организации синаптического аппарата // Нейрокомпьютеры. Разработка, применение. 2012. № 7. С. 25–35.

[Публикация](https://neuromodeler.ru/index.php?Itemid=676&id=20&lang=ru&option=com_content&view=article)

- Рис. 12–13 · [Химическая и электрическая передача возбуждения](https://neuromodeler.ru/index.php?Itemid=676&id=85&lang=ru&option=com_content&view=article) · N02Inputs, N02Electric
- Рис. 5 · [Размер тела и состав пачки разрядов](https://neuromodeler.ru/index.php?Itemid=676&id=86&lang=ru&option=com_content&view=article) · N02Size
- Рис. 6–7 · [Суммация сигналов в разветвлённом дендрите](https://neuromodeler.ru/index.php?Itemid=676&id=88&lang=ru&option=com_content&view=article) · N02Tree
- Частотный ответ · [Частотная характеристика нейрона](https://neuromodeler.ru/index.php?Itemid=676&id=87&lang=ru&option=com_content&view=article) · N02Rate
- Рис. 8–9 · [Пейсмекерная активность нейрона](https://neuromodeler.ru/index.php?Itemid=676&id=89&lang=ru&option=com_content&view=article) · N02Pace
- Рис. 10–11 · [Переключение устойчивых состояний мембраны](https://neuromodeler.ru/index.php?Itemid=676&id=90&lang=ru&option=com_content&view=article) · N02Multi
- Рис. 14–15 · [Колебания в кольце из двух нейронов](https://neuromodeler.ru/index.php?Itemid=676&id=91&lang=ru&option=com_content&view=article) · N02Six, N02Long

### Применение эффектов временной суммации сигналов в нейросетевых системах управления движением

Мембрана сохраняет часть возбуждения между входными импульсами. В работе сопоставлены клетки с разным временем восстановления и показано, как длительность ответа может зависеть от предыстории стимуляции. В лаборатории доступны сравнение по авторской рукописи и более простая иллюстрация этого механизма.

Бахшиев А. В. Применение эффектов временной суммации сигналов в нейросетевых системах управления движением // Нейроинформатика, её приложения и анализ данных. XX Всероссийский семинар. Красноярск, 2012. С. 27–31.

[Материал по статье](https://neuromodeler.ru/index.php?Itemid=676&id=83&lang=ru&option=com_content&view=article)

- Рис. 3–4 рукописи · [Временная суммация возбуждения в дендрите](https://neuromodeler.ru/index.php?Itemid=676&id=83&lang=ru&option=com_content&view=article) · N03Capacity, SlowComparison

### Mathematical Model of the Impulses Transformation Processes in Natural Neurons for Biologically Inspired Control Systems Development

Работа связывает динамику ионных механизмов одиночной клетки с преобразованием импульсов в замкнутой сети. На примере мотонейрона и клетки Реншоу можно проследить, как обратная связь меняет пачку разрядов. Конфигурации иллюстрируют механизм при собственных настройках.

Bakhshiev A., Gundelakh F. Mathematical Model of the Impulses Transformation Processes in Natural Neurons for Biologically Inspired Control Systems Development // Supplementary Proceedings of AIST 2015. CEUR Workshop Proceedings. 2015. Vol. 1452. P. 1–12.

[Публикация](https://ceur-ws.org/Vol-1452/paper1.pdf)

- Ионные механизмы · [Переходные процессы в ионных механизмах](https://neuromodeler.ru/index.php?Itemid=676&id=109&lang=ru&option=com_content&view=article) · SingleComparison
- По мотивам статьи · [Возвратное торможение в системе мотонейрона и клетки Реншоу](https://neuromodeler.ru/index.php?Itemid=676&id=108&lang=ru&option=com_content&view=article) · N05Return, N05Profile, N05Edges
- Метод анализа · [Временные характеристики импульсной активности](https://neuromodeler.ru/index.php?Itemid=676&id=111&lang=ru&option=com_content&view=article) · N05Edges

### Математическое моделирование процессов преобразования импульсных потоков в биологическом нейроне

В работе описано преобразование синаптических воздействий в разряды с учётом строения дендрита. Для малого нейрона особенно важно, как возбуждение двух ветвей объединяется на пути к телу. Заголовок сетевой версии содержит вариант «в естественном нейроне». Привязка архивной схемы к рисунку остаётся предположительной.

Бахшиев А. В., Романов С. П. Математическое моделирование процессов преобразования импульсных потоков в биологическом нейроне // Нейрокомпьютеры. Разработка, применение. 2009. № 3. С. 71–80.

[Версия на сайте](https://neuromodeler.ru/index.php?Itemid=676&id=24&lang=ru&option=com_content&view=article)

- Сопоставление с рис. 9 · [Ветвление дендрита и нелинейная динамика мембраны](https://neuromodeler.ru/index.php?Itemid=676&id=84&lang=ru&option=com_content&view=article) · N01Branch, N01Nonlinear

### Моделирование процессов преобразования импульсных потоков в нейронных структурах управления мышечным сокращением

Статья посвящена передаче сигналов в системе управления мышечным сокращением. В лаборатории можно отдельно исследовать связь мотонейрона с клеткой Реншоу. Это тематически связанная модель части системы. Мышечное волокно и полный контур управления в эти конфигурации не входят.

Бахшиев А. В., Романов С. П. Моделирование процессов преобразования импульсных потоков в нейронных структурах управления мышечным сокращением // Нейрокомпьютеры. Разработка, применение. 2009. № 11. С. 70–79.

[Публикация](https://radiotec.ru/ru/journal/Neurocomputers/number/2009-11/article/6893)

- Связанная модель · [Возвратное торможение в системе мотонейрона и клетки Реншоу](https://neuromodeler.ru/index.php?Itemid=676&id=108&lang=ru&option=com_content&view=article) · N05Return, N05Profile, N05Edges
- Метод анализа · [Временные характеристики импульсной активности](https://neuromodeler.ru/index.php?Itemid=676&id=111&lang=ru&option=com_content&view=article) · N05Edges

## Темы

### [Восстановление потенциала после разряда в моделях IaF и CSNM](https://neuromodeler.ru/index.php?Itemid=676&id=72&lang=ru&option=com_content&view=article)

Один и тот же импульс возбуждает два нейрона. В интеграторе с утечкой после достижения порога потенциал сбрасывается, а в сегментной модели на мембрану продолжает действовать обратная связь генератора. На графике особенно хорошо видно, как после первого разряда кривые расходятся и постепенно возвращаются к уровню покоя.

Fig5, IaFComparison, IaFMidpoint · 105–200 мс. Можно сопоставить глубину спада и длительность восстановления. Если приблизить второй импульс к первому, станет видно, как незавершённое восстановление влияет на следующий ответ.

### [Размер тела нейрона, длина дендрита и амплитуда ответа](https://neuromodeler.ru/index.php?Itemid=676&id=106&lang=ru&option=com_content&view=article)

Синапс возбуждает отдельный участок мембраны. По пути к телу сигнал меняет форму, а при распределении возбуждения по телу меняется его вклад в общий потенциал. В каждой группе размер тела остаётся постоянным, поэтому на соседних кривых виден вклад расстояния до синапса.

Fig6_S1, Fig6_S2, Fig6_S3, Fig6_S4, SingleComparison · 100–200 мс. Интересно сначала сопоставить максимумы внутри одной группы, а затем выбрать такое же положение синапса у клетки другого размера. Так можно разделить влияние длины дендрита и размера тела.

### [Пространственная суммация синаптических воздействий](https://neuromodeler.ru/index.php?Itemid=676&id=74&lang=ru&option=com_content&view=article)

Несколько одинаковых возбуждающих синапсов активируются одновременно. Их проводимости складываются, но прибавка к потенциалу меняется по мере приближения мембраны к новому равновесию. Отключённый генератор позволяет увидеть весь подъём без сброса при достижении порога.

Fig7_K1, Fig7_K6 · 100–200 мс. Сравнение соседних кривых показывает, одинаков ли вклад каждого дополнительного синапса. Можно также исследовать, как сопротивление синапсов влияет на форму этой зависимости.

### [Длина дендрита и задержка первого разряда](https://neuromodeler.ru/index.php?Itemid=676&id=73&lang=ru&option=com_content&view=article)

При возбуждении тела потенциал у генератора начинает меняться почти сразу. Если между синапсом и телом есть несколько участков мембраны, им требуется время на перезарядку. На графиках видны запаздывание ответа и случаи, когда потенциал так и остаётся ниже порога.

Fig8_S1, Fig8_S2, CSNMMethods · 100–200 мс. Можно сопоставить задержку от входного фронта до разряда для двух размеров тела. У клеток без разряда полезно сравнить высоту и время максимума потенциала.

### [Ветвление дендрита и нелинейная динамика мембраны](https://neuromodeler.ru/index.php?Itemid=676&id=84&lang=ru&option=com_content&view=article)

Короткая и длинная ветви сходятся перед телом малого нейрона. Различия в форме сигнала в месте слияния могут сместить отдельные разряды внутри пачки, даже если их общее число сохраняется.

N01Branch, N01Nonlinear · 0–1000 мс. Можно сравнить первое и последнее события в пачке при двух способах расчёта. Особый интерес представляет влияние одной ветви при неизменном воздействии на другую.

### [Суммация сигналов в разветвлённом дендрите](https://neuromodeler.ru/index.php?Itemid=676&id=88&lang=ru&option=com_content&view=article)

Четыре синапса возбуждают разные части дендритного дерева по очереди. Сигналы встречаются в узлах ветвления. До генератора доходит уже сглаженная волна, в которой ещё можно различить вклад отдельных входов.

N02Tree · 480–750 мс. Если задать одинаковые моменты стимуляции, можно сравнить синхронный и последовательный ответы. Дополнительно можно сопоставить потенциал тела с сигналом на входе генератора.

### [Распространение возбуждения в кабельной и сегментной моделях](https://neuromodeler.ru/index.php?Itemid=676&id=110&lang=ru&option=com_content&view=article)

В кабельной модели потенциал рассчитывается вдоль волокна, а в сегментной возбуждение передаётся между связанными участками мембраны. Два подхода по-разному описывают расстояние от источника до места наблюдения.

CableNeuronMulti, CableNeuronMulti_Lengths · 0–30 мс. Полезно отдельно менять длину кабеля и шаг сетки, сохраняя физическое положение точки наблюдения. Если максимум смещается вместе с шагом, количественная оценка задержки требует дополнительной проверки.

### [Усиление входа и пресинаптическое торможение](https://neuromodeler.ru/index.php?Itemid=676&id=107&lang=ru&option=com_content&view=article)

Сила возбуждения зависит от усиления входного сигнала и от механизма, ограничивающего синаптическую передачу. Изменение обоих факторов одновременно затрудняет оценку вклада торможения. Здесь доступна исходная конфигурация для самостоятельного сравнения. Специальные варианты из материала сайта в неё не входят.

Fig5 · 100–200 мс. Можно сохранить исходную кривую, изменить только усиление, а затем отдельно включить торможение при прежнем усилении. Для сравнения пригодятся максимум потенциала и число разрядов.

### [Временная суммация возбуждения в дендрите](https://neuromodeler.ru/index.php?Itemid=676&id=83&lang=ru&option=com_content&view=article)

Следующий импульс может прийти до того, как мембрана успела вернуться к исходному состоянию. Тогда ответы накладываются друг на друга, а активность иногда продолжается и после последнего входного импульса.

N03Capacity, SlowComparison · 0–10000 мс. Можно проследить, как ёмкость дендрита влияет на длительность последействия, и подобрать интервал, при котором отдельные ответы становятся различимыми.

### [Химическая и электрическая передача возбуждения](https://neuromodeler.ru/index.php?Itemid=676&id=85&lang=ru&option=com_content&view=article)

При химической передаче изменение потенциала связано с выделением и распадом медиатора. При электрической связи на соседний участок действует сигнал первой клетки. Разницу удобно наблюдать по началу ответа и составу пачки.

N02Inputs, N02Electric · 180–450 мс. Можно сравнить прямое возбуждение с воздействием через синапс. В паре нейронов задержку передачи удобнее отсчитывать от первого разряда передающей клетки.

### [Частотная характеристика нейрона](https://neuromodeler.ru/index.php?Itemid=676&id=87&lang=ru&option=com_content&view=article)

Один входной импульс способен вызвать несколько разрядов, а при частой стимуляции клетка может не успеть восстановиться. Из-за этого частота ответа меняется с частотой входа нелинейно.

N02Rate · 0–1000 мс. Серия при разных частотах помогает найти диапазоны, в которых отношение числа выходных импульсов к числу входных почти постоянно. Представляет интерес различие между стимуляцией тела и дендрита.

### [Размер тела и состав пачки разрядов](https://neuromodeler.ru/index.php?Itemid=676&id=86&lang=ru&option=com_content&view=article)

Дендрит передаёт одинаковое воздействие к телам разного размера. В зависимости от числа участков тела меняется ход потенциала у генератора, а вместе с ним момент начала и продолжительность пачки.

N02Size · 0–700 мс. Можно сравнить число разрядов и интервалы между ними. При укороченной стимуляции особенно хорошо заметно, как долго активность сохраняется после выключения входа.

### [Пейсмекерная активность нейрона](https://neuromodeler.ru/index.php?Itemid=676&id=89&lang=ru&option=com_content&view=article)

Обратная связь генератора воздействует на разные участки мембраны. После перезарядки мембрана снова может достигнуть порога, и клетка поддерживает ритм без последовательности внешних импульсов.

N02Pace · 0–1000 мс. Можно сопоставить длительность первого цикла и период установившейся активности, а затем проверить, как меняется ритм при изменении глубины обратной связи.

### [Переключение устойчивых состояний мембраны](https://neuromodeler.ru/index.php?Itemid=676&id=90&lang=ru&option=com_content&view=article)

Связанные участки мембраны способны сохранять возбуждение после окончания короткого стимула. Следующее воздействие приходит к клетке, состояние которой уже зависит от предыдущего импульса.

N02Multi · 0–992 мс. Изменяя момент второго воздействия, можно проследить переход к другому уровню потенциала и определить, в каких условиях активность прекращается или возобновляется.

### [Колебания в кольце из двух нейронов](https://neuromodeler.ru/index.php?Itemid=676&id=91&lang=ru&option=com_content&view=article)

Возбуждение первой клетки передаётся второй и по обратной связи возвращается к первой. На общей шкале времени хорошо видно, как чередуются разряды партнёров и сохраняется ли ритм после прекращения внешнего воздействия.

N02Six, N02Long · 0–992 мс. Можно сравнить сдвиг первых разрядов с установившимся ритмом. Изменение сопротивления одного синапса позволяет проследить, как сила связи влияет на согласованность клеток.

### [Возвратное торможение в системе мотонейрона и клетки Реншоу](https://neuromodeler.ru/index.php?Itemid=676&id=108&lang=ru&option=com_content&view=article)

Разряд мотонейрона возбуждает клетку Реншоу. Возвращаясь к мотонейрону, тормозной сигнал может задержать следующий разряд или завершить пачку. Сопоставление с разомкнутой цепью помогает проследить действие обратной связи.

N05Return, N05Profile, N05Edges · 150–1000 мс. Можно сравнить момент первого ответа клетки Реншоу и ближайший к нему разряд мотонейрона. При изменении силы торможения интересно проследить, какие разряды исчезают первыми.

### [Переходные процессы в ионных механизмах](https://neuromodeler.ru/index.php?Itemid=676&id=109&lang=ru&option=com_content&view=article)

Два механизма могут приводить мембрану к одному установившемуся потенциалу, но с разной скоростью. Переходный процесс здесь иллюстрирует одиночный участок с синапсом. Отдельная таблица стационарных значений относится к материалам исследования.

SingleComparison · 100–200 мс. Можно сопоставить время нарастания и конечный уровень потенциала при изменении сопротивления. Одна эта конфигурация не воспроизводит все стационарные кривые статьи.

### [Временные характеристики импульсной активности](https://neuromodeler.ru/index.php?Itemid=676&id=111&lang=ru&option=com_content&view=article)

Две последовательности с одинаковым числом разрядов могут заметно различаться по моментам возникновения импульсов и длительности пауз. На записях двух клеток видны начала и окончания импульсов и задержка передачи между ними.

N05Edges · 150–1000 мс. Можно сравнить частоту по числу событий за выбранное время и по межимпульсным интервалам. При переносе границы окна внутрь пачки оценки могут разойтись.

## Штатные конфигурации

Архив означает ранее записанные результаты NeuroModeler. Звёздочка отмечает рабочую реконструкцию. В столбце Simulink указан идентификатор отдельной записи с переменным шагом.

| № | Эксперимент | Конфигурация | Гц | Такты | Каналы | Источник | Simulink |
|---:|---|---|---:|---:|---:|---|---|
| 1 | Восстановление потенциала в IaF и CSNM | [Fig5](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/README.md) | 8000 | 3200 | 7 | Архив | 001-A-0 |
| 2 | Амплитуда ответа при теле из одного участка | [Fig6_S1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S1/README.md) | 8000 | 1600 | 13 | Архив |  |
| 3 | Амплитуда ответа при теле из двух участков | [Fig6_S2](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S2/README.md) | 8000 | 1600 | 13 | Архив |  |
| 4 | Амплитуда ответа при теле из трёх участков | [Fig6_S3](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S3/README.md) | 8000 | 1600 | 13 | Архив |  |
| 5 | Амплитуда ответа при теле из четырёх участков | [Fig6_S4](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S4/README.md) | 8000 | 1600 | 13 | Архив |  |
| 6 | Суммация сигналов от одного до пяти синапсов | [Fig7_K1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K1/README.md) | 8000 | 1600 | 16 | Архив |  |
| 7 | Суммация сигналов от шести до десяти синапсов | [Fig7_K6](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K6/README.md) | 8000 | 1600 | 16 | Архив |  |
| 8 | Задержка при теле из одного участка | [Fig8_S1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S1/README.md) | 8000 | 1600 | 13 | Архив |  |
| 9 | Задержка при теле из двух участков | [Fig8_S2](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S2/README.md) | 8000 | 1600 | 13 | Архив |  |
| 10 | Отклик двух кабельных моделей на короткий импульс | [CableModelTest *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableModelTest/README.md) | 8000 | 1600 | 18 | Новый контроль |  |
| 11 | Передача сигнала в кабеле и интеграторе с утечкой | [CableNeuron](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuron/README.md) | 2000 | 400 | 39 | Новый контроль |  |
| 12 | Сопоставление кабеля с точечным нейроном и IaF | [CableNeuronClassic](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronClassic/README.md) | 2000 | 400 | 30 | Новый контроль |  |
| 13 | Отклик кабельной и сегментной моделей на общий импульс | [CableNeuronMulti](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti/README.md) | 2000 | 400 | 74 | Новый контроль |  |
| 14 | Сравнение кабельной модели и нескольких реализаций CSNM | [CableNeuronMulti_CSNM](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM/README.md) | 2000 | 400 | 155 | Новый контроль |  |
| 15 | Число дендритов в сегментном нейроне | [CableNeuronMulti_CSNM_Nd](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_Nd/README.md) | 2000 | 400 | 377 | Новый контроль |  |
| 16 | Число синапсов в сегментном нейроне | [CableNeuronMulti_CSNM_Nsyn](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_Nsyn/README.md) | 2000 | 400 | 127 | Новый контроль |  |
| 17 | Сегментное представление кабеля в версии 95 | [CableNeuronMulti_CSNM_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_ver95/README.md) | 2000 | 400 | 40 | Новый контроль |  |
| 18 | Диаметр дендрита и распространение сигнала | [CableNeuronMulti_Diameters](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters/README.md) | 2000 | 400 | 78 | Новый контроль |  |
| 19 | Диаметр дендрита и распространение сигнала · версия 101 | [CableNeuronMulti_Diameters_ver101](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver101/README.md) | 2000 | 400 | 82 | Новый контроль |  |
| 20 | Диаметр дендрита и распространение сигнала · версия 93 | [CableNeuronMulti_Diameters_ver93](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver93/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| 21 | Диаметр дендрита и распространение сигнала · версия 94 | [CableNeuronMulti_Diameters_ver94](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver94/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| 22 | Диаметр дендрита и распространение сигнала · версия 95 | [CableNeuronMulti_Diameters_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver95/README.md) | 2000 | 400 | 106 | Новый контроль |  |
| 23 | Диаметр дендрита и распространение сигнала · серия II | [CableNeuronMulti_II_Diameters](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_II_Diameters/README.md) | 2000 | 400 | 98 | Новый контроль |  |
| 24 | Длина дендрита и распространение сигнала · серия II | [CableNeuronMulti_II_Lengths](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_II_Lengths/README.md) | 2000 | 400 | 74 | Новый контроль |  |
| 25 | Длина дендрита и распространение сигнала · версия 101 | [CableNeuronMulti_Lenghts_ver101](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lenghts_ver101/README.md) | 2000 | 400 | 82 | Новый контроль |  |
| 26 | Длина дендрита и распространение сигнала · версия 95 | [CableNeuronMulti_Lenghts_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lenghts_ver95/README.md) | 2000 | 400 | 114 | Новый контроль |  |
| 27 | Длина дендрита и распространение сигнала | [CableNeuronMulti_Lengths *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths/README.md) | 2000 | 400 | 102 | Новый контроль |  |
| 28 | Длина дендрита и распространение сигнала · версия 93 | [CableNeuronMulti_Lengths_ver93](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver93/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| 29 | Длина дендрита и распространение сигнала · версия 94 | [CableNeuronMulti_Lengths_ver94](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver94/README.md) | 2000 | 400 | 2704 | Новый контроль |  |
| 30 | Отклики составных нейронов NSPNeuronBio2 | [CableNeuronMulti_NSPNeuronBio2](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_NSPNeuronBio2/README.md) | 2000 | 400 | 209 | Новый контроль |  |
| 31 | Синаптическая передача в NSPNeuronBio2 | [CableNeuronMulti_NSPNeuronBio2_syns](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_NSPNeuronBio2_syns/README.md) | 2000 | 400 | 144 | Новый контроль |  |
| 32 | Влияние мелкой сетки на отклик кабеля | [CableNeuronMulti_short_dx](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_short_dx/README.md) | 2000 | 400 | 38 | Новый контроль |  |
| 33 | Число ветвей кабельной модели в версии 101 | [CableNeuronMulti_ver101_Nd](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nd/README.md) | 2000 | 400 | 293 | Новый контроль |  |
| 34 | Согласование параметров ветвей в версии 101 | [CableNeuronMulti_ver101_Nd_matching](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nd_matching/README.md) | 2000 | 400 | 1485 | Новый контроль |  |
| 35 | Суммация синапсов в кабельной модели версии 101 | [CableNeuronMulti_ver101_Nsyn](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nsyn/README.md) | 2000 | 400 | 87 | Новый контроль |  |
| 36 | Влияние параметров мембраны на кабельный ответ | [CableNeuronParametersTest *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronParametersTest/README.md) | 2000 | 400 | 62 | Новый контроль |  |
| 37 | Интегрирование с утечкой и пороговый ответ | [LIF-Neuron](../../../Bin/Configs/SpikeSamples/NM-Neurons/LIF-Neuron/README.md) | 2000 | 400 | 30 | Новый контроль |  |
| 38 | Влияние метода расчёта на момент разряда | [CSNMMethods](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods/README.md) | 8000 | 8000 | 9 | Архив |  |
| 39 | Порог и сброс в интеграторе с утечкой | [IaFComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFComparison/README.md) | 8000 | 3200 | 8 | Архив |  |
| 40 | Расчёт синаптического тока в середине шага | [IaFMidpoint](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFMidpoint/README.md) | 8000 | 3200 | 8 | Архив |  |
| 41 | Передача возбуждения через развилку дендрита | [N01Branch](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Branch/README.md) | 8000 | 8000 | 5 | Архив |  |
| 42 | Нелинейный ионный механизм в узле ветвления | [N01Nonlinear](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Nonlinear/README.md) | 8000 | 8000 | 5 | Архив |  |
| 43 | Электрическая связь между двумя клетками | [N02Electric](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Electric/README.md) | 32000 | 32259 | 5 | Архив |  |
| 44 | Химический и электрический входы одиночной клетки | [N02Inputs](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Inputs/README.md) | 32000 | 32259 | 5 | Архив |  |
| 45 | Взаимное возбуждение при торможении обоих нейронов | [N02Long](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Long/README.md) | 32000 | 32259 | 5 | Архив | 012-A-0 |
| 46 | Переключение активности тормозным импульсом | [N02Multi](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Multi/README.md) | 32000 | 32259 | 6 | Архив |  |
| 47 | Самоподдерживающиеся разряды при обратной связи | [N02Pace](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Pace/README.md) | 8000 | 8000 | 5 | Архив |  |
| 48 | Частота разрядов при разном размере тела | [N02Rate](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Rate/README.md) | 8000 | 8000 | 5 | Архив |  |
| 49 | Кольцо из двух нейронов с шестью участками тела | [N02Six](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Six/README.md) | 32000 | 32259 | 5 | Архив | 012-A-0 |
| 50 | Пачечный ответ при разном размере тела | [N02Size](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Size/README.md) | 8000 | 5600 | 5 | Архив |  |
| 51 | Последовательное возбуждение четырёх ветвей | [N02Tree](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Tree/README.md) | 8000 | 8000 | 9 | Архив | 009-A-0 |
| 52 | Ёмкость дендрита и длительность последействия | [N03Capacity](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N03Capacity/README.md) | 4000 | 40000 | 11 | Архив |  |
| 53 | Передача импульсов без возвратного торможения | [N05Edges](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Edges/README.md) | 8000 | 8000 | 5 | Архив | 016-B_T350_open_long-0 |
| 54 | Профиль проводимости тормозного синапса | [N05Profile](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Profile/README.md) | 8000 | 8000 | 5 | Архив | 016-B_50_long-0 |
| 55 | Замкнутая цепь мотонейрона и клетки Реншоу | [N05Return](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Return/README.md) | 8000 | 8000 | 5 | Архив | 016-B_50-0 |
| 56 | Отдельный участок мембраны с одним синапсом | [SingleComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SingleComparison/README.md) | 8000 | 3200 | 8 | Архив |  |
| 57 | Накопление возбуждения между импульсами | [SlowComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SlowComparison/README.md) | 8000 | 3200 | 9 | Архив |  |
| 58 | Отклик разных реализаций спайкового нейрона | [NeuronComparation](../../../Bin/Configs/SpikeSamples/NM-Neurons/NeuronComparation/README.md) | 2000 | 400 | 50 | Новый контроль |  |
| 59 | Синаптическая пластичность по правилу Хебба | [NM-PN-01-HebbNeuron-1M1St1In1 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-01-HebbNeuron-1M1St1In1/README.md) | 2000 | 400 | 25 | Новый контроль |  |
| 60 | Базовая клетка с одним участком мембраны | [NM-PN-01-Neuron-1M1St1In1 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-01-Neuron-1M1St1In1/README.md) | 2000 | 400 | 21 | Новый контроль |  |
| 61 | Суммация нескольких входов на одном участке | [NM-PN-02-Neuron-1M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-02-Neuron-1M1St3In3/README.md) | 2000 | 400 | 24 | Новый контроль |  |
| 62 | Разветвлённая мембрана с четырьмя дендритами | [NM-PN-03-Neuron-4M4D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-03-Neuron-4M4D3St3In/README.md) | 2000 | 400 | 295 | Новый контроль |  |
| 63 | Три участка тела при нескольких входах | [NM-PN-04-Neuron-3M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-04-Neuron-3M1St3In3/README.md) | 2000 | 400 | 58 | Новый контроль |  |
| 64 | Четыре участка тела и один дендрит | [NM-PN-05-Neuron-4M1D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-05-Neuron-4M1D3St3In/README.md) | 2000 | 400 | 142 | Новый контроль |  |
| 65 | Четыре дендрита при одном участке тела | [NM-PN-06-Neuron-1M4D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-06-Neuron-1M4D3St3In/README.md) | 2000 | 400 | 91 | Новый контроль |  |
| 66 | Последействие в клетке LTM с одним участком тела | [NM-PN-07-LtmNeuron-1M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-07-LtmNeuron-1M1St3In3/README.md) | 2000 | 400 | 41 | Новый контроль |  |
| 67 | Последействие в клетке LTM с тремя участками тела | [NM-PN-08-LtmNeuron-3M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-08-LtmNeuron-3M1St3In3/README.md) | 2000 | 400 | 75 | Новый контроль |  |
| 68 | Размер тела и активность в исторической серии NM-PN | [NM-PN-NeuronSizeActivity *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-NeuronSizeActivity/README.md) | 2000 | 400 | 213 | Новый контроль |  |
