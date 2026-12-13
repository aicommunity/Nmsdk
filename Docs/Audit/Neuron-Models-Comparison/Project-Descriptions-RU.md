# Описания опытов в NeuroModeler

Откройте project.ini нужной конфигурации и выберите **Project Description** («Описание проекта»). Прочитайте порядок работы, установите указанное время окончания и выполните расчёт после сброса. На графиках потенциал дан в условных безразмерных единицах. Для измерения задержки используйте фронт входного импульса.

В [указателе](Project-Descriptions.csv) приведены путь относительно Bin/Configs/SpikeSamples/NM-Neurons, тема, ссылка, число ссылок в окне, контрольная сумма текста UTF-8 с переводами строк LF и число сохранений проверенной редакции. Каждый README.md входит в каталог проекта вместе с project.ini, Interface.xml, Model_00.xml и Parameters_00.xml. При переносе копируйте всю папку.

## Как выбрать опыт

| Группа | Проекты | Что наблюдать |
|---|---|---|
| Article2022 | Fig5, Fig6_S1…S4, Fig7_K1 и K6, Fig8_S1 и S2 | Две модели, 16 ответов при отключённой генерации, 10 значений числа синапсов, 8 задержек |
| ModelComparison | IaFComparison, IaFMidpoint, SingleComparison, CSNMMethods | Сброс потенциала, одиночный синапс и зависимость задержки от численного метода |
| ModelComparison | N01Branch, N01Nonlinear | Взаимодействие участков дендрита и расчёт ионного механизма |
| ModelComparison | N02Size, N02Rate, N02Tree, N02Pace | Размер тела, частота импульсации, ветвление, пейсмекерная активность |
| ModelComparison | N02Multi, N02Electric, N02Inputs, N02Long, N02Six | Переключение состояния, передача возбуждения и взаимосвязанные нейроны |
| ModelComparison | N03Capacity, SlowComparison | Временная суммация и постоянная времени участка |
| ModelComparison | N05Edges, N05Profile, N05Return | Возбуждение клетки Реншоу и возвратное торможение |

В N03Capacity рисунок 4 проверен по [рукописи](Results/N03-Source/README-RU.md). На [странице сборника NEU-12](https://icmconfs.krasn.ru/ru/confs/neu-12/proceedings/) тексты трудов недоступны. N02Multi демонстрирует сохранение активности до тормозного импульса. Границы сопоставления с рисунком 5 разобраны [отдельно](Results/NEU12/README-RU.md).

## Дополнительный проект IaFMidpoint

В [двадцать девятом проекте](Results/Midpoint/Sampling/README-RU.md) можно проверить влияние момента передачи тока и сброса потенциала. Сохранены [схема](Results/Midpoint/Sampling/scheme1.png), [графики](Results/Midpoint/Sampling/watch.png) и [окно описания](Results/Midpoint/Sampling/description.png). Выполнены три цикла консоли, сохранение в NeuroModeler и повторное открытие. В указателе учтено одно сохранение через графический интерфейс.

## Проверка первых 28 проектов 13 декабря 2026 года

В Bin 204e42fed для 28 проектов изменено только имя описания в project.ini и добавлены тексты. Проверены 28 запусков консоли на копиях исходных конфигураций. В тестовой сборке Qt Widgets на отдельных копиях вызвана команда окна описания, проверены сохранность текста, заголовок и адреса всех 55 ссылок. Сохранение и открытие описания выполнены трижды для девяти проектов Article2022 и N03Capacity, по одному разу для остальных 18. В девяти проектах N02 заменена устаревшая ссылка на [страницу издателя](https://radiotec.ru/ru/journal/Neurocomputers/number/2012-7/article/11280). Для всех шести различных адресов отдельно проверен ответ HTTP 200.

Снимки окна доступны для [Fig5](Screenshots/Description-Fig5.png), [N02Multi](Screenshots/Description-N02Multi.png) и [N03Capacity](Screenshots/Description-N03Capacity.png).

Для повторения проверки используйте отдельную копию окружения Bin с NeuroModeler, собранным с NMSDK_EDUCATION_TEST=ON и NMSDK_USE_WEBENGINE=OFF. Из корня Nmsdk выполните команду с путём к этой сборке и новым каталогом результатов.

```powershell
python Scripts/Education/Comparison/check_descriptions.py .lab/docview/Bin/Platform/Win/NeuroModeler.exe .lab/recheck-descriptions --cycles 3
```

Проверка идёт последовательно. В обычной сборке NMSDK_EDUCATION_TEST выключен. Для упаковки обновите оба каталога в Bin с сохранением README.md. Установщик не формировался.
