# Явное состояние post-Cal родителя g06 для последующего P7

После полного audit355 вводится отдельный формат
axone_retained_postcal_parent_state. Он перечисляет все десять настоящих
g06 моделей и выбирает сохранённые постоянные параметры из post-Cal
network archive и pre-Test lock. Восстановление означает импорт постоянных
параметров в обнулённую динамику; dynamic checkpoint этим не появляется.

Формат содержит точные owner/proof355, исходный Native pointer, pointer/result
численного readback и process result. Для пяти frozen metadata artifacts
сохраняются исходные encoding/stored/raw records и реальные пути внутри
NativeChecks. Различия сериализации опубликованного и archived corpus
не скрываются утверждением byte identity.

Все исходные утверждения неполноты сохраняются: NoMeasuredGap/threshold1,
classifier=false, diagnostic=true, исходные runtime uncertainty, числа
наблюдённых/отсутствующих окон, rejected windows/clock gaps и исходная
степень явности reconstruction field. Значения потенциалов — у.е. модели.
Новый формат не разрешает Native, не подтверждает cold import и не
подменяет полный P7 parent catalog. Старый complete-numeric260 guard
остаётся неизменным. Объём полного P7 —310 родителей/16740 партий.

Квалификация на .15:20 тестов без skip, включая обязательные настоящие
закрытые документы355 и все десять случаев. Затем тот же код порождает
десять воспроизводимых state configs и index во внешнем Reviews. После
проверки естественного закрытия всего Job они подлежат публикации в
Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/
retained-postcal-parent-states-v1. Графы/трассы в Git не копируются.

Предел Job2ГиБ/16process/1800с,8МиБ новых выходов, BelowNormal. Код и
протокол публикуются до запуска; локальные AST/тесты/обработка не выполняются.
Действующие P6, first-reference347 и ожидающий stage357 не меняются.

После этого ещё обязательны общий catalog всех260 P4+50 P5, новый явный
Python/C++ binding и реальный cold-import admission. Генерация этих
десяти конфигов не является завершением P7 или всей программы.

## Фактическая квалификация и конфиги

Source03904ac01500528a9f1af167fdf564d2296e5959 и
Bin19f19dd133ad96c8bf3d2f843084341da858c341 опубликованы до запуска.
На .15 пройдены20/20 без ошибок/пропусков, включая реальные закрытые
owner/proof355 и все ordinal60–69. Сформированы10 state configs и index.
SDKb80 не изменился. Job3b267db2-d3c1-4451-81e4-34c89ad43f54
закрыт natural0/allclosed без force за37,78585829993244с:
creation134411650347946452/exit134411650724720142.

Owner1226байт/SHA2568fe299dae1683ca19b57e64a4295789e00d7669ec1bebcf7dcdd283dbfc549c0;
proof4770байт/SHA25618c580a3a7c4e8d834c485252ee661fb6ce07b7dd9cc1e13bee68cbf20309178.
Индекс4354байта/SHA256e5ceabd810d42ffe35e9df6fc1c146be0e2ff26ca6764d0efa5fc856ab4eacea.
Каждый state сравнен с его настоящими bytes/SHA из qualification до
копирования в Bin/Configs. Там публикуются11 небольших конфигов; графы
и трассы не включаются. Raw owner/proof/log/source/protocol/index и
transport records — Attempts/control-progress358. Сам generator/его
квалификация и новые конфиги имеют разные Git commits; это сохранено.
Cold import, общий каталог и реальный Python/C++ runtime binding ещё нужны.
