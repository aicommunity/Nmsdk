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
