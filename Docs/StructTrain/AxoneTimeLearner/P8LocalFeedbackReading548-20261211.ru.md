# Независимое чтение фактически доставленной локальной обратной связи

Следующая необходимая часть полного P8 — reader локального обучения.
548 реализует чтение пары dense+feedback framed streams, всех значений
обоих CSV, точного общего clock/tick, фактического origin и каждого
доставленного сигнала. В teacher mode origin сверяется с отдельным
обычным импульсом учителя; в activity mode на каждом tick равен реальному
выходу обучаемого нейрона. Teacher не выводится из класса или номера спайка.
Каждый feedback route проверяется как полная измеренная задержка origin.

Все arrival/feedback rising edges независимо извлекаются из фактических
сигналов. Eligibility traces пересчитываются от события к событию через
экспоненциальное затухание; это независимая редкая рекурсия вместо
производственного обновления на каждом tick. Сверяются before/after states,
совпадающие фронты и increments_s каждого события. Допуск3e-11relative и
2e-13absolute относится к математической рекурсии, не к межсерверному
binary64 сравнению. Frozen plasticity тоже имеет измеренные сигналы и
кандидатные increments; применение delay edits этим модулем не принимается.

Квалификация на .15 использует4 уже запечатанных реальных P5 Train4 окна
50мс: teacher/activity × plastic/frozen. Никаких новых Native/Train/Test.
В собственном внешнем cache меняются только заголовки, порядок последних
трёх dense колонок и lossless framing. Исходные числовые токены сохраняются
точно, обратная перестановка и binary64 hashes сверяются. Эти производные
явно обозначены format fixtures, не фактическими опытами P8 и не новым
обучением другого паттерна. Оригинальный seal проверяется до/после.

4positive windows:120004samples/2640088paired scalars. Для каждого окна
4fault controls: вымышленный local increment, пропущенный реальный фронт,
добавленный origin импульс и изменённый feedback clock. Всего20checks.
Worker2GiB/16/3600с, весь derivative cache≤64MiB вне Git, без резервов
на новые Native данные. Primary и frozenSDK не меняются.

548 не принимает весь LocalTrainStream: остаются typed feedback-context,
batch edit journal, phase budget, certificate, cleanup и whole Train/Cal/Test.
Также не принимает interleaved journals. До серверных checks source548
не квалифицирован. Live541/525/542/527/547 работают с прежними исходниками.

## Фактическая квалификация

548 на .15 принят:AST4/два finite Git packets/ValidateOnly; worker18144,
creation134414246046075633→exit134414246621264063,natural0/valid/allclosed/noforce,
57.5с. Все20checks:4positive actual windows/120004samples/2640088paired
scalars и16semantic faults. Проверены teacher/activity × plastic/frozen,
все исходные numeric tokens и binary64 значения сохранены, полный P5 seal
проверен до/после; primary и8repoSDK неизменны. Только форматные производные
сохранённых P5 данных, без нового P8 локального опыта.

Proof951B/SHAf6cd27ffc623e1160d12987d24e18510df6b39a82a0f1ca0b6581d4c7b89e73b;
checks20785B/SHA43c74a9cefb48d4cd0893d5e298ad134f5939d8469fd53f3fb2ffe50bc6e2671.
WholeLocalTrainStream/batch application/typed auxiliary/certificate и
interleaved semantics ещё не приняты. Рабочие научные processes продолжаются:
541Native23484жив/13Cal,525Test65окон,547worker18324ждёт закрытия542.
