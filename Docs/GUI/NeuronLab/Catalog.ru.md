# Каталог опытов

## Разборы

### [Что происходит после первого разряда?](https://neuromodeler.ru/index.php?Itemid=676&id=72&lang=ru&option=com_content&view=article)

Рис. 5, 2022. У IaF происходит сброс потенциала, у CSNM действует обратная связь. В Fig5 при 8 кГц входы приходят около 100 и 300 мс. Максимумы восстановления в выбранном интервале около −0,06524 и −0,06338 в условных единицах. Считайте задержки от фактического фронта.

Fig5, IaFComparison, IaFMidpoint · 105–200 мс. Сопоставьте режимы интегрирования. В IaFMidpoint отключите UseMidpointCurrent и сравните сдвиг на один шаг.

### [Размер сомы и амплитуда ответа](https://neuromodeler.ru/index.php?Itemid=676&id=106&lang=ru&option=com_content&view=article)

Рис. 6, 2022. В каждой из четырёх групп зафиксирован размер сомы и изменяется удаление синапса. Сопоставьте 16 максимумов относительно одного уровня покоя. Разные размеры меняют распределение заряда.

Fig6_S1, Fig6_S2, Fig6_S3, Fig6_S4, SingleComparison · 100–200 мс. Постройте карту амплитуд по Ns и Nd. Не меняйте Gain между точками.

### [Сколько дают дополнительные синапсы?](https://neuromodeler.ru/index.php?Itemid=676&id=74&lang=ru&option=com_content&view=article)

Рис. 7, 2022. Вход общий для десяти вариантов. Сравните прибавку максимума при переходе от одного синапса к двум и от девяти к десяти. Изменение движущей силы тока ограничивает суммацию.

Fig7_K1, Fig7_K6 · 100–200 мс. Измените сопротивление синапсов и сравните наклон зависимости.

### [Как длина дендрита изменяет задержку?](https://neuromodeler.ru/index.php?Itemid=676&id=73&lang=ru&option=com_content&view=article)

Рис. 8, 2022. Удаление входа меняет время достижения порога. Отсутствие разряда при подпороговом ответе не означает нулевую задержку.

Fig8_S1, Fig8_S2, CSNMMethods · 100–200 мс. Сравните моменты первых событий при Ns=1 и Ns=2. Повторите на более частой сетке.

### [Ветвление и нелинейный ионный механизм](https://neuromodeler.ru/index.php?Itemid=676&id=84&lang=ru&option=com_content&view=article)

Сопоставление Small1 с рис. 9 работы 2009 года. Вклад длинной и короткой ветвей сходится в общем участке. Для каталога N01 имеется неоднозначность библиографической привязки. Оценивайте отдельно количество и положение разрядов.

N01Branch, N01Nonlinear · 0–1000 мс. Измените один вход и рассмотрите участок слияния ветвей.

### [Как суммируются четыре входа?](https://neuromodeler.ru/index.php?Itemid=676&id=88&lang=ru&option=com_content&view=article)

Рис. 7, 2012. Четыре импульса разделены 50 мс. Сравните потенциал до инерционного звена Spaced.Output и после него Spaced.GeneratorTrace, затем с NSpaced.LTZone.OutputPotential. Здесь показан один из вариантов рисунка.

N02Tree · 480–750 мс. Поставьте все четыре Delay равными 0,5 с. Сравните максимум и время его достижения.

### [Как проходит возбуждение вдоль кабеля?](https://neuromodeler.ru/index.php?Itemid=676&id=110&lang=ru&option=com_content&view=article)

В разностной модели важна передача состояния между тактами. Наблюдается последний внутренний узел при фиксированной правой границе. Число узлов кабеля и число сегментов CSNM измеряют разные свойства. Штатный пример и контроль 200 мкм имеют разные условия.

CableNeuronMulti, CableNeuronMulti_Lengths · 0–30 мс. Сравните ContinuousCable при 8 кГц и длине 200 мкм. Повторите при меньшем dx и проверьте координату измерения.

### [Пресинаптическое торможение и усиление](https://neuromodeler.ru/index.php?Itemid=676&id=107&lang=ru&option=com_content&view=article)

Варианты статьи 2022 года различаются двумя факторами. C2 использует Gain=0,3 без торможения, C3 использует Gain=1 с торможением. Штатный Fig5 даёт исходную запись 8 кГц. Для специального сравнения нужна сетка 64 кГц.

Fig5 · 100–200 мс. Запустите дополнительные C2 и C3. Затем поменяйте только Gain для разделения эффектов.

### [Временная суммация возбуждения](https://neuromodeler.ru/index.php?Itemid=676&id=83&lang=ru&option=com_content&view=article)

Рис. 4, 2012. Семь входных импульсов формируют отдельные ответы либо длительную деполяризацию. Сопоставьте две ёмкости при общем входе и неизменных временах стимулов.

N03Capacity, SlowComparison · 0–10000 мс. Измените период стимуляции. Найдите интервал, при котором потенциал не успевает восстановиться.

### [Химическая или электрическая передача?](https://neuromodeler.ru/index.php?Itemid=676&id=85&lang=ru&option=com_content&view=article)

Опыт N02, 2012. Химический вход проходит через синапс. Электрический связан с ионными вкладами. В паре измеряйте задержку приёмника относительно реакции первой клетки.

N02Inputs, N02Electric · 180–450 мс. Сравните возбуждение дендрита и сомы. Сохраните одинаковыми фактические входы.

### [Частотная характеристика](https://neuromodeler.ru/index.php?Itemid=676&id=87&lang=ru&option=com_content&view=article)

FFCharacteristic и FFCharacteristicBySize, 2012. В сохранённой конфигурации проверена точка 20 Гц. Один запуск не описывает всю зависимость. Фронты и частота зависят от границ окна.

N02Rate · 0–1000 мс. Выполните серию по частоте и измерьте частоту выхода двумя способами.

### [Размер сомы и число разрядов в пачке](https://neuromodeler.ru/index.php?Itemid=676&id=86&lang=ru&option=com_content&view=article)

Рис. 5, 2012. При общем входе сравните задержку и число фронтов в пачке для разных размеров сомы. Сопоставьте одиночное воздействие с короткой последовательностью.

N02Size · 0–700 мс. Сократите стимуляцию до одного импульса и проверьте сохранение пачки.

### [Как возникает пейсмекерная активность?](https://neuromodeler.ru/index.php?Itemid=676&id=89&lang=ru&option=com_content&view=article)

Рис. 9, 2012. При отсутствии внешнего стимула перезаряд охватывает несколько участков мембраны. После переходного процесса сравните периоды устойчивых разрядов.

N02Pace · 0–1000 мс. Изменяйте глубину обратной связи при постоянной длине дендрита.

### [Переключение состояний мембраны](https://neuromodeler.ru/index.php?Itemid=676&id=90&lang=ru&option=com_content&view=article)

Рис. 11, 2012. Два взаимосвязанных участка поддерживают возбуждение после окончания воздействия. Рассмотрите остаточный потенциал, прекращение и восстановление активности.

N02Multi · 0–992 мс. Сдвиньте второй импульс и сравните время переключения.

### [Колебания в кольце из двух нейронов](https://neuromodeler.ru/index.php?Itemid=676&id=91&lang=ru&option=com_content&view=article)

Рис. 15, 2012. После одного входного импульса активность поддерживается взаимным возбуждением. Сравните последовательности A и B, интервалы внутри пачек и между ними. Для архива первые 32000 шагов занимают 992 мс.

N02Six, N02Long · 0–992 мс. Разорвите одну обратную связь в копии. Определите, исчезает ли устойчивая активность.

### [Мотонейрон и клетка Реншоу](https://neuromodeler.ru/index.php?Itemid=676&id=108&lang=ru&option=com_content&view=article)

Рис. 8–10, 2015. Возвратное торможение изменяет состав пачки. N05Profile воспроизводит механизм частично. Не смешивайте штатную сетку 8 кГц с вариантами K1 и K2 при 64 кГц.

N05Return, N05Profile, N05Edges · 150–1000 мс. Проследите первое возбуждение клетки Реншоу и следующий разряд мотонейрона. Сравните K1 и K2.

### [Стационарные и переходные характеристики](https://neuromodeler.ru/index.php?Itemid=676&id=109&lang=ru&option=com_content&view=article)

В работе 2015 года ионные механизмы могут давать одинаковые установившиеся значения при разных переходных процессах. Для количественного разбора используйте приложенную таблицу Stationary. SingleComparison иллюстрирует переходный процесс отдельно.

SingleComparison · 100–200 мс. Измените отношение сопротивлений. Сравните установившееся значение и время нарастания.

### [Как сопоставить две последовательности событий?](https://neuromodeler.ru/index.php?Itemid=676&id=111&lang=ru&option=com_content&view=article)

Временной анализ N05. Сравните число разрядов за интервал и обратную величину среднего межимпульсного интервала. Длительности требуют двух фронтов. Для сопоставления начала событий используйте окно ±0,25 мс.

N05Edges · 150–1000 мс. Сузьте окно до границы пачки. Проверьте, как меняются обе частоты и число непарных событий.

## Штатные проекты

Архив означает ранее записанные результаты NeuroModeler. Звёздочка отмечает рабочую реконструкцию. В столбце Simulink указан идентификатор отдельной записи с переменным шагом.

| Проект | Гц | Такты | Каналы | Источник | Simulink |
|---|---:|---:|---:|---|---|
| [Fig5](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/README.md) | 8000 | 3200 | 7 | Архив | 001-A-0 |
| [Fig6_S1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S1/README.md) | 8000 | 1600 | 13 | Архив |  |
| [Fig6_S2](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S2/README.md) | 8000 | 1600 | 13 | Архив |  |
| [Fig6_S3](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S3/README.md) | 8000 | 1600 | 13 | Архив |  |
| [Fig6_S4](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S4/README.md) | 8000 | 1600 | 13 | Архив |  |
| [Fig7_K1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K1/README.md) | 8000 | 1600 | 16 | Архив |  |
| [Fig7_K6](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K6/README.md) | 8000 | 1600 | 16 | Архив |  |
| [Fig8_S1](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S1/README.md) | 8000 | 1600 | 13 | Архив |  |
| [Fig8_S2](../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S2/README.md) | 8000 | 1600 | 13 | Архив |  |
| [CableModelTest *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableModelTest/README.md) | 8000 | 1600 | 18 | Новый контроль |  |
| [CableNeuron](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuron/README.md) | 2000 | 400 | 39 | Новый контроль |  |
| [CableNeuronClassic](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronClassic/README.md) | 2000 | 400 | 30 | Новый контроль |  |
| [CableNeuronMulti](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti/README.md) | 2000 | 400 | 74 | Новый контроль |  |
| [CableNeuronMulti_CSNM](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM/README.md) | 2000 | 400 | 155 | Новый контроль |  |
| [CableNeuronMulti_CSNM_Nd](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_Nd/README.md) | 2000 | 400 | 377 | Новый контроль |  |
| [CableNeuronMulti_CSNM_Nsyn](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_Nsyn/README.md) | 2000 | 400 | 127 | Новый контроль |  |
| [CableNeuronMulti_CSNM_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_CSNM_ver95/README.md) | 2000 | 400 | 40 | Новый контроль |  |
| [CableNeuronMulti_Diameters](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters/README.md) | 2000 | 400 | 78 | Новый контроль |  |
| [CableNeuronMulti_Diameters_ver101](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver101/README.md) | 2000 | 400 | 82 | Новый контроль |  |
| [CableNeuronMulti_Diameters_ver93](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver93/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| [CableNeuronMulti_Diameters_ver94](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver94/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| [CableNeuronMulti_Diameters_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Diameters_ver95/README.md) | 2000 | 400 | 106 | Новый контроль |  |
| [CableNeuronMulti_II_Diameters](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_II_Diameters/README.md) | 2000 | 400 | 98 | Новый контроль |  |
| [CableNeuronMulti_II_Lengths](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_II_Lengths/README.md) | 2000 | 400 | 74 | Новый контроль |  |
| [CableNeuronMulti_Lenghts_ver101](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lenghts_ver101/README.md) | 2000 | 400 | 82 | Новый контроль |  |
| [CableNeuronMulti_Lenghts_ver95](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lenghts_ver95/README.md) | 2000 | 400 | 114 | Новый контроль |  |
| [CableNeuronMulti_Lengths *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths/README.md) | 2000 | 400 | 102 | Новый контроль |  |
| [CableNeuronMulti_Lengths_ver93](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver93/README.md) | 2000 | 400 | 10 | Новый контроль |  |
| [CableNeuronMulti_Lengths_ver94](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver94/README.md) | 2000 | 400 | 2704 | Новый контроль |  |
| [CableNeuronMulti_NSPNeuronBio2](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_NSPNeuronBio2/README.md) | 2000 | 400 | 209 | Новый контроль |  |
| [CableNeuronMulti_NSPNeuronBio2_syns](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_NSPNeuronBio2_syns/README.md) | 2000 | 400 | 144 | Новый контроль |  |
| [CableNeuronMulti_short_dx](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_short_dx/README.md) | 2000 | 400 | 38 | Новый контроль |  |
| [CableNeuronMulti_ver101_Nd](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nd/README.md) | 2000 | 400 | 293 | Новый контроль |  |
| [CableNeuronMulti_ver101_Nd_matching](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nd_matching/README.md) | 2000 | 400 | 1485 | Новый контроль |  |
| [CableNeuronMulti_ver101_Nsyn](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_ver101_Nsyn/README.md) | 2000 | 400 | 87 | Новый контроль |  |
| [CableNeuronParametersTest *](../../../Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableNeuronParametersTest/README.md) | 2000 | 400 | 62 | Новый контроль |  |
| [LIF-Neuron](../../../Bin/Configs/SpikeSamples/NM-Neurons/LIF-Neuron/README.md) | 2000 | 400 | 30 | Новый контроль |  |
| [CSNMMethods](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods/README.md) | 8000 | 8000 | 9 | Архив |  |
| [IaFComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFComparison/README.md) | 8000 | 3200 | 8 | Архив |  |
| [IaFMidpoint](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFMidpoint/README.md) | 8000 | 3200 | 8 | Архив |  |
| [N01Branch](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Branch/README.md) | 8000 | 8000 | 5 | Архив |  |
| [N01Nonlinear](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Nonlinear/README.md) | 8000 | 8000 | 5 | Архив |  |
| [N02Electric](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Electric/README.md) | 32000 | 32259 | 5 | Архив |  |
| [N02Inputs](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Inputs/README.md) | 32000 | 32259 | 5 | Архив |  |
| [N02Long](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Long/README.md) | 32000 | 32259 | 5 | Архив | 012-A-0 |
| [N02Multi](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Multi/README.md) | 32000 | 32259 | 6 | Архив |  |
| [N02Pace](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Pace/README.md) | 8000 | 8000 | 5 | Архив |  |
| [N02Rate](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Rate/README.md) | 8000 | 8000 | 5 | Архив |  |
| [N02Six](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Six/README.md) | 32000 | 32259 | 5 | Архив | 012-A-0 |
| [N02Size](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Size/README.md) | 8000 | 5600 | 5 | Архив |  |
| [N02Tree](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Tree/README.md) | 8000 | 8000 | 9 | Архив | 009-A-0 |
| [N03Capacity](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N03Capacity/README.md) | 4000 | 40000 | 11 | Архив |  |
| [N05Edges](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Edges/README.md) | 8000 | 8000 | 5 | Архив | 016-B_T350_open_long-0 |
| [N05Profile](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Profile/README.md) | 8000 | 8000 | 5 | Архив | 016-B_50_long-0 |
| [N05Return](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Return/README.md) | 8000 | 8000 | 5 | Архив | 016-B_50-0 |
| [SingleComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SingleComparison/README.md) | 8000 | 3200 | 8 | Архив |  |
| [SlowComparison](../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SlowComparison/README.md) | 8000 | 3200 | 9 | Архив |  |
| [NeuronComparation](../../../Bin/Configs/SpikeSamples/NM-Neurons/NeuronComparation/README.md) | 2000 | 400 | 50 | Новый контроль |  |
| [NM-PN-01-HebbNeuron-1M1St1In1 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-01-HebbNeuron-1M1St1In1/README.md) | 2000 | 400 | 25 | Новый контроль |  |
| [NM-PN-01-Neuron-1M1St1In1 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-01-Neuron-1M1St1In1/README.md) | 2000 | 400 | 21 | Новый контроль |  |
| [NM-PN-02-Neuron-1M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-02-Neuron-1M1St3In3/README.md) | 2000 | 400 | 24 | Новый контроль |  |
| [NM-PN-03-Neuron-4M4D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-03-Neuron-4M4D3St3In/README.md) | 2000 | 400 | 295 | Новый контроль |  |
| [NM-PN-04-Neuron-3M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-04-Neuron-3M1St3In3/README.md) | 2000 | 400 | 58 | Новый контроль |  |
| [NM-PN-05-Neuron-4M1D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-05-Neuron-4M1D3St3In/README.md) | 2000 | 400 | 142 | Новый контроль |  |
| [NM-PN-06-Neuron-1M4D3St3In *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-06-Neuron-1M4D3St3In/README.md) | 2000 | 400 | 91 | Новый контроль |  |
| [NM-PN-07-LtmNeuron-1M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-07-LtmNeuron-1M1St3In3/README.md) | 2000 | 400 | 41 | Новый контроль |  |
| [NM-PN-08-LtmNeuron-3M1St3In3 *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-08-LtmNeuron-3M1St3In3/README.md) | 2000 | 400 | 75 | Новый контроль |  |
| [NM-PN-NeuronSizeActivity *](../../../Bin/Configs/SpikeSamples/NM-Neurons/NM-PN-NeuronSizeActivity/README.md) | 2000 | 400 | 213 | Новый контроль |  |
