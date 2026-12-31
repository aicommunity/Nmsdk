# Проверка справки в чистых сборках Windows

## RU

Дополнение к [руководству](Manual.md) и [учёту охвата](ManualCoverage.md). Взята редакция `cd331b805d8d52ca1709cedd9a036bb99c45658d` с заключительными изменениями контекстной справки. Для каждой из двух сборок сверены 3 442 входных файла, в 1 476 случаях с приведением переводов строк. Состав и контрольные суммы записаны в [протоколе](GuideWindowsEvidence.json).

| Проверка | W08 | W15 |
|---|---:|---:|
| Компилятор Microsoft C++ | 19.44.35230 | 19.40.33813 |
| Версия Qt | 5.15.2 | 5.15.2 |
| Файлы результатов | 122 | 112 |
| Снимки экрана | 42 | 38 |
| Проверка в Chromium | Пройдена | Не выполнялась |

На каждом узле для русской и английской локализаций проверено открытие справки по элементам окна, проектированию, схеме и свойствам компонентов. В дополнительных инструментах проверены 65 вызовов F1, в остальных формах ещё 58. Во время этих проверок схема сохранила связи, изменения в файлы классов не записывались. При запуске Fig5 в обеих локализациях на каждом узле получены три записи по 3 200 тактов. Для одноимённых записей совпали контрольные суммы. В браузере W08 проверены 36 страниц русской справки, 395 заголовков, 163 ссылки и 10 рисунков.

Сборки выполнены в отдельных каталогах без готовых программ, с отключённой сетевой опцией и вне дерева Git. Отсюда значение версии 0.0.0.0. Окна Qt работали вне экрана. Этими результатами не проверялись установщик, более поздние изменения разделов публикаций и курса или самостоятельная работа читателя.

## EN

Two clean, network-disabled Windows builds of the final native help changes were compared against the same source revision. Each ran offscreen desktop checks in Russian and English and produced matching Fig5 output for three channels of 3,200 ticks each. W08 also exercised the Russian manual in Chromium. The source archive had no Git metadata, so its reported version was 0.0.0.0. The [evidence](GuideWindowsEvidence.json) excludes installer validation, later course and publication changes, and independent reader studies.

[К оглавлению / Contents](README.md)
