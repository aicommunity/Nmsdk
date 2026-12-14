# Независимый пересчёт Characterization proposal393

Добавлен native_threshold_proposal_reading.py. Он читает все schema3 frames
через принятый390 и получает внешние requests, target hash, bounds и окно
ответа из независимой декларации. Чужие/неполные/повторные trials, спайки
в Characterization, смена model revision и comparator source отвергаются.

По измеренному lt_potential заново вычисляются минимальный целевой максимум
внутри окна ответа, максимум foil на всём окне и максимум цели снаружи.
По ним строятся lower/upper, проверяется допустимый midpoint, затем endpoints
заданных bounds в прежнем порядке. Midpoint считается независимым точным
рациональным средним binary64-значений, с одним округлением в float.
Это продолжает проверенный способ прежнего threshold-calibration reader,
без импорта production C++ алгоритма.

Сопоставляется всё signed evidence nonspiking-native-ltz-bracket-v2:
metadata, extrema, границы, threshold/status, каждая строка trials и её
observation SHA, порядок ключей trials, calibrated=false/verdict=null.
Переподписанный ложный report не проходит сравнение с исходными frames.
Source поддерживает фактическую P8 схему LastStimulus/reset_per_trial/
full_physical_receiver; неподдержанная постановка не подменяется default.

audit_series_characterization дополняет392: для каждого получателя
выбираются только его target и общие Cal foils; заново вычисляется proposal.
None должен соответствовать NoMeasuredGap. Допустимый threshold при
недостатке бюджета двух полных следующих проходов даёт BudgetExhausted.
При достаточном бюджете сверяются current threshold и кандидатные states,
уже независимо проверенные392 по реальным native spike histories.
Успех этого чтения не означает calibration_confirmed без Candidate и
Confirmation и не является Test или full P8.

## Серверная квалификация

До запуска опубликованы Rootdcfba37fce3f88befc6b8f4ff4f290cd2d25d6f6,
Bin5207a28ee5190a141d797a0c782110e3154ee270. Новый controller и две новые
Python source единицы прошли AST на.15; отформатированный wrapper:
parser_errors0. Ограничения512МиБ/16process/600с.

AX393-Independent-Threshold-Proposal-Qualification-n15-01 выполнил12 новых
tests без failures/errors/skips. Старые390/392 наборы не повторялись:
импортированы только их функции/сериализованные fixtures.
Whole Job natural0/valid/allclosed/no force54.6735868с,
FT134412289390955013/134412289936561950. Оставшийся на main signal console
host вышел естественно. SDK tracked source closure до/после совпала.

Проверены полный аналитический golden report, отсутствие measured gap,
ранний максимум цели, соседние binary64 без внутреннего допустимого числа,
fallback при округлении midpoint, допустимая единственная точка bounds,
непригодная spiking Characterization, смена модели/источника, mutation
внутреннего frame, плохая внешняя декларация/roster, отдельные NoMeasuredGap/
BudgetExhausted в полной серии и переподписанный ложный evidence.

Proof456B SHA
2e3238c1287b39483eb231c309023152f2dbae4cad507845775882718e34be46.
Fixtures являются аналитически заданными сериализованными свидетельствами,
не результатами модели. Compiler/Train/Cal/Test не исполнялись. Настоящие
Native23 observations ещё не прочитаны; full P8=false.

## Хранение и оставшаяся работа

10 raw technical files10274B: Attempts/closed-proposal393-evidence-01,
manifest SHAe5c65c1e358cb05d98507e667f86d409a6a48e36d4ff6e3eb17d916387dbc21c.
Транспортные размеры/SHA проверяются, сырые JSON/log сохраняются * -text.

18:43:40UTC первый controller391 имеет прежние kernel identities
parent13228/FT134412270709702060 иworker4088/FT134412270746526733,
phase waiting_for_existing_host_slot,claim=false. Модель Native23 не
перезапускалась. P6 на18:42:170 main+50 local full,10 partial,80 открытых.

До независимого чтения всего23 остаются lifecycle/JUnit/capture/seal/
quantity и все собственные feedback traces с1/2 получателями. Модули390/
392/393 закрывают подготовку численного Cal reader, а не научный Cal/Test.
Store382/383, вся scientific P8, P7 и итоговая интеграция ещё обязательны.