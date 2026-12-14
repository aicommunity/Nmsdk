# От публикации к конфигурации NeuroModeler

Выберите тему и откройте файл project.ini в каталоге проекта. Команда **Project Description** открывает инструкцию. Частота в таблице определяет шаг моделирования. Потенциал выражен в условных безразмерных единицах.

В правой колонке приведены родственные серии из [сопоставления с Simulink](Matched-Cases.csv). Совпадение темы не гарантирует совпадения воздействий, параметров и метода. Для проверки конкретного расчёта сопоставьте поля group, case и Hz с [перечнем компонентов](Project-Atlas.csv) и сверьте протокол. SlowControl — отдельная контрольная схема Simulink, построенная для SlowComparison. В поле related_model указан сценарий её создания.

В перечне Ns, Nd, Nsyn, Mode, Gain и ModelVariant относятся к эталонному компоненту. Пустое поле означает отсутствие явной записи в Model_00.xml. В столбце native_classes приведён состав штатного нейрона по сохранённой схеме до Build().

## [2022](https://andjournal.sgu.ru/ru/node/6012)

Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink
---|---|---:|---|---
[Fig5](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini) | [Рисунок 5. Ответ интегратора с утечкой и сегментного нейрона](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/README.md) | 8000 | IaF, CSNM | Fig5
[Fig6_S1](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S1/project.ini) | [Рисунок 6. Влияние длины дендрита при Ns = 1](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S1/README.md) | 8000 | S1D0, S1D1, S1D2, S1D3 | Fig6_S1
[Fig6_S2](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S2/project.ini) | [Рисунок 6. Влияние длины дендрита при Ns = 2](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S2/README.md) | 8000 | S2D0, S2D1, S2D2, S2D3 | Fig6_S2
[Fig6_S3](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S3/project.ini) | [Рисунок 6. Влияние длины дендрита при Ns = 3](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S3/README.md) | 8000 | S3D0, S3D1, S3D2, S3D3 | Fig6_S3
[Fig6_S4](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S4/project.ini) | [Рисунок 6. Влияние длины дендрита при Ns = 4](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig6_S4/README.md) | 8000 | S4D0, S4D1, S4D2, S4D3 | Fig6_S4
[Fig7_K1](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K1/project.ini) | [Рисунок 7. Синхронное возбуждение синапсов от 1 до 5](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K1/README.md) | 8000 | Syn1, Syn2, Syn3, Syn4, Syn5 | Fig7_K1
[Fig7_K6](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K6/project.ini) | [Рисунок 7. Синхронное возбуждение синапсов от 6 до 10](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig7_K6/README.md) | 8000 | Syn6, Syn7, Syn8, Syn9, Syn10 | Fig7_K6
[Fig8_S1](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S1/project.ini) | [Рисунок 8. Задержка первого разряда при Ns = 1](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S1/README.md) | 8000 | S1D0, S1D1, S1D2, S1D3 | Fig8_S1
[Fig8_S2](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S2/project.ini) | [Рисунок 8. Задержка первого разряда при Ns = 2](../../../../Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig8_S2/README.md) | 8000 | S2D0, S2D1, S2D2, S2D3 | Fig8_S2
[CSNMMethods](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods/project.ini) | [Как способ расчёта влияет на задержку разряда](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods/README.md) | 8000 | Sequential/Midpoint и Reference | Fig8_S1
[IaFComparison](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFComparison/project.ini) | [Интегратор с утечкой. Достижение порога и сброс](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFComparison/README.md) | 8000 | NIaF и IaF | Fig5
[SingleComparison](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SingleComparison/project.ini) | [Один участок тела с одним синапсом](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SingleComparison/README.md) | 8000 | NSingle и Single | Fig6_S1
[IaFMidpoint](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFMidpoint/project.ini) | [Интегратор с утечкой. Действие синапса и сброс потенциала](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/IaFMidpoint/README.md) | 8000 | NIaF и IaF | Fig5

## [N01](https://neuromodeler.ru/index.php?Itemid=676&catid=67&id=24%3A2012-11-07-16-42-21&lang=ru&option=com_content&view=article)

Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink
---|---|---:|---|---
[N01Branch](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Branch/project.ini) | [Распространение возбуждения по ветвям дендрита](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Branch/README.md) | 8000 | NSmall1 и Small1 | SimpleNeuronTest
[N01Nonlinear](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Nonlinear/project.ini) | [Нелинейный ионный механизм в разветвлённом дендрите](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Nonlinear/README.md) | 8000 | NSmall1 и Small1 | SimpleNeuronTest

## [N02](https://radiotec.ru/ru/journal/Neurocomputers/number/2012-7/article/11280)

Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink
---|---|---:|---|---
[N02Electric](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Electric/project.ini) | [Передача возбуждения между двумя нейронами](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Electric/README.md) | 32000 | NDriver и Driver, NReceiver и Receiver | Electric
[N02Inputs](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Inputs/project.ini) | [Химический и электрический входы нейрона](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Inputs/README.md) | 32000 | NChem и Chem, NDirect и Direct | Electric
[N02Long](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Long/project.ini) | [Возбуждающие и тормозные связи в паре нейронов](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Long/README.md) | 32000 | NLongA и LongA, NLongB и LongB | Pairs
[N02Multi](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Multi/project.ini) | [Переключение состояний участка мембраны](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Multi/README.md) | 32000 | NMulti и Multi | Reset_once
[N02Pace](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Pace/project.ini) | [Пейсмекерная активность](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Pace/README.md) | 8000 | NP14 и P14, NP4 и P4 | PaceDepth, PaceSize
[N02Rate](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Rate/project.ini) | [Преобразование частоты следования импульсов](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Rate/README.md) | 8000 | NL1P1 и L1P1, NL4P1 и L4P1 | FF20
[N02Six](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Six/project.ini) | [Взаимное возбуждение нейронов с шестью участками тела](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Six/README.md) | 32000 | NSixA и SixA, NSixB и SixB | Pairs
[N02Size](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Size/project.ini) | [Размер тела и число импульсов в ответе](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Size/README.md) | 8000 | NL1 и L1, NL4 и L4 | SizeD3
[N02Tree](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Tree/project.ini) | [Последовательное возбуждение участков разветвлённого дендрита](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Tree/README.md) | 8000 | NSpaced и Spaced | ModGenSyn

## [N03](https://icmconfs.krasn.ru/ru/confs/neu-12/proceedings/)

Для SlowComparison см. [сопоставление потенциалов тела и низкопороговой зоны](../Results/SlowComparison/README-RU.md). Ссылка в заголовке ведёт на страницу сборника. См. [разбор авторского текста](../Results/N03-Source/README-RU.md).

Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink
---|---|---:|---|---
[N03Capacity](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N03Capacity/project.ini) | [Рисунок 4. Временная суммация в дендрите](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N03Capacity/README.md) | 4000 | NMixed и Mixed, NSlow и Slow | N03T300
[SlowComparison](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SlowComparison/project.ini) | [Временная суммация при медленном восстановлении потенциала](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/SlowComparison/README.md) | 8000 | NSlow и Slow | SlowControl

## [2015](https://ceur-ws.org/Vol-1452/paper1.pdf)

Опыты с мотонейроном и клеткой Реншоу иллюстрируют отдельные механизмы рисунков 8–10. [Границы воспроизведения](../CEUR-2015-RU.md). [Серии N05Edges, N05Return и N05Profile при 8 кГц](N05-Projects-RU.md).

Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink
---|---|---:|---|---
[N05Edges](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Edges/project.ini) | [Передача возбуждения к клетке Реншоу](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Edges/README.md) | 8000 | NMotor и Motor, NRenshaw и Renshaw | Y2021T350K0
[N05Profile](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Profile/project.ini) | [Возвратное торможение и изменение проводимости синапса](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Profile/README.md) | 8000 | NMotor и Motor, NRenshaw и Renshaw | Y2021T200K2
[N05Return](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Return/project.ini) | [Мотонейрон и клетка Реншоу. Возвратное торможение](../../../../Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N05Return/README.md) | 8000 | NMotor и Motor, NRenshaw и Renshaw | N05F50K1

Перечень и указатель формируются из корня Nmsdk командой `python Scripts/Education/Comparison/project_atlas.py`. Требуется lxml.
